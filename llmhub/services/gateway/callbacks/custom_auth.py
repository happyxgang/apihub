"""Gateway virtual-key auth + per-key RPM rate limit (data-plane enforcement points).

Replaces master-key-only access: each request's bearer key is verified against
control-plane (cached in-proc, ~30s) and rate-limited via a Redis token bucket. The
resolved account flows out as UserAPIKeyAuth.org_id → standard_logging_object
metadata.user_api_key_org_id → MeteringLogger attributes usage to the right tenant.

Fail-closed on auth (invalid key → 401); fail-open on Redis errors (don't drop traffic
because the limiter is down — log instead).
"""
from __future__ import annotations

import logging
import os
import time

import httpx
from fastapi import HTTPException
from litellm.proxy._types import UserAPIKeyAuth

log = logging.getLogger("custom_auth")

CONTROL_PLANE_URL = os.getenv("CONTROL_PLANE_URL", "http://control-plane:8000")
MASTER_KEY = os.getenv("LITELLM_MASTER_KEY", "")
ADMIN_KEY = os.getenv("ADMIN_KEY", "")            # service token for control-plane calls
# ONLY the exact k8s probe paths are unauthenticated. NEVER bypass the /health prefix:
# LiteLLM's /health and /health/services make real upstream calls (admin-only) — a prefix
# bypass on the NodePort would be unauthenticated, un-metered upstream access (DoS/cost).
PUBLIC_PATHS = {"/health/liveliness", "/health/readiness"}
REDIS_HOST = os.getenv("REDIS_HOST", "redis")


def _redis_port() -> int:
    # A k8s Service named "redis" injects REDIS_PORT="tcp://<ip>:6379" via legacy
    # service-link env vars — never read REDIS_PORT. Use our own var, default 6379.
    try:
        return int(os.getenv("LLMHUB_REDIS_PORT", "6379"))
    except (TypeError, ValueError):
        return 6379


REDIS_PORT = _redis_port()
CACHE_TTL = float(os.getenv("AUTH_CACHE_TTL", "8"))   # short: revocation takes effect ≤TTL

_http = httpx.AsyncClient(timeout=float(os.getenv("CONTROL_PLANE_TIMEOUT", "5")))
_cache: dict[str, tuple[dict, float]] = {}

try:
    import redis.asyncio as aioredis
    _redis = aioredis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
except Exception as e:  # pragma: no cover
    log.warning("redis unavailable, rate limiting disabled: %s", e)
    _redis = None


async def _verify(api_key: str) -> dict:
    now = time.time()
    hit = _cache.get(api_key)
    if hit and hit[1] > now:
        return hit[0]
    r = await _http.post(f"{CONTROL_PLANE_URL}/v1/auth/verify",
                         json={"api_key": api_key},
                         headers={"X-Admin-Key": ADMIN_KEY})
    info = r.json() if r.status_code < 500 else {"valid": False}
    if info.get("valid"):
        _cache[api_key] = (info, now + CACHE_TTL)
    return info


async def _rate_limit_ok(key_hash: str, rpm: int) -> bool:
    if _redis is None or rpm <= 0:
        return True
    bucket = f"rl:{key_hash}:{int(time.time() // 60)}"
    try:
        n = await _redis.incr(bucket)
        if n == 1:
            await _redis.expire(bucket, 70)
        return n <= rpm
    except Exception as e:  # fail-open: never drop traffic because the limiter is down
        log.warning("rate-limit check failed open: %s", e)
        return True


async def user_api_key_auth(request, api_key: str) -> UserAPIKeyAuth:
    # ONLY exact k8s probe paths are public — never the /health prefix (see PUBLIC_PATHS)
    try:
        path = request.url.path
    except Exception:
        path = ""
    if path in PUBLIC_PATHS:
        return UserAPIKeyAuth(api_key=api_key or "probe")

    # admin master key → full access (admin/ops routes)
    if MASTER_KEY and api_key == MASTER_KEY:
        return UserAPIKeyAuth(api_key=api_key, user_role="proxy_admin")

    info = await _verify(api_key)
    if not info.get("valid"):
        raise HTTPException(status_code=401, detail="invalid or revoked api key")
    if not await _rate_limit_ok(info["key_hash"], int(info.get("rpm_limit", 0))):
        raise HTTPException(status_code=429, detail="rate limit exceeded (rpm)")

    return UserAPIKeyAuth(
        api_key=api_key,
        org_id=info["account_id"],          # → metadata.user_api_key_org_id (attribution)
        team_id=info.get("team_id"),
        metadata={"account_id": info["account_id"], "alias": info.get("alias", "")},
    )

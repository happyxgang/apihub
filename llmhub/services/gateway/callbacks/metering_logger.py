"""MeteringLogger — LiteLLM CustomLogger that emits usage events to metering-svc.

Reads sub-items from standard_logging_object.metadata.usage_object (the raw
upstream usage), with a fallback to response_obj.usage — exactly as verified in
§04 against the live endpoint. Never trusts the flat top-level token counts for
decomposition. Failures are swallowed (best-effort) so metering never breaks the
inference data path; loss is bounded by retry/reconciliation upstream.
"""
from __future__ import annotations

import logging
import os

import httpx
from litellm.integrations.custom_logger import CustomLogger

log = logging.getLogger("metering_logger")

METERING_URL = os.getenv("METERING_URL", "http://billing-svc:8000")  # metering merged into billing
DEFAULT_ACCOUNT = os.getenv("DEFAULT_ACCOUNT_ID", "acct_demo")
_TIMEOUT = float(os.getenv("METERING_TIMEOUT", "5"))
_aclient = httpx.AsyncClient(timeout=_TIMEOUT)


def _usage_to_dict(obj) -> dict | None:
    u = getattr(obj, "usage", None)
    if u is None and isinstance(obj, dict):
        u = obj.get("usage")
    if u is None:
        return None
    for attr in ("model_dump", "dict"):
        fn = getattr(u, attr, None)
        if callable(fn):
            try:
                return fn()
            except Exception:
                pass
    if isinstance(u, dict):
        return u
    try:
        return dict(u)
    except Exception:
        return None


def _resp_id(obj) -> str | None:
    rid = getattr(obj, "id", None)
    if rid is None and isinstance(obj, dict):
        rid = obj.get("id")
    return rid


class MeteringLogger(CustomLogger):
    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        await self._emit(kwargs, response_obj, "success")

    async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
        await self._emit(kwargs, response_obj, "failed")

    async def _emit(self, kwargs, response_obj, status):
        try:
            slo = kwargs.get("standard_logging_object") or {}
            meta = slo.get("metadata") or {}
            # §04: sub-items live in usage_object; fall back to the response usage
            raw_usage = meta.get("usage_object") or _usage_to_dict(response_obj) or {}
            # auth-rejected / pre-inference failures carry no usage → nothing to meter
            # (avoids logging 401/429 rejects against DEFAULT_ACCOUNT)
            if status == "failed" and not (raw_usage.get("prompt_tokens")
                                           or raw_usage.get("completion_tokens")):
                return
            request_id = (slo.get("id") or kwargs.get("litellm_call_id")
                          or _resp_id(response_obj) or "")
            model = slo.get("model") or kwargs.get("model") or "__default__"
            # Attribute to the tenant identity carried by the virtual key (org/team).
            # NOTE: do NOT use user_api_key_user_id — the master key sets it to the
            # sentinel "default_user_id", which is not a tenant. Production maps
            # user_api_key_hash → account via a lookup (auth-svc); here, absence of an
            # org/team identity falls back to the single-tenant demo account.
            account_id = (meta.get("user_api_key_org_id")
                          or meta.get("user_api_key_team_id")
                          or DEFAULT_ACCOUNT)
            payload = {
                "request_id": str(request_id),
                "attempt_no": 0,
                "account_id": str(account_id),
                "api_key_hash": meta.get("user_api_key_hash"),
                "model": model,
                "provider": kwargs.get("custom_llm_provider"),
                "protocol": "openai",
                "status": status,
                "raw_usage": raw_usage,
                "litellm_response_cost": slo.get("response_cost")
                or kwargs.get("response_cost"),
                "ts_request_start": str(slo.get("startTime") or ""),
                "ts_request_end": str(slo.get("endTime") or ""),
            }
            if not payload["request_id"]:
                log.warning("metering: no request_id; skipping emit")
                return
            r = await _aclient.post(f"{METERING_URL}/v1/usage-events", json=payload)
            if r.status_code >= 300:
                log.warning("metering emit non-2xx: %s %s", r.status_code, r.text[:200])
        except Exception as e:  # never break the inference path
            log.warning("metering emit failed: %s", e)


# referenced by litellm_config.yaml → litellm_settings.callbacks
metering_logger_instance = MeteringLogger()

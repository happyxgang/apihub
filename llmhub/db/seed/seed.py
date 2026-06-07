"""Seed pricing plans (43 live models) + a demo tenant.

Pricing is ILLUSTRATIVE (per README caveat / PRD §15.8) — it demonstrates the
pricing data structure & engine dimensions, not authoritative vendor rates.
minimax-m3 carries a real arbitrary-threshold tier (>512k doubles) to exercise
the self-computed tiering that LiteLLM's fixed-200k keys cannot express.

Run standalone to (re)generate pricing_seed.json:
    python seed.py --json
Run with a DB to upsert (used by the helm db-migrate Job):
    DATABASE_URL=postgresql+psycopg://... python seed.py --apply
"""
from __future__ import annotations

import argparse
import json
import os
import sys

PRICING_VERSION = "ga-seed-1"

# The 43 models served by the upstream test proxy (llm-proxy.forgeax.com).
MODELS = [
    "claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8",
    "claude-sonnet-4-6", "claude-sonnet-4-6-20260320", "claude-sonnet-4-6-bedrock",
    "codex-5.3", "deepseek-v4-flash", "deepseek-v4-flash-openai", "deepseek-v4-pro",
    "deepseek-v4-pro-openai", "deepseek-v4-pro-thinking", "doubao-seed-2.0-code",
    "doubao-seed-2.0-pro", "gemini-2.5-flash", "gemini-2.5-pro", "gemini-3-pro-image",
    "gemini-3.1-flash", "gemini-3.1-flash-image", "gemini-3.1-pro", "gemini-3.5-flash",
    "glm-5", "glm-5.1", "glm-5.1-thinking", "glm/glm-5", "glm/glm-5.1", "gpt-5.4",
    "gpt-5.5", "gpt-image-2", "hy3-preview", "hy3-preview-thinking", "kimi-k2.5",
    "kimi-k2.6", "minimax", "minimax-m2.7", "minimax-m3", "qwen-max", "qwen-plus",
    "seedance", "seedream-4", "veo-2", "veo-3.1-fast", "vertex-gemini-3-pro-image",
]


def tier(min_in, inp, out, cached, cache_creation=None, reasoning=None):
    t = {"min_input_tokens": min_in, "input_price": str(inp),
         "output_price": str(out), "cached_price": str(cached)}
    t["cache_creation_price"] = None if cache_creation is None else str(cache_creation)
    t["reasoning_price"] = None if reasoning is None else str(reasoning)
    return t


def tiers_for(model: str):
    """Illustrative USD / 1M tokens, by family. Returns None → use __default__."""
    m = model.lower()
    thinking = "thinking" in m
    if m == "minimax-m3":
        return [tier(0, 0.6, 2.4, 0.12), tier(512_000, 1.2, 4.8, 0.24)]  # >512k doubles
    if m.startswith("claude-opus"):
        return [tier(0, 15, 75, 1.5, cache_creation=18.75)]
    if m.startswith("claude-sonnet"):
        return [tier(0, 3, 15, 0.3, cache_creation=3.75)]
    if m.startswith("gpt-5"):
        return [tier(0, 1.25, 10, 0.125)]
    if m.startswith("codex"):
        return [tier(0, 1.5, 6, 0.15)]
    if "deepseek-v4-flash" in m:
        return [tier(0, 0.14, 0.28, 0.014, reasoning=0.28 if thinking else None)]
    if "deepseek-v4-pro" in m:
        return [tier(0, 0.6, 1.7, 0.06, reasoning=1.7 if thinking else None)]
    if m.startswith("glm"):
        return [tier(0, 0.6, 2.2, 0.11, reasoning=2.2 if thinking else None)]
    if m.startswith("kimi"):
        return [tier(0, 0.6, 2.5, 0.15)]
    if m.startswith("minimax"):
        return [tier(0, 0.5, 2.0, 0.10)]
    if m.startswith("doubao"):
        return [tier(0, 0.3, 1.2, 0.06)]
    if m.startswith("qwen"):
        return [tier(0, 0.4, 1.2, 0.08)]
    if m.startswith("hy3"):
        return [tier(0, 0.5, 2.0, 0.10, reasoning=2.0 if thinking else None)]
    if m.startswith("gemini"):
        return [tier(0, 1.0, 5.0, 0.10)]
    return None  # image/video/unknown → __default__


def build_plans() -> list[dict]:
    plans = []
    for model in MODELS:
        tiers = tiers_for(model)
        if tiers is None:
            continue  # falls back to __default__ at billing time
        plans.append({
            "pricing_version": PRICING_VERSION, "model": model,
            "region": "default", "variant": "hosted", "currency": "USD",
            "tiers": tiers, "active": True,
        })
    # fallback plan for any model without an explicit one (e.g. image/video)
    plans.append({
        "pricing_version": PRICING_VERSION, "model": "__default__",
        "region": "default", "variant": "hosted", "currency": "USD",
        "tiers": [tier(0, 1.0, 3.0, 0.10)], "active": True,
    })
    return plans


# Two demo tenants: A (normal rpm, $100) and B (low rpm=3 for the rate-limit demo, $50).
# Deterministic plaintext keys so the smoke test can use them (override via env).
DEMO_TENANTS = [
    {"account_id": "acct_demo", "name": "Demo Account A", "fund": "100.000000",
     "key": os.getenv("DEMO_KEY_A", "sk-hub-v1-demo-aaaaaaaaaaaaaaaaaaaa"),
     "rpm": int(os.getenv("DEMO_RPM_A", "60")), "alias": "demo-a"},
    {"account_id": "acct_team_b", "name": "Demo Account B", "fund": "50.000000",
     "key": os.getenv("DEMO_KEY_B", "sk-hub-v1-demo-bbbbbbbbbbbbbbbbbbbb"),
     "rpm": int(os.getenv("DEMO_RPM_B", "3")), "alias": "demo-b"},
]


def apply_to_db() -> None:
    from decimal import Decimal

    from llmhub_common import hash_api_key
    from llmhub_common.db import init_db, session_scope
    from llmhub_common.models import Account, ApiKey, PricingPlanRow, Wallet

    init_db()
    plans = build_plans()
    with session_scope() as s:
        for p in plans:
            existing = (
                s.query(PricingPlanRow)
                .filter_by(model=p["model"], region=p["region"],
                           variant=p["variant"], pricing_version=p["pricing_version"])
                .one_or_none()
            )
            if existing:
                existing.tiers = p["tiers"]
                existing.active = True
            else:
                s.add(PricingPlanRow(**p))
        # Demo tenants use deterministic plaintext keys (committed) — ONLY for local
        # demos. Production MUST set SEED_DEMO=0 (no usable keys land in the DB).
        seed_demo = os.getenv("SEED_DEMO", "1").strip().lower() in ("1", "true", "yes", "on")
        if seed_demo:
            for t in DEMO_TENANTS:
                if not s.get(Account, t["account_id"]):
                    s.add(Account(account_id=t["account_id"], name=t["name"]))
                wid = f"wal_{t['account_id']}"
                if not s.get(Wallet, wid):
                    s.add(Wallet(wallet_id=wid, account_id=t["account_id"],
                                 balance_usd=Decimal(t["fund"]), cash_balance=Decimal(t["fund"])))
                kh = hash_api_key(t["key"])
                if not s.get(ApiKey, kh):
                    s.add(ApiKey(api_key_hash=kh, account_id=t["account_id"],
                                 key_prefix=t["key"][:14], alias=t["alias"], rpm_limit=t["rpm"]))
    print(f"seeded {len(plans)} pricing plans"
          + (f" + {len(DEMO_TENANTS)} demo tenants: "
             + ", ".join(f"{t['account_id']}(${t['fund']},rpm={t['rpm']})" for t in DEMO_TENANTS)
             if seed_demo else " (SEED_DEMO=0: no demo tenants/keys)"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="write pricing_seed.json")
    ap.add_argument("--apply", action="store_true", help="upsert into DATABASE_URL")
    args = ap.parse_args()
    if args.json or not args.apply:
        here = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(here, "pricing_seed.json")
        json.dump(build_plans(), open(path, "w"), indent=2)
        print(f"wrote {path} ({len(build_plans())} plans)")
    if args.apply:
        apply_to_db()
    return 0


if __name__ == "__main__":
    sys.exit(main())

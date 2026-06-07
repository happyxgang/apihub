"""billing-svc business logic: pricing lookup + itemized cost + idempotent wallet debit.

Idempotency has two independent layers (both keyed on event_id):
  1. metering-svc UsageEvent PK (the usage record)
  2. WalletTransaction.event_id UNIQUE (the debit)
so a replayed/duplicated event never double-charges, even under concurrency
(the UNIQUE constraint converts a racing duplicate into an IntegrityError we treat
as "already charged").
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from llmhub_common import NormalizedUsage, compute_cost, plan_from_row
from llmhub_common.money import q_wallet
from llmhub_common.models import PricingPlanRow, Wallet, WalletTransaction
from llmhub_common.pricing import PricingPlan

# small in-process cache; pricing changes are versioned & infrequent (§6.1)
_PLAN_CACHE: dict[tuple[str, str, str], PricingPlan] = {}


def clear_cache() -> None:
    _PLAN_CACHE.clear()


def _row_to_plan(row: PricingPlanRow) -> PricingPlan:
    return plan_from_row({
        "pricing_version": row.pricing_version, "model": row.model,
        "region": row.region, "variant": row.variant,
        "currency": row.currency, "tiers": row.tiers,
    })


def _model_candidates(model: str) -> list[str]:
    """Match plans robustly. The gateway's `openai/*` wildcard records the model as
    `openai/<requested>` (e.g. `openai/gpt-5.4`, `openai/glm/glm-5`), so we also try
    the name with the leading provider segment stripped — recovering the client's
    requested model (`gpt-5.4`, `glm/glm-5`) which is how plans are keyed."""
    out = [model]
    if "/" in model:
        out.append(model.split("/", 1)[1])  # strip first segment only
    return out


def load_plan(session: Session, model: str, region: str, variant: str) -> Optional[PricingPlan]:
    key = (model, region, variant)
    if key in _PLAN_CACHE:
        return _PLAN_CACHE[key]
    row = None
    for cand in _model_candidates(model):
        row = (
            session.query(PricingPlanRow)
            .filter_by(model=cand, region=region, variant=variant, active=True)
            .order_by(PricingPlanRow.effective_at.desc())
            .first()
        )
        if row is not None:
            break
    matched_default = False
    if row is None:  # fall back to the platform default plan
        row = (
            session.query(PricingPlanRow)
            .filter_by(model="__default__", active=True)
            .first()
        )
        matched_default = True
    if row is None:
        return None
    plan = _row_to_plan(row)
    # Do NOT cache the default under the model key — else a later-seeded real plan for
    # this model would stay masked by the cached default.
    if not matched_default:
        _PLAN_CACHE[key] = plan
    return plan


def _cost_json(cost) -> dict:
    """JSON-safe (string decimals — never lose precision over the wire)."""
    return {
        "input_cost": str(cost.input_cost),
        "output_cost": str(cost.output_cost),
        "cached_cost": str(cost.cached_cost),
        "cache_creation_cost": str(cost.cache_creation_cost),
        "reasoning_cost": str(cost.reasoning_cost),
        "total_cost": str(cost.total_cost),
        "pricing_version": cost.pricing_version,
        "currency": cost.currency,
        "tier_min_input_tokens": cost.tier_min_input_tokens,
    }


def price(session: Session, model: str, usage: NormalizedUsage,
          region: str = "default", variant: str = "hosted") -> dict:
    plan = load_plan(session, model, region, variant)
    if plan is None:
        raise LookupError(f"no pricing plan for model={model}")
    return _cost_json(compute_cost(usage, plan))


def charge(session: Session, event_id: str, account_id: str, model: str,
           usage: NormalizedUsage, region: str = "default",
           variant: str = "hosted") -> dict:
    plan = load_plan(session, model, region, variant)
    if plan is None:
        raise LookupError(f"no pricing plan for model={model}")
    cost = compute_cost(usage, plan)
    resp = _cost_json(cost)

    # idempotent: already charged?
    existing = session.query(WalletTransaction).filter_by(event_id=event_id).one_or_none()
    if existing is not None:
        wallet = session.query(Wallet).filter_by(account_id=account_id).one_or_none()
        resp.update(deduplicated=True, wallet_debited=True,
                    balance=(str(wallet.balance_usd) if wallet else None))
        return resp

    # Lock the wallet row for the read-modify-write so concurrent debits on the SAME
    # wallet (different event_ids) serialize instead of losing updates. On Postgres this
    # is SELECT ... FOR UPDATE; on SQLite it is a no-op but writes are already serialized.
    wallet = (session.query(Wallet).filter_by(account_id=account_id)
              .with_for_update().one_or_none())
    if wallet is None:
        # prepaid wallet not provisioned → record usage upstream, no debit (no_wallet)
        resp.update(deduplicated=False, wallet_debited=False, balance=None)
        return resp

    debit = q_wallet(cost.total_cost)
    session.add(WalletTransaction(
        txn_id=uuid.uuid4().hex, wallet_id=wallet.wallet_id,
        event_id=event_id, amount_usd=debit, type="debit",
    ))
    wallet.balance_usd = q_wallet(Decimal(str(wallet.balance_usd)) - debit)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()  # concurrent duplicate won the race → already charged
        resp.update(deduplicated=True, wallet_debited=True, balance=None)
        return resp
    resp.update(deduplicated=False, wallet_debited=True, balance=str(wallet.balance_usd))
    return resp

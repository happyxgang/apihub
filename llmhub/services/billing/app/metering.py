"""metering-svc business logic: normalize → idempotent UsageEvent → delegate charge.

The UsageEvent is persisted FIRST (idempotency gate on event_id PK); usage is never
lost even if billing is unavailable (cost is then deferred to reconciliation). The
charge_fn is injected: HTTP→billing in production, direct call in integration tests.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Callable, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from llmhub_common import (
    CostBreakdown,
    NormalizedUsage,
    UsageEventIn,
    UsageEventOut,
    make_event_id,
    normalize_usage,
)
from llmhub_common.models import UsageEvent

# charge_fn(event_id, account_id, model, usage, region, variant) -> dict
ChargeFn = Callable[..., dict]


def _dt(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _usage_of(ev: UsageEvent) -> NormalizedUsage:
    return NormalizedUsage(
        input_tokens=ev.input_tokens, output_tokens=ev.output_tokens,
        cached_input_tokens=ev.cached_input_tokens,
        cache_creation_tokens=ev.cache_creation_tokens,
        reasoning_tokens=ev.reasoning_tokens, total_tokens=ev.total_tokens,
    )


def _out(ev: UsageEvent, deduplicated: bool, wallet_debited: bool) -> UsageEventOut:
    return UsageEventOut(
        event_id=ev.event_id, account_id=ev.account_id, model=ev.model,
        usage=_usage_of(ev),
        cost=CostBreakdown(total_cost=Decimal(str(ev.computed_cost_usd or 0)),
                           pricing_version=ev.pricing_version or ""),
        deduplicated=deduplicated, wallet_debited=wallet_debited,
    )


def _do_charge(session: Session, ev: UsageEvent, usage: NormalizedUsage,
               charge_fn: ChargeFn, variant: str) -> bool:
    """Attempt to price+debit for an already-persisted event. Idempotent on event_id
    (billing dedups), so safe to re-drive. Sets charge_status; returns wallet_debited."""
    eid = ev.event_id
    try:
        charged = charge_fn(event_id=eid, account_id=ev.account_id,
                            model=ev.model, usage=usage, region=ev.region, variant=variant)
        ev.computed_cost_usd = Decimal(str(charged["total_cost"]))
        ev.pricing_version = charged.get("pricing_version", "")
        ev.unit_price_snapshot = {
            "pricing_version": charged.get("pricing_version"),
            "tier_min_input_tokens": charged.get("tier_min_input_tokens"),
            "currency": charged.get("currency", "USD"),
        }
        ev.charge_status = "charged"
        return bool(charged.get("wallet_debited", False))
    except Exception as e:  # billing failed → roll back the failed txn, then mark pending
        try:
            session.rollback()       # clear the failed charge before mutating the event
        except Exception:
            pass
        ev2 = session.get(UsageEvent, eid)   # event was committed earlier; re-attach
        if ev2 is not None:
            ev2.charge_status = "pending"
            ev2.unit_price_snapshot = {"billing_error": str(e)[:200]}
        return False


def ingest(session: Session, payload: UsageEventIn, charge_fn: ChargeFn) -> UsageEventOut:
    usage = normalize_usage(payload.raw_usage)
    event_id = make_event_id(payload.request_id, payload.attempt_no)

    existing = session.get(UsageEvent, event_id)
    if existing is not None:
        # recover an event whose charge never completed (crash/billing-down) — safe
        # because billing.charge is idempotent on event_id (no double debit).
        if existing.charge_status == "pending":
            wd = _do_charge(session, existing, _usage_of(existing), charge_fn, payload.variant)
            session.commit()
            return _out(existing, deduplicated=True, wallet_debited=wd)
        return _out(existing, deduplicated=True,
                    wallet_debited=(existing.charge_status == "charged"))

    ev = UsageEvent(
        event_id=event_id, request_id=payload.request_id, attempt_no=payload.attempt_no,
        account_id=payload.account_id, api_key_hash=payload.api_key_hash,
        model=payload.model, provider=payload.provider, region=payload.region,
        protocol=payload.protocol,
        input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
        cached_input_tokens=usage.cached_input_tokens,
        cache_creation_tokens=usage.cache_creation_tokens,
        reasoning_tokens=usage.reasoning_tokens, total_tokens=usage.total_tokens,
        billing_mode=payload.billing_mode, status=payload.status, charge_status="pending",
        litellm_response_cost=payload.litellm_response_cost,
        ts_request_start=_dt(payload.ts_request_start),
        ts_request_end=_dt(payload.ts_request_end),
    )
    session.add(ev)
    try:
        # durable idempotency gate; commit BEFORE charging so usage is never lost.
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = session.get(UsageEvent, event_id)
        return _out(existing, deduplicated=True,
                    wallet_debited=(existing.charge_status == "charged"))

    # failed requests are NOT billed (no successful output); partial IS billable.
    if payload.status == "failed":
        ev.charge_status = "skipped"
        session.commit()
        return _out(ev, deduplicated=False, wallet_debited=False)

    wallet_debited = _do_charge(session, ev, usage, charge_fn, payload.variant)
    session.commit()
    return _out(ev, deduplicated=False, wallet_debited=wallet_debited)


def usage_summary(session: Session, account_id: str) -> dict:
    from sqlalchemy import func
    q = (session.query(
            func.count(UsageEvent.event_id), func.coalesce(func.sum(UsageEvent.total_tokens), 0),
            func.coalesce(func.sum(UsageEvent.computed_cost_usd), 0))
         .filter(UsageEvent.account_id == account_id))
    cnt, tokens, cost = q.one()
    return {"account_id": account_id, "events": int(cnt),
            "total_tokens": int(tokens), "total_cost_usd": str(cost)}

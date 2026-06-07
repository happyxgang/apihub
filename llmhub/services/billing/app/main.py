"""billing — consolidated financial plane (metering + pricing + wallet + stats + reconcile).

Merges the former metering-svc + billing-svc + wallet-svc into ONE deployment: usage
ingestion calls pricing+wallet IN-PROCESS (same DB session/transaction — no network hop,
no cross-service distributed-transaction risk). The financial transactional boundary
(usage-event ↔ pricing ↔ wallet debit) now lives together, as the consolidation intends.
"""
from __future__ import annotations

import os
from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from llmhub_common import NormalizedUsage, UsageEventIn
from llmhub_common.db import SessionLocal, init_db
from llmhub_common.models import PricingPlanRow, UsageEvent, Wallet, WalletTransaction

from . import metering, pricing

app = FastAPI(title="llmhub billing", version="0.2.0")


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@app.on_event("startup")
def _startup() -> None:
    if os.getenv("AUTO_INIT_DB", "0") == "1":
        init_db()


class PriceReq(BaseModel):
    model: str
    usage: NormalizedUsage
    region: str = "default"
    variant: str = "hosted"


class ChargeReq(PriceReq):
    event_id: str
    account_id: str


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception as e:  # pragma: no cover
        raise HTTPException(status_code=503, detail=f"db not ready: {e}")


# ---- metering ingest (charges in-process via the local pricing engine) ----
@app.post("/v1/usage-events")
def ingest(payload: UsageEventIn, db: Session = Depends(get_db)):
    def charge_fn(**kw):
        return pricing.charge(db, kw["event_id"], kw["account_id"], kw["model"],
                              kw["usage"], kw["region"], kw["variant"])
    return metering.ingest(db, payload, charge_fn).model_dump()


# ---- pricing (direct; used by tests / admin previews) ----
@app.post("/v1/price")
def price(req: PriceReq, db: Session = Depends(get_db)):
    try:
        return pricing.price(db, req.model, req.usage, req.region, req.variant)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/v1/charge")
def charge(req: ChargeReq, db: Session = Depends(get_db)):
    try:
        return pricing.charge(db, req.event_id, req.account_id, req.model,
                              req.usage, req.region, req.variant)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ---- wallet ----
@app.get("/v1/wallets/{account_id}")
def get_wallet(account_id: str, db: Session = Depends(get_db)):
    w = db.query(Wallet).filter_by(account_id=account_id).one_or_none()
    if w is None:
        raise HTTPException(status_code=404, detail="wallet not found")
    return {"account_id": account_id, "wallet_id": w.wallet_id,
            "balance_usd": str(w.balance_usd), "cash_balance": str(w.cash_balance),
            "voucher_balance": str(w.voucher_balance)}


# ---- usage stats (read side; ClickHouse pipeline is the scale path) ----
@app.get("/v1/usage")
def usage(account_id: str, db: Session = Depends(get_db)):
    return metering.usage_summary(db, account_id)


@app.get("/v1/usage-events/{event_id}")
def get_event(event_id: str, db: Session = Depends(get_db)):
    ev = db.get(UsageEvent, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="event not found")
    return {
        "event_id": ev.event_id, "account_id": ev.account_id, "model": ev.model,
        "input_tokens": ev.input_tokens, "output_tokens": ev.output_tokens,
        "cached_input_tokens": ev.cached_input_tokens,
        "cache_creation_tokens": ev.cache_creation_tokens,
        "reasoning_tokens": ev.reasoning_tokens, "total_tokens": ev.total_tokens,
        "computed_cost_usd": str(ev.computed_cost_usd),
        "litellm_response_cost": (str(ev.litellm_response_cost)
                                  if ev.litellm_response_cost is not None else None),
        "pricing_version": ev.pricing_version, "status": ev.status,
        "charge_status": ev.charge_status,
    }


@app.get("/v1/pricing/{model}")
def get_pricing(model: str, region: str = "default", variant: str = "hosted",
                db: Session = Depends(get_db)):
    row = (db.query(PricingPlanRow)
           .filter_by(model=model, region=region, variant=variant, active=True)
           .order_by(PricingPlanRow.effective_at.desc()).first())
    if row is None:
        raise HTTPException(status_code=404, detail="no pricing plan")
    return {"model": row.model, "region": row.region, "variant": row.variant,
            "pricing_version": row.pricing_version, "currency": row.currency,
            "tiers": row.tiers}


# ---- reconciliation: re-drive pending charges + 3-way summary (§6.7) ----
@app.post("/v1/reconcile")
def reconcile(db: Session = Depends(get_db)):
    pend = db.query(UsageEvent).filter(UsageEvent.charge_status == "pending").all()
    recovered = 0
    for ev in pend:
        usage = NormalizedUsage(
            input_tokens=ev.input_tokens, output_tokens=ev.output_tokens,
            cached_input_tokens=ev.cached_input_tokens,
            cache_creation_tokens=ev.cache_creation_tokens,
            reasoning_tokens=ev.reasoning_tokens, total_tokens=ev.total_tokens)
        eid = ev.event_id
        try:
            res = pricing.charge(db, eid, ev.account_id, ev.model, usage, ev.region)
            ev.computed_cost_usd = Decimal(str(res["total_cost"]))
            ev.pricing_version = res.get("pricing_version", "")
            ev.charge_status = "charged"
            db.commit()                 # per-event: one failure can't poison the rest
            recovered += 1
        except Exception:
            db.rollback()
            continue
    # 3-way: sum(usage computed_cost, charged) vs sum(wallet debits)
    usage_cost = db.query(func.coalesce(func.sum(UsageEvent.computed_cost_usd), 0)) \
        .filter(UsageEvent.charge_status == "charged").scalar()
    debits = db.query(func.coalesce(func.sum(WalletTransaction.amount_usd), 0)) \
        .filter(WalletTransaction.type == "debit").scalar()
    return {"recovered": recovered,
            "charged_usage_cost_usd": str(usage_cost),
            "wallet_debit_total_usd": str(debits),
            "delta_usd": str(Decimal(str(usage_cost)) - Decimal(str(debits)))}

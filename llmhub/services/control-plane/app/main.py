"""control-plane — identity / keys / tenancy / catalog-pricing / quota-config / audit."""
from __future__ import annotations

import os
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from llmhub_common.db import SessionLocal, init_db
from llmhub_common.models import Account, AuditLog, Wallet

from . import service

app = FastAPI(title="llmhub control-plane", version="0.2.0")

# Admin/service token: ALL /v1 routes require X-Admin-Key == ADMIN_KEY. The gateway
# sends it on /v1/auth/verify; operators send it for tenancy/key/pricing admin. Without
# this, anyone with cluster reach could mint keys / rewrite pricing / read audit.
ADMIN_KEY = os.getenv("ADMIN_KEY", "")


def require_admin(x_admin_key: str = Header(default="")) -> None:
    if not ADMIN_KEY or x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=401, detail="admin authentication required")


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


class AccountReq(BaseModel):
    account_id: str
    name: str = ""
    fund_usd: str = "0"


class TeamReq(BaseModel):
    team_id: str
    account_id: str
    name: str = ""


class KeyReq(BaseModel):
    account_id: str
    team_id: Optional[str] = None
    alias: str = ""
    rpm_limit: int = 60


class VerifyReq(BaseModel):
    api_key: str


class PricingReq(BaseModel):
    tiers: list
    region: str = "default"
    variant: str = "hosted"
    pricing_version: str = "admin-1"
    currency: str = "USD"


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


# ---- tenancy ----
@app.post("/v1/accounts", dependencies=[Depends(require_admin)])
def create_account(req: AccountReq, db: Session = Depends(get_db)):
    try:
        return service.create_account(db, req.account_id, req.name, req.fund_usd)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@app.post("/v1/teams", dependencies=[Depends(require_admin)])
def create_team(req: TeamReq, db: Session = Depends(get_db)):
    try:
        return service.create_team(db, req.team_id, req.account_id, req.name)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


# ---- keys ----
@app.post("/v1/keys", dependencies=[Depends(require_admin)])
def issue_key(req: KeyReq, db: Session = Depends(get_db)):
    try:
        return service.issue_key(db, req.account_id, req.team_id, req.alias, req.rpm_limit)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/v1/keys", dependencies=[Depends(require_admin)])
def list_keys(account_id: str, db: Session = Depends(get_db)):
    return {"account_id": account_id, "keys": service.list_keys(db, account_id)}


@app.delete("/v1/keys/{key_hash}", dependencies=[Depends(require_admin)])
def revoke_key(key_hash: str, db: Session = Depends(get_db)):
    if not service.revoke_key(db, key_hash):
        raise HTTPException(status_code=404, detail="key not found")
    return {"revoked": key_hash}


# ---- auth verify (gateway hot path; cached at gateway) ----
@app.post("/v1/auth/verify", dependencies=[Depends(require_admin)])
def verify(req: VerifyReq, db: Session = Depends(get_db)):
    return service.verify_key(db, req.api_key)


# ---- catalog / pricing admin ----
@app.put("/v1/pricing/{model}", dependencies=[Depends(require_admin)])
def upsert_pricing(model: str, req: PricingReq, db: Session = Depends(get_db)):
    return service.upsert_pricing(db, model, req.tiers, req.region, req.variant,
                                  req.pricing_version, req.currency)


# ---- audit ----
@app.get("/v1/audit", dependencies=[Depends(require_admin)])
def audit(limit: int = 50, db: Session = Depends(get_db)):
    rows = db.query(AuditLog).order_by(AuditLog.ts.desc()).limit(limit).all()
    return {"entries": [{"audit_id": r.audit_id, "actor": r.actor, "action": r.action,
                         "target": r.target, "ts": r.ts.isoformat() if r.ts else None}
                        for r in rows]}

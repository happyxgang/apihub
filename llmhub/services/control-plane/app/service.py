"""control-plane business logic: identity, virtual keys, tenancy, catalog/pricing, audit.

Consolidates auth-svc + key-svc + tenant-svc + catalog-svc + quota-svc(config) +
audit-svc into one control-plane (CRUD/config scaling profile, shared identity data).
Hot-path key verification is cached at the gateway (Redis), so this stays off the
per-request path.
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from llmhub_common import generate_api_key, hash_api_key
from llmhub_common.models import (
    Account,
    ApiKey,
    AuditLog,
    PricingPlanRow,
    Team,
    Wallet,
)


def audit(session: Session, actor: str, action: str, target: str,
          before: Optional[dict] = None, after: Optional[dict] = None) -> None:
    session.add(AuditLog(audit_id=uuid.uuid4().hex, actor=actor, action=action,
                         target=target, before=before, after=after))


def create_account(session: Session, account_id: str, name: str = "",
                   fund_usd: str = "0", actor: str = "admin") -> dict:
    if session.get(Account, account_id):
        raise ValueError(f"account {account_id} already exists")
    session.add(Account(account_id=account_id, name=name or account_id))
    session.add(Wallet(wallet_id=f"wal_{account_id}", account_id=account_id,
                       balance_usd=Decimal(fund_usd), cash_balance=Decimal(fund_usd)))
    audit(session, actor, "account.create", account_id, after={"name": name, "fund": fund_usd})
    return {"account_id": account_id, "wallet_funded_usd": fund_usd}


def create_team(session: Session, team_id: str, account_id: str, name: str = "",
                actor: str = "admin") -> dict:
    if not session.get(Account, account_id):
        raise LookupError(f"account {account_id} not found")
    if session.get(Team, team_id):
        raise ValueError(f"team {team_id} already exists")
    session.add(Team(team_id=team_id, account_id=account_id, name=name or team_id))
    audit(session, actor, "team.create", team_id, after={"account_id": account_id})
    return {"team_id": team_id, "account_id": account_id}


def issue_key(session: Session, account_id: str, team_id: Optional[str] = None,
              alias: str = "", rpm_limit: int = 60, actor: str = "admin",
              plaintext: Optional[str] = None) -> dict:
    """Mint a virtual key. Returns the plaintext ONCE; only the hash is stored.
    `plaintext` may be supplied (seeding deterministic demo keys)."""
    if not session.get(Account, account_id):
        raise LookupError(f"account {account_id} not found")
    if plaintext:
        h, prefix = hash_api_key(plaintext), plaintext[:14]
    else:
        plaintext, h, prefix = generate_api_key()
    if session.get(ApiKey, h):
        raise ValueError("key already exists")
    session.add(ApiKey(api_key_hash=h, account_id=account_id, team_id=team_id,
                       key_prefix=prefix, alias=alias, rpm_limit=rpm_limit, active=True))
    audit(session, actor, "key.issue", h[:12],
          after={"account_id": account_id, "alias": alias, "rpm_limit": rpm_limit})
    return {"api_key": plaintext, "key_prefix": prefix, "account_id": account_id,
            "team_id": team_id, "rpm_limit": rpm_limit}


def verify_key(session: Session, api_key: str) -> dict:
    """Hot-path auth: hash → lookup → tenant identity + rpm limit. Cached at gateway."""
    h = hash_api_key(api_key)
    k = session.get(ApiKey, h)
    if k is None or not k.active:
        return {"valid": False}
    return {"valid": True, "key_hash": h, "account_id": k.account_id,
            "team_id": k.team_id, "rpm_limit": k.rpm_limit, "alias": k.alias}


def revoke_key(session: Session, key_hash: str, actor: str = "admin") -> bool:
    k = session.get(ApiKey, key_hash)
    if k is None:
        return False
    k.active = False
    audit(session, actor, "key.revoke", key_hash[:12])
    return True


def list_keys(session: Session, account_id: str) -> list[dict]:
    rows = session.query(ApiKey).filter_by(account_id=account_id).all()
    return [{"key_hash": r.api_key_hash[:12] + "…", "key_prefix": r.key_prefix,
             "alias": r.alias, "rpm_limit": r.rpm_limit, "active": r.active,
             "team_id": r.team_id} for r in rows]


def upsert_pricing(session: Session, model: str, tiers: list, region: str = "default",
                   variant: str = "hosted", pricing_version: str = "admin-1",
                   currency: str = "USD", actor: str = "admin") -> dict:
    row = (session.query(PricingPlanRow)
           .filter_by(model=model, region=region, variant=variant,
                      pricing_version=pricing_version).one_or_none())
    before = row.tiers if row else None
    if row:
        row.tiers = tiers
        row.active = True
    else:
        session.add(PricingPlanRow(model=model, region=region, variant=variant,
                                   pricing_version=pricing_version, currency=currency,
                                   tiers=tiers, active=True))
    audit(session, actor, "pricing.upsert", f"{model}/{region}/{variant}",
          before={"tiers": before}, after={"tiers": tiers})
    return {"model": model, "region": region, "variant": variant,
            "pricing_version": pricing_version}

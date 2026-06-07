"""SQLAlchemy ORM — persistence model (architecture §15.3).

Mirrors the canonical entities. Same schema on Postgres (prod) and SQLite (tests),
so correctness/idempotency is identical regardless of transport. The production
scale path (Kafka backbone + ClickHouse OLAP) keeps this exact UsageEvent shape.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Account(Base):
    __tablename__ = "accounts"
    account_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Team(Base):
    __tablename__ = "teams"
    team_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("accounts.account_id"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ApiKey(Base):
    __tablename__ = "api_keys"
    api_key_hash: Mapped[str] = mapped_column(String(128), primary_key=True)
    account_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("accounts.account_id"), index=True
    )
    team_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    key_prefix: Mapped[str] = mapped_column(String(20), default="")  # display only
    alias: Mapped[str] = mapped_column(String(255), default="")
    rpm_limit: Mapped[int] = mapped_column(Integer, default=60)       # per-key rate limit
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    audit_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor: Mapped[str] = mapped_column(String(128), default="")
    action: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(255), default="")
    before: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    after: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)


class Wallet(Base):
    __tablename__ = "wallets"
    wallet_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("accounts.account_id"), unique=True, index=True
    )
    balance_usd: Mapped[float] = mapped_column(Numeric(18, 6), default=0)
    cash_balance: Mapped[float] = mapped_column(Numeric(18, 6), default=0)
    voucher_balance: Mapped[float] = mapped_column(Numeric(18, 6), default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"
    txn_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    wallet_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("wallets.wallet_id"), index=True
    )
    # event_id unique → idempotent debit (the same usage event debits exactly once)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    amount_usd: Mapped[float] = mapped_column(Numeric(18, 6))
    type: Mapped[str] = mapped_column(String(16), default="debit")  # debit|credit|refund
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class PricingPlanRow(Base):
    __tablename__ = "pricing_plans"
    __table_args__ = (
        UniqueConstraint(
            "model", "region", "variant", "pricing_version", name="uq_pricing_scope_ver"
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pricing_version: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(128), index=True)
    region: Mapped[str] = mapped_column(String(32), default="default")
    variant: Mapped[str] = mapped_column(String(32), default="hosted")
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    tiers: Mapped[list] = mapped_column(JSON)  # list[ {min_input_tokens, *_price} ]
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class UsageEvent(Base):
    __tablename__ = "usage_events"
    # event_id = sha256(request_id:attempt_no) → strong idempotency (§9.3)
    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_id: Mapped[str] = mapped_column(String(128), index=True)
    attempt_no: Mapped[int] = mapped_column(Integer, default=0)
    account_id: Mapped[str] = mapped_column(String(64), index=True)
    api_key_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    model: Mapped[str] = mapped_column(String(128), index=True)
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    region: Mapped[str] = mapped_column(String(32), default="default")
    protocol: Mapped[str] = mapped_column(String(16), default="openai")
    input_tokens: Mapped[int] = mapped_column(BigInteger, default=0)
    output_tokens: Mapped[int] = mapped_column(BigInteger, default=0)
    cached_input_tokens: Mapped[int] = mapped_column(BigInteger, default=0)
    cache_creation_tokens: Mapped[int] = mapped_column(BigInteger, default=0)
    reasoning_tokens: Mapped[int] = mapped_column(BigInteger, default=0)
    total_tokens: Mapped[int] = mapped_column(BigInteger, default=0)
    pricing_version: Mapped[str] = mapped_column(String(64), default="")
    unit_price_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    computed_cost_usd: Mapped[float] = mapped_column(Numeric(18, 10), default=0)
    litellm_response_cost: Mapped[float | None] = mapped_column(
        Numeric(18, 10), nullable=True
    )
    billing_mode: Mapped[str] = mapped_column(String(24), default="pay_as_you_go")
    status: Mapped[str] = mapped_column(String(16), default="success")
    # charge lifecycle: pending (persisted, not yet charged / charge failed → retryable)
    # | charged (priced + debit attempted) | skipped (status=failed, not billable)
    charge_status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    ts_request_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ts_request_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

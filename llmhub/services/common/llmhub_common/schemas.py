"""Wire & domain schemas shared by all services (fixed integration contract).

These Pydantic models are the contract between gateway callback → metering-svc →
billing-svc. Token decomposition follows architecture §6.5; cost follows §6.1/§6.4.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class NormalizedUsage(BaseModel):
    """Canonical, billing-ready usage (architecture §6.5).

    Invariants:
      input_tokens   = prompt_tokens     - cached_input_tokens
      output_tokens  = completion_tokens - reasoning_tokens
      total_tokens   = input_tokens + output_tokens          (§6.2 billable total)
    cached_input_tokens (cache-read) and reasoning_tokens are billed separately;
    cache_creation_tokens (Anthropic cache-write) is captured at GA, priced Fast-follow.
    """
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0
    cache_creation_tokens: int = 0
    reasoning_tokens: int = 0
    total_tokens: int = 0

    @property
    def prompt_length(self) -> int:
        """Full prompt length the caller submitted = the tier dimension (§6.1)."""
        return self.input_tokens + self.cached_input_tokens + self.cache_creation_tokens


class CostBreakdown(BaseModel):
    """Itemized, audit-grade cost. `total_cost` is authoritative (summed at high
    precision, quantized once — §6.4 不提前舍入)."""
    input_cost: Decimal = Decimal("0")
    output_cost: Decimal = Decimal("0")
    cached_cost: Decimal = Decimal("0")
    cache_creation_cost: Decimal = Decimal("0")
    reasoning_cost: Decimal = Decimal("0")
    total_cost: Decimal = Decimal("0")
    pricing_version: str = ""
    currency: str = "USD"
    tier_min_input_tokens: int = 0


class UsageEventIn(BaseModel):
    """Ingest payload posted by the gateway MeteringLogger to metering-svc.

    metering-svc does NOT trust client token counts — these come from the
    gateway-side LiteLLM standard_logging_object / response usage (§9.2).
    """
    request_id: str = Field(..., description="x-litellm-call-id / response id")
    attempt_no: int = 0
    account_id: str
    api_key_hash: Optional[str] = None
    model: str
    provider: Optional[str] = None
    region: str = "default"
    variant: str = "hosted"
    protocol: str = "openai"        # openai | anthropic
    billing_mode: str = "pay_as_you_go"
    status: str = "success"         # success | failed | partial
    # raw upstream usage object (the ONLY reliable source of sub-items, §6.5)
    raw_usage: dict = Field(default_factory=dict)
    litellm_response_cost: Optional[Decimal] = None   # cross-check only (§6.7)
    ts_request_start: Optional[str] = None
    ts_request_end: Optional[str] = None


class UsageEventOut(BaseModel):
    event_id: str
    account_id: str
    model: str
    usage: NormalizedUsage
    cost: CostBreakdown
    deduplicated: bool = False      # True if event_id already existed (idempotent replay)
    wallet_debited: bool = False

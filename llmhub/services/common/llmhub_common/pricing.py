"""Pricing engine & compute_cost — the billing red-line (architecture §6.1).

Design decisions (verified in §04 against real LiteLLM behavior):
- input/output/cached/cache_creation/reasoning priced independently (USD / 1M tokens).
- Tiered pricing keys on a deployment supports ARBITRARY thresholds (e.g. MiniMax-M3
  >512k doubles all prices). LiteLLM's native tiering is fixed at 200k, so arbitrary
  thresholds are computed here, not delegated.
- Tier dimension = full prompt length (input + cached + cache_creation), i.e. the
  context size the caller submitted — that is what "input length" means in §6.1.
- reasoning: if a tier has reasoning_price → billed separately; else folded into output.
- cache_creation: if a tier has cache_creation_price (Fast-follow) → billed separately;
  else folded into input at input_price (GA behavior).
- total_cost is authoritative: summed at high precision, quantized once (§6.4).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional

from .money import PER_MILLION, d, q_cost
from .schemas import CostBreakdown, NormalizedUsage


@dataclass(frozen=True)
class PricingTier:
    """One price tier. Active when prompt length >= min_input_tokens."""
    min_input_tokens: int
    input_price: Decimal
    output_price: Decimal
    cached_price: Decimal
    cache_creation_price: Optional[Decimal] = None  # None → fold into input (GA)
    reasoning_price: Optional[Decimal] = None        # None → fold into output


@dataclass(frozen=True)
class PricingPlan:
    pricing_version: str
    model: str
    tiers: List[PricingTier]
    region: str = "default"
    variant: str = "hosted"
    currency: str = "USD"

    def pick_tier(self, prompt_length: int) -> PricingTier:
        if not self.tiers:
            raise ValueError(f"PricingPlan {self.model} has no tiers")
        chosen = None
        for t in sorted(self.tiers, key=lambda x: x.min_input_tokens):
            if prompt_length >= t.min_input_tokens:
                chosen = t
        # if prompt below the lowest threshold, use the lowest tier
        return chosen or sorted(self.tiers, key=lambda x: x.min_input_tokens)[0]


def compute_cost(usage: NormalizedUsage, plan: PricingPlan) -> CostBreakdown:
    tier = plan.pick_tier(usage.prompt_length)

    # cache_creation: separate price (Fast-follow) or folded into input (GA)
    if tier.cache_creation_price is not None:
        input_billable = usage.input_tokens
        cc_cost = d(usage.cache_creation_tokens) / PER_MILLION * tier.cache_creation_price
    else:
        input_billable = usage.input_tokens + usage.cache_creation_tokens
        cc_cost = Decimal(0)

    # reasoning: separate price or folded into output
    if tier.reasoning_price is not None:
        output_billable = usage.output_tokens
        r_cost = d(usage.reasoning_tokens) / PER_MILLION * tier.reasoning_price
    else:
        output_billable = usage.output_tokens + usage.reasoning_tokens
        r_cost = Decimal(0)

    input_cost = d(input_billable) / PER_MILLION * tier.input_price
    output_cost = d(output_billable) / PER_MILLION * tier.output_price
    cached_cost = d(usage.cached_input_tokens) / PER_MILLION * tier.cached_price

    total_raw = input_cost + output_cost + cached_cost + cc_cost + r_cost

    return CostBreakdown(
        input_cost=q_cost(input_cost),
        output_cost=q_cost(output_cost),
        cached_cost=q_cost(cached_cost),
        cache_creation_cost=q_cost(cc_cost),
        reasoning_cost=q_cost(r_cost),
        total_cost=q_cost(total_raw),          # authoritative
        pricing_version=plan.pricing_version,
        currency=plan.currency,
        tier_min_input_tokens=tier.min_input_tokens,
    )


def plan_from_row(row: dict) -> PricingPlan:
    """Build a PricingPlan from a DB row whose `tiers` is a JSON list."""
    tiers = [
        PricingTier(
            min_input_tokens=int(t.get("min_input_tokens", 0)),
            input_price=d(t["input_price"]),
            output_price=d(t["output_price"]),
            cached_price=d(t.get("cached_price", 0)),
            cache_creation_price=(d(t["cache_creation_price"])
                                  if t.get("cache_creation_price") is not None else None),
            reasoning_price=(d(t["reasoning_price"])
                             if t.get("reasoning_price") is not None else None),
        )
        for t in row["tiers"]
    ]
    return PricingPlan(
        pricing_version=str(row["pricing_version"]),
        model=row["model"],
        tiers=tiers,
        region=row.get("region", "default"),
        variant=row.get("variant", "hosted"),
        currency=row.get("currency", "USD"),
    )

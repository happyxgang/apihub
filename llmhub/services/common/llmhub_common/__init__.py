"""llmhub_common — shared correctness kernel for all LLM Hub services.

The single source of truth for the billing red-line: usage normalization,
itemized cost, idempotency, money precision, and the persistence model.
"""
from .auth import generate_api_key, hash_api_key
from .idempotency import make_event_id
from .normalize import normalize_usage
from .pricing import PricingPlan, PricingTier, compute_cost, plan_from_row
from .schemas import (
    CostBreakdown,
    NormalizedUsage,
    UsageEventIn,
    UsageEventOut,
)

__all__ = [
    "hash_api_key",
    "generate_api_key",
    "make_event_id",
    "normalize_usage",
    "PricingPlan",
    "PricingTier",
    "compute_cost",
    "plan_from_row",
    "CostBreakdown",
    "NormalizedUsage",
    "UsageEventIn",
    "UsageEventOut",
]

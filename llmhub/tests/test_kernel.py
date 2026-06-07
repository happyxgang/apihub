"""Golden-vector tests for the billing red-line (§04 A3, §6.1/§6.4/§6.5).

Every expected value is hand-computed (USD per 1,000,000 tokens). If any of these
break, billing is wrong — these are the acceptance gate for compute_cost.
"""
from decimal import Decimal

import pytest

from llmhub_common import (
    PricingPlan,
    PricingTier,
    compute_cost,
    make_event_id,
    normalize_usage,
)

# --- Plans -----------------------------------------------------------------

# MiniMax-M3-like: >512k context doubles all prices (arbitrary threshold → self-computed)
PLAN_TIERED = PricingPlan(
    pricing_version="test-tiered-1",
    model="minimax-m3",
    tiers=[
        PricingTier(0, Decimal("0.6"), Decimal("2.4"), Decimal("0.12")),
        PricingTier(512_000, Decimal("1.2"), Decimal("4.8"), Decimal("0.24")),
    ],
)
PLAN_REASONING = PricingPlan(
    pricing_version="test-reasoning-1",
    model="reasoner",
    tiers=[PricingTier(0, Decimal("0.6"), Decimal("2.4"), Decimal("0.12"),
                       reasoning_price=Decimal("6.0"))],
)
PLAN_CACHE_WRITE = PricingPlan(
    pricing_version="test-cw-1",
    model="anthropic-cache",
    tiers=[PricingTier(0, Decimal("0.6"), Decimal("2.4"), Decimal("0.12"),
                       cache_creation_price=Decimal("0.75"))],
)
PLAN_PRECISION = PricingPlan(
    pricing_version="test-prec-1",
    model="precision",
    tiers=[PricingTier(0, Decimal("0.00005"), Decimal("0"), Decimal("0"))],
)


def _u(prompt, completion, cached=0, reasoning=0, cache_creation=0):
    return normalize_usage({
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "prompt_tokens_details": {"cached_tokens": cached},
        "completion_tokens_details": {"reasoning_tokens": reasoning},
        "cache_creation_input_tokens": cache_creation,
    })


# --- Normalization ---------------------------------------------------------

def test_normalize_subtracts_cached_and_reasoning():
    u = _u(prompt=1000, completion=500, cached=800, reasoning=300)
    assert u.input_tokens == 200       # 1000 - 800
    assert u.output_tokens == 200      # 500 - 300
    assert u.cached_input_tokens == 800
    assert u.reasoning_tokens == 300
    assert u.total_tokens == 400       # input + output (§6.2)
    assert u.prompt_length == 1000     # input + cached + cache_creation


def test_normalize_subtracts_cache_creation():
    # realistic Anthropic shape: prompt_tokens subsumes cache-read AND cache-write
    u = _u(prompt=3000, completion=100, cached=1500, cache_creation=500)
    assert u.input_tokens == 1000          # 3000 - 1500 - 500 (pure full-price input)
    assert u.cached_input_tokens == 1500
    assert u.cache_creation_tokens == 500
    assert u.prompt_length == 3000         # == prompt_tokens (tier dimension is true context)


def test_normalize_real_endpoint_shape():
    # Exact shape observed on llm-proxy.forgeax.com (gpt-5.4)
    u = normalize_usage({
        "completion_tokens": 8, "prompt_tokens": 13, "total_tokens": 21,
        "completion_tokens_details": {"reasoning_tokens": 0, "audio_tokens": 0},
        "prompt_tokens_details": {"cached_tokens": 0, "audio_tokens": 0},
    })
    assert (u.input_tokens, u.output_tokens, u.total_tokens) == (13, 8, 21)


# --- Golden cost vectors ---------------------------------------------------

def test_v1_base():
    c = compute_cost(_u(1000, 500), PLAN_TIERED)
    assert c.total_cost == Decimal("0.0018")          # 0.0006 + 0.0012

def test_v2_cached_discount():
    c = compute_cost(_u(1000, 500, cached=800), PLAN_TIERED)
    # 200/1e6*0.6 + 500/1e6*2.4 + 800/1e6*0.12
    assert c.total_cost == Decimal("0.001416")
    assert c.cached_cost == Decimal("0.000096")

def test_v3_reasoning_folded_into_output():
    # no reasoning_price → reasoning billed at output price → same as base
    c = compute_cost(_u(1000, 500, reasoning=300), PLAN_TIERED)
    assert c.total_cost == Decimal("0.0018")
    assert c.reasoning_cost == Decimal("0")

def test_v4_reasoning_priced_separately():
    c = compute_cost(_u(1000, 500, reasoning=300), PLAN_REASONING)
    # 1000/1e6*0.6 + 200/1e6*2.4 + 300/1e6*6.0
    assert c.total_cost == Decimal("0.00288")
    assert c.reasoning_cost == Decimal("0.0018")

def test_v5_512k_tier_doubles():
    c = compute_cost(_u(600_000, 1000), PLAN_TIERED)
    # tier1: 600000/1e6*1.2 + 1000/1e6*4.8
    assert c.total_cost == Decimal("0.7248")
    assert c.tier_min_input_tokens == 512_000

def test_v6_tier_boundary_inclusive():
    c = compute_cost(_u(512_000, 0), PLAN_TIERED)
    assert c.tier_min_input_tokens == 512_000
    assert c.total_cost == Decimal("0.6144")          # 512000/1e6*1.2

def test_v7_cache_write_folded_into_input():
    # realistic: prompt=3000 subsumes cached=1500 + cache_creation=500 → input=1000.
    # no cache_creation_price → cache-write folded into input (GA behavior), NO double count.
    c = compute_cost(_u(3000, 100, cached=1500, cache_creation=500), PLAN_TIERED)
    # input_billable = 1000+500=1500 → 1500*0.6/1e6 + 100*2.4/1e6 + 1500*0.12/1e6
    assert c.total_cost == Decimal("0.00132")
    assert c.cache_creation_cost == Decimal("0")

def test_v8_cache_write_priced_separately():
    # cache-write billed once at its own price; input is pure (no double count)
    c = compute_cost(_u(3000, 100, cached=1500, cache_creation=500), PLAN_CACHE_WRITE)
    # 1000*0.6/1e6 + 100*2.4/1e6 + 1500*0.12/1e6 + 500*0.75/1e6
    assert c.total_cost == Decimal("0.001395")
    assert c.cache_creation_cost == Decimal("0.000375")
    assert c.input_cost == Decimal("0.0006")   # 1000 pure input, NOT 1500

def test_v9_precision_round_half_up_to_1e10():
    # 1/1e6 * 0.00005 = 5e-11 → quantize(1e-10, HALF_UP) = 1e-10
    c = compute_cost(_u(1, 0), PLAN_PRECISION)
    assert c.total_cost == Decimal("0.0000000001")


# --- Idempotency -----------------------------------------------------------

def test_event_id_stable_and_distinct():
    a = make_event_id("req-123", 0)
    assert a == make_event_id("req-123", 0)            # stable
    assert a != make_event_id("req-123", 1)            # attempt distinguishes
    assert a != make_event_id("req-999", 0)            # request distinguishes
    assert len(a) == 64                                 # sha256 hex

def test_event_id_requires_request_id():
    with pytest.raises(ValueError):
        make_event_id("", 0)

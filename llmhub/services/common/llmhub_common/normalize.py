"""Usage normalization — raw upstream usage → canonical NormalizedUsage (§6.5).

Verified against the live test endpoint (llm-proxy.forgeax.com, 2026-06):
  usage.prompt_tokens / completion_tokens / total_tokens
  usage.prompt_tokens_details.cached_tokens         (cache-read; OpenAI & Anthropic)
  usage.completion_tokens_details.reasoning_tokens  (reasoning models)
  usage.cache_creation_input_tokens                 (Anthropic cache-write, top-level)

CRITICAL: sub-items live in the *raw* usage object (LiteLLM
standard_logging_object.metadata.usage_object); the flat top-level
prompt/completion/total carry NO decomposition. Never bill off the flat fields.
"""
from __future__ import annotations

from .schemas import NormalizedUsage


def _i(v) -> int:
    try:
        return max(int(v or 0), 0)
    except (TypeError, ValueError):
        return 0


def normalize_usage(raw: dict | None) -> NormalizedUsage:
    raw = raw or {}
    ptd = raw.get("prompt_tokens_details") or {}
    ctd = raw.get("completion_tokens_details") or {}

    prompt = _i(raw.get("prompt_tokens"))
    completion = _i(raw.get("completion_tokens"))
    cached = _i(ptd.get("cached_tokens"))
    reasoning = _i(ctd.get("reasoning_tokens"))
    # Anthropic cache-write is a top-level field; also accept a nested fallback.
    cache_creation = _i(
        raw.get("cache_creation_input_tokens")
        or ptd.get("cache_creation_tokens")
    )

    # prompt_tokens SUBSUMES both cache-read (cached) and cache-write (cache_creation)
    # — verified against LiteLLM's Anthropic usage transform: prompt_tokens =
    # input + cache_read + cache_creation. Subtract BOTH so input_tokens is the pure
    # full-price input; cache-read and cache-write are then billed on their own lines.
    # (For OpenAI/forgeax, cache_creation is 0, so this is a no-op there.)
    input_tokens = max(prompt - cached - cache_creation, 0)
    output_tokens = max(completion - reasoning, 0)
    total_tokens = input_tokens + output_tokens  # §6.2 billable total

    return NormalizedUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_input_tokens=cached,
        cache_creation_tokens=cache_creation,
        reasoning_tokens=reasoning,
        total_tokens=total_tokens,
    )

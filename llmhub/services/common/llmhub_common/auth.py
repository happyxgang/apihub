"""API key hashing — keys are never stored in plaintext (architecture §15, §20).

The gateway and seed compute the same hash so usage events attribute to the
right account. Production uses LiteLLM virtual keys (user_api_key_hash already
present in standard_logging_object, §04); this helper keeps the hash consistent.
"""
from __future__ import annotations

import hashlib
import secrets

KEY_PREFIX = "sk-hub-v1-"


def hash_api_key(plaintext: str) -> str:
    return hashlib.sha256(plaintext.strip().encode("utf-8")).hexdigest()


def generate_api_key(prefix: str = KEY_PREFIX) -> tuple[str, str, str]:
    """Mint a virtual key. Returns (plaintext, sha256_hash, display_prefix).
    Plaintext is shown to the caller exactly once; only the hash is stored."""
    plaintext = f"{prefix}{secrets.token_urlsafe(24)}"
    return plaintext, hash_api_key(plaintext), plaintext[: len(prefix) + 4]

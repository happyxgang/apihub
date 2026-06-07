"""Strong idempotency key (architecture §9.3).

event_id = sha256(request_id ":" attempt_no)

The same logical request attempt always maps to the same event_id, so a
duplicated usage event (Kafka at-least-once, retries, replay) deduplicates on
the UsageEvent PK and the WalletTransaction unique key — 不丢不重.
"""
from __future__ import annotations

import hashlib


def make_event_id(request_id: str, attempt_no: int = 0) -> str:
    if not request_id:
        raise ValueError("request_id is required for idempotency key")
    digest = hashlib.sha256(f"{request_id}:{int(attempt_no)}".encode("utf-8"))
    return digest.hexdigest()

"""Integration: gateway-callback payload → metering.ingest → billing.charge → wallet.

Asserts the red-line end-to-end on a real DB (SQLite): correct decomposition &
cost persisted, wallet debited once, and a replayed event neither double-charges
nor double-records (the two-layer idempotency: UsageEvent PK + WalletTransaction).
"""
import importlib.util
import pathlib
from decimal import Decimal

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]  # llmhub/


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


billing = _load("billing_pricing", "services/billing/app/pricing.py")
metering = _load("billing_metering", "services/billing/app/metering.py")

from llmhub_common import UsageEventIn  # noqa: E402
from llmhub_common.db import SessionLocal, init_db  # noqa: E402
from llmhub_common.models import (  # noqa: E402
    Account,
    PricingPlanRow,
    UsageEvent,
    Wallet,
    WalletTransaction,
)

ACCT = "acct_test"


@pytest.fixture(autouse=True)
def seeded():
    billing.clear_cache()
    init_db()
    with SessionLocal() as s:
        # clean slate
        for m in (WalletTransaction, UsageEvent, Wallet, Account, PricingPlanRow):
            s.query(m).delete()
        s.add(PricingPlanRow(
            pricing_version="it-1", model="minimax-m3", region="default",
            variant="hosted", currency="USD",
            tiers=[
                {"min_input_tokens": 0, "input_price": "0.6", "output_price": "2.4",
                 "cached_price": "0.12", "cache_creation_price": None, "reasoning_price": None},
                {"min_input_tokens": 512000, "input_price": "1.2", "output_price": "4.8",
                 "cached_price": "0.24", "cache_creation_price": None, "reasoning_price": None},
            ],
        ))
        s.add(Account(account_id=ACCT, name="t"))
        s.add(Wallet(wallet_id="wal_t", account_id=ACCT, balance_usd=Decimal("10.000000"),
                     cash_balance=Decimal("10.000000")))
        s.commit()
    yield


def _charge_fn(**kw):
    """Simulates the HTTP call to billing-svc — separate session/transaction."""
    with SessionLocal() as s2:
        res = billing.charge(s2, kw["event_id"], kw["account_id"], kw["model"],
                             kw["usage"], kw["region"], kw["variant"])
        s2.commit()
        return res


def _ingest(payload):
    with SessionLocal() as s:
        out = metering.ingest(s, payload, _charge_fn)
        s.commit()
        return out


def _payload(request_id, prompt=600000, completion=1000, cached=0, reasoning=0):
    return UsageEventIn(
        request_id=request_id, account_id=ACCT, model="minimax-m3",
        raw_usage={
            "prompt_tokens": prompt, "completion_tokens": completion,
            "prompt_tokens_details": {"cached_tokens": cached},
            "completion_tokens_details": {"reasoning_tokens": reasoning},
        },
    )


def _wallet_balance():
    with SessionLocal() as s:
        return Decimal(str(s.get(Wallet, "wal_t").balance_usd))


def test_first_event_charges_correctly():
    out = _ingest(_payload("r1"))
    assert out.deduplicated is False
    assert out.wallet_debited is True
    # 600k prompt → tier 512k: 600000/1e6*1.2 + 1000/1e6*4.8 = 0.7248
    assert out.cost.total_cost == Decimal("0.7248")
    assert _wallet_balance() == Decimal("9.275200")   # 10 - 0.7248


def test_replay_is_idempotent():
    first = _ingest(_payload("r1"))
    assert first.deduplicated is False
    bal_after_first = _wallet_balance()

    replay = _ingest(_payload("r1"))          # exact same request_id+attempt
    assert replay.deduplicated is True
    assert _wallet_balance() == bal_after_first  # no double debit

    with SessionLocal() as s:
        assert s.query(UsageEvent).count() == 1
        assert s.query(WalletTransaction).count() == 1


def test_distinct_requests_each_charge():
    _ingest(_payload("r1"))
    _ingest(_payload("r2"))
    with SessionLocal() as s:
        assert s.query(UsageEvent).count() == 2
        assert s.query(WalletTransaction).count() == 2
    # two identical 0.7248 charges
    assert _wallet_balance() == Decimal("8.550400")   # 10 - 2*0.7248


def test_provider_prefixed_model_matches_plan():
    # gateway records `openai/minimax-m3`; must still match the `minimax-m3` plan,
    # NOT miss into the default/error path (fixture seeds no __default__).
    p = UsageEventIn(request_id="rp1", account_id=ACCT, model="openai/minimax-m3",
                     raw_usage={"prompt_tokens": 1000, "completion_tokens": 500})
    out = _ingest(p)
    assert out.cost.total_cost == Decimal("0.0018")   # tier0: 1000*0.6/1e6 + 500*2.4/1e6


def test_failed_status_is_not_billed():
    bal0 = _wallet_balance()
    p = UsageEventIn(request_id="rf1", account_id=ACCT, model="minimax-m3", status="failed",
                     raw_usage={"prompt_tokens": 1000, "completion_tokens": 500})
    out = _ingest(p)
    assert out.wallet_debited is False
    assert _wallet_balance() == bal0
    with SessionLocal() as s:
        assert s.get(UsageEvent, out.event_id).charge_status == "skipped"
        assert s.query(WalletTransaction).filter_by(event_id=out.event_id).count() == 0


def test_pending_charge_recovered_on_replay():
    p = _payload("rr1", prompt=1000, completion=500)

    def boom(**kw):
        raise RuntimeError("billing down")

    with SessionLocal() as s:                       # first ingest: billing fails
        out1 = metering.ingest(s, p, boom)
        s.commit()
    assert out1.wallet_debited is False
    with SessionLocal() as s:
        assert s.get(UsageEvent, out1.event_id).charge_status == "pending"

    bal0 = _wallet_balance()
    out2 = _ingest(p)                                # replay: recovers, charges once
    assert out2.deduplicated is True and out2.wallet_debited is True
    with SessionLocal() as s:
        assert s.get(UsageEvent, out1.event_id).charge_status == "charged"
        assert s.query(WalletTransaction).filter_by(event_id=out1.event_id).count() == 1
    assert _wallet_balance() < bal0


def test_decomposition_persists_through_pipeline():
    out = _ingest(_payload("r3", prompt=1000, completion=500, cached=800, reasoning=300))
    with SessionLocal() as s:
        ev = s.get(UsageEvent, out.event_id)
        assert ev.input_tokens == 200       # 1000 - 800
        assert ev.output_tokens == 200      # 500 - 300
        assert ev.cached_input_tokens == 800
        assert ev.reasoning_tokens == 300
        # tier0 (prompt_length=1000): 200/1e6*0.6 + 500/1e6*2.4 + 800/1e6*0.12
        assert Decimal(str(ev.computed_cost_usd)) == Decimal("0.001416")

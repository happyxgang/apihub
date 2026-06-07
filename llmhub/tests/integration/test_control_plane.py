"""control-plane: virtual-key lifecycle (issue → verify → revoke) against a real DB."""
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cp = _load("cp_service", "services/control-plane/app/service.py")

from llmhub_common import hash_api_key  # noqa: E402
from llmhub_common.db import SessionLocal, init_db  # noqa: E402
from llmhub_common.models import Account, ApiKey, Wallet  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    init_db()
    with SessionLocal() as s:
        for m in (ApiKey, Wallet, Account):
            s.query(m).delete()
        s.commit()
    yield


def test_issue_and_verify_key():
    # separate committed steps, mirroring separate API requests
    with SessionLocal() as s:
        cp.create_account(s, "acctX", "X", "10")
        s.commit()
    with SessionLocal() as s:
        res = cp.issue_key(s, "acctX", alias="k1", rpm_limit=42)
        s.commit()
        key = res["api_key"]
    assert key.startswith("sk-hub-v1-")
    with SessionLocal() as s:
        v = cp.verify_key(s, key)
    assert v["valid"] and v["account_id"] == "acctX" and v["rpm_limit"] == 42


def test_revoke_blocks_verify():
    with SessionLocal() as s:
        cp.create_account(s, "acctY", "Y", "0")
        s.commit()
    with SessionLocal() as s:
        key = cp.issue_key(s, "acctY")["api_key"]
        s.commit()
    with SessionLocal() as s:
        assert cp.revoke_key(s, hash_api_key(key)) is True
        s.commit()
    with SessionLocal() as s:
        assert cp.verify_key(s, key)["valid"] is False


def test_verify_unknown_key():
    with SessionLocal() as s:
        assert cp.verify_key(s, "sk-hub-v1-does-not-exist")["valid"] is False


def test_create_account_funds_wallet():
    with SessionLocal() as s:
        cp.create_account(s, "acctZ", "Z", "25.000000")
        s.commit()
    with SessionLocal() as s:
        w = s.query(Wallet).filter_by(account_id="acctZ").one()
        assert str(w.balance_usd) == "25.000000"

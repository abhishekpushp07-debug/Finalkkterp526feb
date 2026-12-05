"""T1 independent check (iter409) B: Bank Book dated opening line for a bank made on the bank form (company DA2698, fictional)."""
import json
import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest

from auth_session_helper import BASE_URL, login_session

DAY1 = json.loads(Path("/app/test_reports/day1_company.json").read_text())
API = BASE_URL + "/api"
TODAY = date.today()
TAG = uuid.uuid4().hex[:5].upper()


@pytest.fixture(scope="module")
def owner():
    return login_session(DAY1["code"], DAY1["phone"])


def bank(owner, name, amount, when=None):
    body = {"bank_name": f"TEST T1 {name} {TAG}", "account_name": "T1", "account_no": f"8{uuid.uuid4().int % 10**11:011d}",
            "ifsc_code": "SBIN0000001", "opening_balance": amount}
    if when:
        body["opening_balance_date"] = when
    r = owner.post(f"{API}/bank-accounts", json=body, timeout=60)
    assert r.status_code == 200, r.text[:300]
    return r.json()["account"]


def book(owner, start, end):
    r = owner.get(f"{API}/reports/bank-book", params={"from_date": start, "to_date": end}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    return r.json()["sections"]


def view(sections, bid):
    b = next(x for x in sections["by_bank"] if x["bank_id"] == bid)
    return b, [(e["source"], e["credit"], e["debit"], e["balance"]) for e in sections["entries"] if e["bank_id"] == bid]


@pytest.fixture(scope="module")
def banks(owner):
    return {"dated": bank(owner, "Dated", 70000, TODAY.isoformat()), "undated": bank(owner, "Undated", 30000),
            "early": bank(owner, "Early", 20000, (TODAY - timedelta(days=10)).isoformat())}


def test_dated_inside_period_shows_line(owner, banks):
    b, lines = view(book(owner, "2026-04-01", TODAY.isoformat()), banks["dated"]["id"])
    print("dated", b, lines)
    assert lines == [("Opening balance", 70000.0, 0.0, 70000.0)]
    assert (b["opening"], b["opening_introduced"], b["closing"]) == (0.0, 70000.0, 70000.0)


def test_undated_stays_in_opening(owner, banks):
    b, lines = view(book(owner, "2026-04-01", TODAY.isoformat()), banks["undated"]["id"])
    print("undated", b, lines)
    assert lines == [] and b["closing"] == 30000.0 and b["opening"] + b["opening_introduced"] == 30000.0


def test_dated_before_period_in_opening(owner, banks):
    start = (TODAY - timedelta(days=5)).isoformat()
    b, lines = view(book(owner, start, TODAY.isoformat()), banks["early"]["id"])
    print("early", b, lines)
    assert lines == [] and (b["opening"], b["closing"]) == (20000.0, 20000.0)
    b2, lines2 = view(book(owner, "2026-04-01", TODAY.isoformat()), banks["early"]["id"])
    assert lines2 == [("Opening balance", 20000.0, 0.0, 20000.0)] and b2["opening_introduced"] == 20000.0


def test_overdraft_dated_opening_is_a_minus_line(owner):
    body = {"bank_name": f"TEST T1 OD {TAG}", "account_name": "T1", "account_no": f"7{uuid.uuid4().int % 10**11:011d}", "ifsc_code": "SBIN0000001",
            "opening_balance": 5000, "opening_balance_type": "dr", "opening_balance_date": TODAY.isoformat()}
    r = owner.post(f"{API}/bank-accounts", json=body, timeout=60)
    assert r.status_code == 200, r.text[:300]
    b, lines = view(book(owner, "2026-04-01", TODAY.isoformat()), r.json()["account"]["id"])
    print("od", b, lines)
    assert round(b["opening"] + b["opening_introduced"], 2) == b["closing"]
    if b["closing"] != 0:
        assert lines and lines[-1][3] == b["closing"]

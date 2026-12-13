"""Iter 372: Checking golden rule, Phase 2, pocket 2.6 Other income (ST7301; final-Rejects two kept TEST entries; ~70 s).

A final Rejected other-income entry stays in its list (named Rejected) but counts in no income report, cash book or bank book.
Its Edit sends it back to Checking (unchecked) and it counts again from then on.
Fixtures: OI00032 (bank 1234, unchecked -> 2nd Opinion -> Rejected) and OI00001 (cash 2500, already in 2nd Opinion -> Rejected)."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from rejected_rule import RULE_ON

API = f"{BASE_URL}/api"
OI32, OI01 = "8c911525-760f-4544-bf3a-80b030b259c6", "a77407b7-39e3-4f85-ac68-0479071f243b"


def entry(person, eid):
    return person.get(f"{API}/other-income/entries/{eid}").json()["entry"]


def decide(person, ids):
    sid = str(uuid.uuid4())
    for eid in ids:
        assert person.post(f"{API}/checking/other_income/{eid}/open", json={"page_session_id": sid}).status_code == 200
    time.sleep(31)
    return [person.post(f"{API}/checking/other_income/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True,
            "comment": "TEST RJ other income pocket 2.6"}) for eid in ids]


def ledger_ids(owner):
    r = owner.get(f"{API}/other-income/reports/ledger", params={"date_from": "2026-04-01"})
    assert r.status_code == 200, r.text
    return str(r.json())


@pytest.fixture(scope="module")
def flow():
    owner, first, second = (login_session("ST7301", p) for p in ("9111107301", "9111107303", "9111107304"))
    for eid in (OI32, OI01):   # a run before left it final Rejected: the operator's Edit sends it back first (the rule this file proves)
        if entry(owner, eid).get("checked_status") == "rejected":
            assert owner.put(f"{API}/other-income/entries/{eid}", json={"remarks": "TEST RJ sent back for a new run"}).status_code == 200
    before = {eid: entry(owner, eid) for eid in (OI32, OI01)}
    first_ids = [eid for eid, e in before.items() if (e.get("checked_status") or "unchecked") != "flagged"]
    firsts = decide(first, first_ids) if first_ids else []
    me = second.get(f"{API}/auth/me").json()
    second_id = me.get("id") or me.get("user", {}).get("id")
    by_second = [eid for eid in (OI32, OI01) if entry(owner, eid).get("flagged_by") != second_id]
    finals = decide(second, by_second)
    return dict(owner=owner, before=before, firsts=firsts, finals=finals, by_second=by_second)


def test_other_income_switched_on():
    assert "other_income" in RULE_ON


def test_final_reject(flow):
    assert all(r.status_code == 200 and r.json()["checked_status"] == "flagged" for r in flow["firsts"]), [r.text for r in flow["firsts"]]
    assert flow["by_second"] == [OI32, OI01]
    assert all(r.status_code == 200 and r.json()["checked_status"] == "rejected" for r in flow["finals"]), [r.text for r in flow["finals"]]


def test_rejected_income_out_of_ledger_but_listed(flow):
    owner = flow["owner"]
    text = ledger_ids(owner)
    assert OI32 not in text and OI01 not in text
    listed = str(owner.get(f"{API}/other-income/entries", params={"limit": 200, "auto_sync_fd": False}).json())
    assert OI32 in listed and OI01 in listed


def test_edit_sends_back_to_checking_and_counts_again(flow):
    owner = flow["owner"]
    r = owner.put(f"{API}/other-income/entries/{OI32}", json={"remarks": "TEST RJ corrected after reject"})
    assert r.status_code == 200, r.text
    assert entry(owner, OI32)["checked_status"] == "unchecked"
    assert OI32 in ledger_ids(owner)

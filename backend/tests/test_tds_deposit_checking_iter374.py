"""Iter 374: Phase 5 — an Individual TDS deposit of a bill is its own Checking entry, can be edited, and may carry a future date.
Owner rule 2026-12. Writes kept TEST deposits (Rs 2 a run) on ST7301 BILL00136 (Individual TDS 30, checked); ~70 s (two 31 s reviews).
The checked bill stays checked; the deposit goes to Checking; Edit sends it to Checking again; a final Rejected deposit counts
nowhere (the bill's deposited / still-to-deposit amounts ignore it) until it is edited."""
import time
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from auth_session_helper import BASE_URL, login_session
from rejected_rule import RULE_ON

API = f"{BASE_URL}/api"
BILL, BANK = "4a52772f-b939-41bc-b367-5213d80fd384", "655a7ef4-1c96-4f8e-9ea6-37d462d5d757"
ROOT = f"{API}/supplier-settlements/bills/{BILL}"
FUTURE = (date.today() + timedelta(days=10)).isoformat()
DAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # plan 12 Dec Phase 2: a TDS deposit is never dated after today (the old future-date rule is gone)


def position(owner):
    r = owner.get(f"{ROOT}/position")
    assert r.status_code == 200, r.text
    return r.json()


def decide(person, eid):
    sid = str(uuid.uuid4())
    assert person.post(f"{API}/checking/bill_withholding_remittances/{eid}/open", json={"page_session_id": sid}).status_code == 200
    time.sleep(31)
    return person.post(f"{API}/checking/bill_withholding_remittances/{eid}/verify",
                       json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST RJ TDS deposit"})


@pytest.fixture(scope="module")
def flow():
    owner, first, second = (login_session("ST7301", p) for p in ("9111107301", "9111107303", "9111107304"))
    start = position(owner)
    if start["position"]["withholding_due"] < 2:   # each run keeps Rs 2 deposited on this Rs 30 bill
        pytest.skip("BILL00136 has no Individual TDS left to deposit")
    body = {"effective_date": FUTURE, "amount": 1, "bank_account_id": BANK, "reference": f"TEST RJ TDS {uuid.uuid4().hex[:8]}",
            "reason": "TEST Individual TDS deposit"}
    ahead = owner.post(f"{ROOT}/withholding-remittances", json=body)
    assert ahead.status_code == 400 and "aaj ke baad" in ahead.text, ahead.text
    body["effective_date"] = DAY
    made = owner.post(f"{ROOT}/withholding-remittances", json=body)
    assert made.status_code == 200, made.text
    rid = made.json()["remittance"]["id"]
    return dict(owner=owner, first=first, second=second, start=start, body=body, rid=rid, made=made.json())


def test_switched_on():
    assert "bill_withholding_remittances" in RULE_ON


def test_future_deposit_is_its_own_checking_entry(flow):
    after = position(flow["owner"])
    assert after["checked_status"] == "checked"                   # the bill keeps its check
    assert flow["made"]["remittance"]["checked_status"] == "unchecked" and flow["made"]["remittance"]["remittance_date"] == DAY
    assert round(after["position"]["withholding_remitted"] - flow["start"]["position"]["withholding_remitted"], 2) == 1
    detail = flow["first"].get(f"{API}/checking/bill_withholding_remittances/{flow['rid']}/detail")
    assert detail.status_code == 200, detail.text


def test_edit_changes_it_and_sends_it_to_checking(flow):
    owner = flow["owner"]
    r = owner.put(f"{ROOT}/withholding-remittances/{flow['rid']}", json={**flow["body"], "amount": 2, "reason": "TEST edit: amount 2"})
    assert r.status_code == 200 and r.json()["remittance"]["checked_status"] == "unchecked", r.text
    assert round(position(owner)["position"]["withholding_remitted"] - flow["start"]["position"]["withholding_remitted"], 2) == 2
    too_much = owner.put(f"{ROOT}/withholding-remittances/{flow['rid']}", json={**flow["body"], "amount": 1000, "reason": "TEST too much"})
    assert too_much.status_code == 409


def test_final_reject_counts_nowhere_until_edited(flow):
    owner = flow["owner"]
    assert decide(flow["first"], flow["rid"]).json()["checked_status"] == "flagged"
    final = decide(flow["second"], flow["rid"])
    assert final.status_code == 200 and final.json()["checked_status"] == "rejected", final.text
    assert position(owner)["position"]["withholding_remitted"] == flow["start"]["position"]["withholding_remitted"]
    rows = position(owner)["remittances"]
    assert any(r["id"] == flow["rid"] and r["checked_status"] == "rejected" for r in rows)   # still listed, named Rejected
    fixed = owner.put(f"{ROOT}/withholding-remittances/{flow['rid']}", json={**flow["body"], "amount": 2, "reason": "TEST fix after reject"})
    assert fixed.status_code == 200 and fixed.json()["remittance"]["checked_status"] == "unchecked"
    assert round(position(owner)["position"]["withholding_remitted"] - flow["start"]["position"]["withholding_remitted"], 2) == 2

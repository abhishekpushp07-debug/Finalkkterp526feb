"""Iter 405: Phase 3 loan rate changes Rejected rule (ST7301, a new TEST loan per run; ~75 s, two 31 s Checking rounds).
A final Rejected rate change never happened: interest runs on the earlier rate again (effective rate, interest figures); it stays in
the loan's Rate changes history named Rejected; the fix is a new rate change on the same date (the Rejected one no longer blocks it)."""
import time
import uuid

import pytest

from auth_session_helper import login_session
from test_rejected_openings_iter396 import API, TAG, call, ok, one, party
from test_rejected_stock_iter370 import TODAY


def stats(owner, loan):
    return ok(call(owner.get, f"{API}/loans-v2/{loan}"))["stats"]


def rate(owner, loan, value):
    return call(owner.post, f"{API}/loans-v2/{loan}/rate-changes", json={"date": TODAY, "interest_rate": value, "reason": f"TEST {TAG} rate"})


def review(person, eid, status):
    ok(call(person.post, f"{API}/checking/loan_rate_events/{eid}/open", json={"page_session_id": f"t405 {TAG} {uuid.uuid4()}"}))
    time.sleep(31)
    return call(person.post, f"{API}/checking/loan_rate_events/{eid}/verify", json={"checked_status": status, "checkbox_confirmed": True,
                                                                                 "comment": f"TEST {TAG} {status}"})


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    site = next(s["id"] for s in ok(call(owner.get, f"{API}/sites"))["sites"] if s["name"] == "S1 Site")
    lender = party(owner, "lender", site, "RateLender")
    loan = ok(call(owner.post, f"{API}/loans-v2", json={"lender_type": "PARTY", "lender_party_id": lender["id"], "loan_name": f"TEST {TAG} Rate Loan",
        "start_date": TODAY, "principal_amount": 1000, "principal_basis": "drawdowns", "interest_rate": 12, "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY", "day_count_convention": "ACTUAL/365", "tenure_months": 12, "site_id": site}))["loan"]
    start = stats(owner, loan["id"])
    event = ok(rate(owner, loan["id"], 9))["rate_event"]
    changed = stats(owner, loan["id"])
    first_answer = review(first, event["id"], "rejected")
    pending = stats(owner, loan["id"])
    second_answer = review(second, event["id"], "rejected")
    return dict(owner=owner, loan=loan, event=event, start=start, changed=changed, pending=pending, first=first_answer, second=second_answer)


def test_rate_change_counts_until_the_final_reject(env):
    assert env["start"]["effective_interest_rate"] == 12 and env["changed"]["effective_interest_rate"] == 9, (env["start"], env["changed"])
    assert env["first"].status_code == 200 and env["first"].json()["checked_status"] == "flagged", env["first"].text[:300]
    assert env["pending"]["effective_interest_rate"] == 9                                   # 2nd Opinion still counts


def test_final_rejected_rate_change_never_happened(env):
    assert env["second"].status_code == 200 and env["second"].json()["checked_status"] == "rejected", env["second"].text[:300]
    assert stats(env["owner"], env["loan"]["id"]) == env["start"]
    assert one("loan_rate_events", env["event"]["id"])["checked_status"] == "rejected"
    rows = ok(call(env["owner"].get, f"{API}/loans-v2/{env['loan']['id']}/history", params={"kind": "rates"}))["entries"]
    assert [(r["id"], r["checked_status"]) for r in rows] == [(env["event"]["id"], "rejected")]          # still in its history


def test_a_new_rate_change_on_the_same_date_fixes_it(env):
    fixed = ok(rate(env["owner"], env["loan"]["id"], 10))["rate_event"]
    assert stats(env["owner"], env["loan"]["id"])["effective_interest_rate"] == 10
    assert rate(env["owner"], env["loan"]["id"], 11).status_code == 409                         # a live one on that date still blocks
    rows = ok(call(env["owner"].get, f"{API}/loans-v2/{env['loan']['id']}/history", params={"kind": "rates"}))["entries"]
    assert {r["id"]: r.get("checked_status", "unchecked") for r in rows} == {env["event"]["id"]: "rejected", fixed["id"]: "unchecked"}

"""Iter 388: Phase 3 salary slip Rejected rule (ST7301 TEST slips of 2026-10; ~70 s, two 31 s reviews).

X 'TEST S1 Edit 29114109' (plain) and T 'TEST S2 HraTds 29114643' (Salary TDS line) are final Rejected: still in the slip list (named
Rejected) but out of the dues, the Salary Register and the Salary TDS still to deposit; no payout on them; Correct slip brings them back.
G 'TEST S1 Plain 29153358' has live payouts, so its final Reject waits (409) and the 2nd Opinion approves it instead."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
X, T, G = "2a9e2889-3dab-454e-aea7-37a6ccc5fe80", "c7413980-f0db-41d6-91c9-7df7ac37b996", "b51d1ef4-0add-47f9-b113-41ec9b29dc05"
MONTH = "2026-10"


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def slip(ident):
    return _db(lambda db: db.salary_slips.find_one({"id": ident}, {"_id": 0}))


def correct(owner, ident, words):
    ok(owner.put(f"{API}/salary-v2/slips/{ident}", json={"remarks": f"TEST iter388 {words}", "correction_reason": f"TEST iter388 {words}"}))


def dues(owner, staff_id):
    return ok(owner.get(f"{API}/salary-v2/home-kpis", params={"staff_id": staff_id}))["total_dues"]


def register_ids(owner, staff_id):
    rows = ok(owner.get(f"{API}/salary-v2/reports/salary-register", params={"month": MONTH, "staff_id": staff_id}))["sections"]["salary_slips"]
    return {r.get("source_id") for r in rows}


def tds_ids(owner):
    return {r["slip_id"] for r in ok(owner.get(f"{API}/salary-tds/pending", params={"month": MONTH}))["lines"]}


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    for ident in (X, T):   # a rerun starts from live slips
        if slip(ident).get("checked_status") in ("rejected", "flagged"):
            correct(owner, ident, "rerun reset")
    x, t = slip(X), slip(T)
    fx = {"owner": owner, "x": x, "t": t, "dues0": dues(owner, x["staff_id"]), "reg0": register_ids(owner, x["staff_id"]), "tds0": tds_ids(owner)}
    picks = [("salary_slips", X), ("salary_slips", T), ("salary_slips", G)]
    for person, words in ((first, "first reject"), (second, "final reject")):
        sid = str(uuid.uuid4())
        for module, eid in picks:
            ok(person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
        time.sleep(31)
        for module, eid in picks:
            r = person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST iter388 {words}"})
            if eid == G and person is second:
                fx["g_final"] = r
                fx["g_approve"] = person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST iter388 approve"})
            else:
                ok(r)
    return fx


def test_rejected_slip_stays_listed_but_counts_nowhere(env):
    owner, x, t = env["owner"], env["x"], env["t"]
    assert slip(X)["checked_status"] == "rejected" and slip(T)["checked_status"] == "rejected"
    listed = {s["id"]: s for s in ok(owner.get(f"{API}/salary-v2/slips", params={"month": MONTH, "staff_id": x["staff_id"], "limit": 200}))["slips"]}
    assert listed[X]["checked_status"] == "rejected"
    assert round(env["dues0"] - dues(owner, x["staff_id"]), 2) == round(x["net_salary"], 2)
    assert X in env["reg0"] and X not in register_ids(owner, x["staff_id"])
    assert T in env["tds0"] and T not in tds_ids(owner)


def test_no_payout_on_a_rejected_slip(env):
    owner = env["owner"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    r = owner.post(f"{API}/salary-v2/payments", json={"slip_id": X, "amount": 10, "payment_date": TODAY, "payment_mode": "bank",
                                                     "bank_account_id": bank, "remarks": "TEST iter388"})
    assert r.status_code == 409 and "Correct" in r.text
    party = env["x"].get("party_id")
    if party:
        pending = ok(owner.get(f"{API}/salary-v2/pending-slips-by-party/{party}"))["slips"]
        assert X not in {s["id"] for s in pending}


def test_final_reject_waits_while_payouts_stand(env):
    assert env["g_final"].status_code == 409 and "payout" in env["g_final"].text
    ok(env["g_approve"])
    assert slip(G)["checked_status"] == "checked"


def test_correct_slip_brings_it_back(env):
    owner, x = env["owner"], env["x"]
    correct(owner, X, "correct after reject")
    correct(owner, T, "correct after reject")
    assert slip(X)["checked_status"] == "unchecked" and slip(T)["checked_status"] == "unchecked"
    assert dues(owner, x["staff_id"]) == env["dues0"]
    assert X in register_ids(owner, x["staff_id"]) and T in tds_ids(owner)

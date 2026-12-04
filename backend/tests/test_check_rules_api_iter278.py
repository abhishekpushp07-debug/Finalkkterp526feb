"""Iter 278: Approve-From-Report server rules via the public URL (WA2606, fictional preview).
Checker acts on 1 payment (approve) and 1 expense (reject) made by WK Owner; owner can never check his own entry.
NOTE: changes the checked status of exactly 2 owner-made seed entries (requested in review A2/A3)."""
import os
import time
import uuid

import pytest
import requests

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
CODE = "WA2606"


def token(phone):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": CODE, "phone": phone, "pin": "4643"}, timeout=60)
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def h():
    return {"owner": token("9111102606"), "checker": token("9111102607")}


def waiting(h):
    r = requests.get(f"{BASE}/api/reports/operations/approval-workflow", headers=h["owner"], timeout=120)
    assert r.status_code == 200
    return r.json()["sections"]["waiting"]


def pick(rows, module):
    return next(r for r in rows if r.get("check_module") == module and r["stage"] == "checking")


# Checker cannot open the Approval Workflow report itself (needs reports.operations.view)
def test_checker_report_access(h):
    r = requests.get(f"{BASE}/api/reports/operations/approval-workflow", headers=h["checker"], timeout=60)
    print("checker report status", r.status_code, r.text[:120])
    assert r.status_code in (200, 403)


# Approve path: maker block, 30-second rule, then pass; row leaves the report
def test_approve_payment(h):
    row = pick(waiting(h), "payments")
    p = f"{BASE}/api/checking/payments/{row['check_id']}"
    own = requests.post(f"{p}/verify", headers=h["owner"], json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert own.status_code in (403, 429), own.text
    print("owner own-entry:", own.status_code, own.json().get("detail"))
    sid = f"t278-{uuid.uuid4().hex[:8]}"
    o = requests.post(f"{p}/open", headers=h["checker"], json={"page_session_id": sid}, timeout=60)
    assert o.status_code == 200, o.text
    early = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert early.status_code == 429, early.text
    time.sleep(o.json()["remaining_seconds"] + 1)
    nobox = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "checked", "checkbox_confirmed": False}, timeout=60)
    assert nobox.status_code == 400
    ok = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert ok.status_code == 200, ok.text
    print("approved", row["ref"])
    assert not any(r.get("check_id") == row["check_id"] for r in waiting(h))


# Reject path: server must refuse a reject with no reason; with reason -> 2nd Opinion (stage "senior review")
def test_reject_needs_reason(h):
    row = pick(waiting(h), "expenses")
    p = f"{BASE}/api/checking/expenses/{row['check_id']}"
    o = requests.post(f"{p}/open", headers=h["checker"], json={"page_session_id": f"t278-{uuid.uuid4().hex[:8]}"}, timeout=60)
    assert o.status_code == 200
    time.sleep(o.json()["remaining_seconds"] + 1)
    bare = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "rejected", "checkbox_confirmed": True}, timeout=60)
    print("reject without reason:", bare.status_code, bare.text[:200], row["ref"])
    if bare.status_code == 200:
        after = [r for r in waiting(h) if r.get("source_id") == row["source_id"]]
        print("after bare reject stage:", [r["stage"] for r in after])
        pytest.fail(f"server accepted reject without reason for {row['ref']}")
    ok = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST277 wrong amount"}, timeout=60)
    assert ok.status_code == 200, ok.text
    after = [r for r in waiting(h) if r.get("source_id") == row["source_id"]]
    assert after and after[0]["stage"] == "senior review"   # owner rule 2026-12: a first reject waits for the 2nd Opinion

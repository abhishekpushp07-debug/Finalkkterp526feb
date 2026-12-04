"""Iter 376: Phase 6 — Edit of an original Govt receipt (ST7301; makes and edits kept TEST receipts; ~40 s).

Edit is for an original receipt with nothing on it: a settlement / reversal sits on it -> 409 (reverse those first);
a settlement / reversal entry itself is never edited (409). Edit sends the receipt back to Checking; a checked receipt needs a reason."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_govt_iter371 import docs

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def env():
    found, events = docs()
    base = found["REC00026/2026-27"]
    owner = login_session("ST7301", "9111107301")
    body = {"receipt_date": base["receipt_date"], "site_id": base["site_id"], "ra_bill_no": "TEST RJ edit", "gross_amount": 1000,
            "tds_deduction": 20, "gst_deduction": 0, "retention_deduction": 0, "other_deduction": 0, "net_amount": 980,
            "payment_mode": "neft", "cheque_no": f"TEST-EDIT-{uuid.uuid4().hex[:8]}", "bank_account_id": base["bank_account_id"], "remarks": "TEST RJ"}
    r = owner.post(f"{API}/govt-receipts", json=body)
    assert r.status_code == 200, r.text
    return {"owner": owner, "found": found, "events": events, "body": body, "id": r.json()["receipt"]["id"]}


def test_edit_original_goes_back_to_checking(env):
    owner, rid = env["owner"], env["id"]
    body = {**env["body"], "gross_amount": 1200, "tds_deduction": 30, "net_amount": 1170}
    r = owner.put(f"{API}/govt-receipts/{rid}", json=body)
    assert r.status_code == 200, r.text
    got = owner.get(f"{API}/govt-receipts/{rid}").json()["receipt"]
    assert (got["gross_amount"], got["net_amount"], got["checked_status"], got["revision"]) == (1200, 1170, "unchecked", 2)
    bad = owner.put(f"{API}/govt-receipts/{rid}", json={**body, "net_amount": 1100})
    assert bad.status_code == 422


def test_entries_on_it_or_mirrors_are_not_edited(env):
    owner, found, events = env["owner"], env["found"], env["events"]
    with_events = next(e["receipt_id"] for e in events.values() if owner.get(f"{API}/govt-receipts/{e['receipt_id']}").status_code == 200)
    body = {**env["body"], "cheque_no": f"TEST-EDIT-{uuid.uuid4().hex[:8]}"}
    r = owner.put(f"{API}/govt-receipts/{with_events}", json=body)
    assert r.status_code == 409 and "settlement" in r.json()["detail"].lower(), r.text
    mirror = next(iter(events.values()))["mirror_receipt_id"]
    assert owner.put(f"{API}/govt-receipts/{mirror}", json=body).status_code == 409


def test_checked_receipt_needs_a_reason(env):
    owner, rid = env["owner"], env["id"]
    checker = login_session("ST7301", "9111107303")
    assert checker.post(f"{API}/checking/govt_receipts/{rid}/open", json={"page_session_id": str(uuid.uuid4())}).status_code == 200
    time.sleep(31)
    v = checker.post(f"{API}/checking/govt_receipts/{rid}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST edit"})
    assert v.status_code == 200, v.text
    body = {**env["body"], "gross_amount": 1200, "tds_deduction": 30, "net_amount": 1170, "remarks": "TEST RJ edited after check"}
    assert owner.put(f"{API}/govt-receipts/{rid}", json=body).status_code == 400
    r = owner.put(f"{API}/govt-receipts/{rid}", json={**body, "correction_reason": "TEST amount fixed"})
    assert r.status_code == 200, r.text
    got = owner.get(f"{API}/govt-receipts/{rid}").json()["receipt"]
    assert got["checked_status"] == "unchecked" and not got.get("checked_by") and got["correction_reason"] == "TEST amount fixed"

"""Iter 279: retest of verify rules (WA2606, fictional preview).
R1 reject/flag without reason -> 400 'Please add a reason'. R2 per-person 30-second clock.
Does NOT change any checked status (all verify calls here are expected to be refused)."""
import os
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


@pytest.fixture(scope="module")
def rows(h):
    r = requests.get(f"{BASE}/api/reports/operations/approval-workflow", headers=h["owner"], timeout=120)
    assert r.status_code == 200, r.text
    return r.json()["sections"]["waiting"]


def owner_made(rows, module=None):
    return [r for r in rows if r.get("check_module") and r["stage"] == "checking" and r.get("check_mine")
            and (module is None or r["check_module"] == module)]


# R4 (API side): check_mine present, internal _makers not leaked
def test_rows_have_check_mine_and_no_internal_fields(rows):
    checkable = [r for r in rows if r.get("check_module")]
    assert checkable
    assert all(isinstance(r.get("check_mine"), bool) for r in checkable)
    assert not any(k.startswith("_") for r in rows for k in r), "internal field leaked"


# R1: reject / flag without reason refused before maker / timer rules
@pytest.mark.parametrize("status", ["rejected", "flagged"])
@pytest.mark.parametrize("comment", [None, "", "   "])
def test_reason_required(h, rows, status, comment):
    row = owner_made(rows)[0]
    body = {"checked_status": status, "checkbox_confirmed": True}
    if comment is not None:
        body["comment"] = comment
    for who in ("checker", "owner"):  # owner is maker: reason rule still comes first
        r = requests.post(f"{BASE}/api/checking/{row['check_module']}/{row['check_id']}/verify", headers=h[who], json=body, timeout=60)
        assert r.status_code == 400, (who, r.text)
        assert r.json()["detail"] == "Please add a reason"


def test_invalid_status_first(h, rows):
    row = owner_made(rows)[0]
    r = requests.post(f"{BASE}/api/checking/{row['check_module']}/{row['check_id']}/verify", headers=h["checker"],
                      json={"checked_status": "bogus", "checkbox_confirmed": True}, timeout=60)
    assert r.status_code == 400 and "Invalid status" in r.json()["detail"]


# With a reason, maker rule still applies (owner rejecting own entry with reason is blocked)
def test_reason_given_maker_still_blocked(h, rows):
    row = owner_made(rows)[0]
    r = requests.post(f"{BASE}/api/checking/{row['check_module']}/{row['check_id']}/verify", headers=h["owner"],
                      json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST278 reason"}, timeout=60)
    assert r.status_code == 403, r.text


# R2: owner opened it; checker verifies without opening -> 429; checker /open starts his own clock
def test_per_person_clock(h, rows):
    row = [r for r in owner_made(rows) if r["check_module"] in ("bills", "payments", "challans", "expenses", "govt_receipts")][-1]   # types the WK checker may check
    p = f"{BASE}/api/checking/{row['check_module']}/{row['check_id']}"
    o1 = requests.post(f"{p}/open", headers=h["owner"], json={"page_session_id": f"t279o-{uuid.uuid4().hex[:6]}"}, timeout=60)
    assert o1.status_code == 200, o1.text
    v = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert v.status_code == 429, v.text
    assert v.json()["detail"] == "Open the entry and review it for 30 seconds first."
    sid = f"t279c-{uuid.uuid4().hex[:6]}"
    o2 = requests.post(f"{p}/open", headers=h["checker"], json={"page_session_id": sid}, timeout=60)
    assert o2.status_code == 200 and o2.json()["remaining_seconds"] >= 28, o2.text
    # checker without session id as well (any page_session_id) keeps his own clock
    o3 = requests.post(f"{p}/open", headers=h["checker"], json={}, timeout=60)
    assert o3.status_code == 200 and o3.json()["remaining_seconds"] >= 25, o3.text
    early = requests.post(f"{p}/verify", headers=h["checker"], json={"checked_status": "checked", "checkbox_confirmed": True}, timeout=60)
    assert early.status_code == 429 and "seconds remaining" in early.json()["detail"], early.text

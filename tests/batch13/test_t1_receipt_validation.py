"""Batch 13 T1: receipt settlement validation (H) - no successful writes."""
import sys
import pytest
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL

RID = "0403fe47-dc29-4617-a202-dedb33af72c8"
BANK = "02c9c65d-6f76-4214-ac41-c1d882ee11bd"
SITE_A = "784cea58-f95f-4a1a-9ecb-b02c01269803"


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


def _settle(s, **kw):
    body = {"component": "retention", "kind": "collection", "amount": 999999, "date": "2026-11-18",
            "reference": "B13-T1-INVALID", "reason": "B13 T1 invalid probe", "bank_account_id": BANK}
    body.update(kw)
    return s.post(f"{BASE_URL}/api/govt-receipts/{RID}/settlements", json=body)


# Old classification values are rejected (contract v2)
def test_recoverable_treatment_422(owner):
    r = owner.post(f"{BASE_URL}/api/govt-receipts", json={
        "receipt_date": "2026-11-18", "site_id": SITE_A, "gross_amount": 100, "tds_deduction": 0,
        "gst_deduction": 0, "retention_deduction": 0, "other_deduction": 0, "net_amount": 100,
        "tds_treatment": "recoverable", "bank_account_id": BANK, "cheque_no": "B13-T1-NEVER"})
    assert r.status_code == 422, r.text


def test_retention_over_pending_409(owner):
    r = _settle(owner)
    assert r.status_code == 409, r.text


def test_past_date_409(owner):
    r = _settle(owner, date="2026-11-01")
    assert r.status_code == 409, r.text
    assert "date" in r.text.lower()


@pytest.mark.parametrize("phone", ["9017532602", "9017532604"])
def test_viewer_cannot_settle(phone):
    s = login_session("FU1750", phone)
    r = _settle(s)
    assert r.status_code == 403, r.text

"""Iteration 255: the owner's three live bugs.
1. Company Insights must open when the company has an active loan from a BANK (bank accounts keep bank_name, not name).
2. Challan -> Bill convert: whoever has Bill Add + Challan View/Add gets it; nobody else (except Super Admin).
3. A screen crash report is accepted from any signed-in person.
Reads only, except one harmless POST /api/client-errors (a log line). NI0901 holds the bank loan "TEST Bank Loan (Insights repro)"."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CONVERT = "operations.challan.convert"
# (company, phone, should have convert): Bill Add + Challan View/Add -> yes.
PEOPLE = [
    ("NI0901", "9111100902", True),    # rbac v2: challan add + bill add
    ("JO2026", "9000000202", True),    # old designation: bill add + challan view
    ("ST7301", "9111107302", False),   # challan add, no bill
    ("NI0901", "9111100906", False),   # plain new joiner
    ("FU1750", "9017532604", False),   # read-only: sees both, adds none
]


def me(session):
    r = session.get(f"{BASE_URL}/api/auth/me", timeout=60)
    assert r.status_code == 200, r.text[:200]
    body = r.json()
    return body.get("user", body)


def test_insights_opens_with_a_bank_loan():
    owner = login_session("NI0901", "9111100901")
    loans = owner.get(f"{BASE_URL}/api/loans-v2", timeout=60).json()["loans"]
    bank_loans = [l for l in loans if l.get("lender_type") == "BANK" and l.get("status") == "active"]
    assert bank_loans, "NI0901 must keep one active bank loan: it is the data shape that broke live"
    r = owner.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", timeout=90)
    assert r.status_code == 200, r.text[:300]
    kpis = r.json()["kpis"]
    assert len(kpis) >= 40
    assert any(k.get("drilldown_type") == "loan_aggregate" for k in kpis)
    detail = owner.get(f"{BASE_URL}/api/loans-v2/{bank_loans[0]['id']}", timeout=60)
    assert detail.status_code == 200
    assert detail.json()["lender_display_name"] not in ("", None, "Unknown Bank")


@pytest.mark.parametrize("code,phone,expected", PEOPLE)
def test_convert_right_follows_bill_add_and_challan_view(code, phone, expected):
    user = me(login_session(code, phone))
    assert not user.get("is_super_admin") and not user.get("is_owner")
    keys = set(user.get("permission_keys") or [])
    rule = "finance.bill.create" in keys and bool(keys & {"operations.challan.view", "operations.challan.create"})
    assert rule == expected, "test person's rights changed"
    assert (CONVERT in keys) == expected
    assert ("challan_convert" in (user.get("permissions") or [])) == expected   # the Convert button reads this old code


@pytest.mark.parametrize("code,phone,expected", PEOPLE)
def test_convert_route_gate(code, phone, expected):
    session = login_session(code, phone)
    r = session.post(f"{BASE_URL}/api/challans/no-such-challan/convert-to-bill", json={"bill_date": "2026-11-23"}, timeout=60)
    if expected:
        assert r.status_code == 404, r.text[:200]   # allowed in: only the challan is missing
    else:
        assert r.status_code == 403 and CONVERT in r.text


def test_crash_report_from_a_plain_employee():
    session = login_session("NI0901", "9111100906")
    r = session.post(f"{BASE_URL}/api/client-errors", json={"route": "/pytest", "message": "TEST crash report iter255", "timestamp": "t"}, timeout=30)
    assert r.status_code == 200 and r.json() == {"ok": True}

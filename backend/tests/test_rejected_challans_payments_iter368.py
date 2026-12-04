"""Iter 368 (testing agent): independent checks of Phase 2 pockets 2.2 Challans + 2.3 Payments (ST7301, read-mostly).

Writes: only refused calls (409) - convert-to-bill of CH00024, reverse of PAY00580 / PAY00615. No data created."""
import pytest

from auth_session_helper import BASE_URL, login_session
from rejected_rule import counting, counts

API = f"{BASE_URL}/api"
CH24, CH19 = "745f4de1-b5df-4668-be92-9738ff7d2c4e", "c1bc0f40-2067-43bd-ac93-2dce0cafdfb4"
REJ_PAY = {"7c3c4520-583a-4016-98dc-56f0b11611b8", "6fb21f44-5913-4944-8169-c626dd6a5c2e",
           "7ef327cf-5e44-4f5d-a780-a8a245a68996", "0082ed26-249c-4dab-8d24-4720c17ed22e"}
REV616, PAY615 = "406a098f-f37d-477a-a7b7-a342f35eb835", "ebab603b-5883-4aad-a27c-9f5dc5950463"
SUPPLIER = "e6611284-e674-40aa-89c8-553e2c0bc019"
FY = {"date_from": "2026-04-01", "date_to": "2027-03-31"}


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


# --- rule unit: 2nd Opinion (flagged) and unchecked still count, only final rejected is out
def test_flagged_and_unchecked_still_count():
    assert counts({"checked_status": "flagged"}) and counts({"checked_status": "unchecked"}) and counts({})
    assert not counts({"checked_status": "rejected"})
    q = counting({"company_id": "c", "checked_status": "flagged"})
    assert q["checked_status"] == "flagged" and "$nor" in q


# --- Challans: visible in own list/page, cannot be billed, nothing created
def test_challan_shape_and_rejected_filter(owner):
    for cid in (CH24, CH19):
        j = owner.get(f"{API}/challans/{cid}").json()
        assert set(j) == {"challan"} and j["challan"]["checked_status"] == "rejected"
    rows = owner.get(f"{API}/challans", params={"checked_status": "rejected", "limit": 200}).json()["challans"]
    assert {CH24, CH19} <= {c["id"] for c in rows}
    assert all(c["checked_status"] == "rejected" for c in rows)


def test_challan_convert_refused_creates_nothing(owner):
    before = owner.get(f"{API}/bills", params={"limit": 1}).json().get("total")
    r = owner.post(f"{API}/challans/{CH24}/convert-to-bill", json={"bill_date": "2026-12-04"})
    assert r.status_code == 409 and r.json()["detail"].startswith("Rejected challan ka bill nahi banta"), r.text
    after = owner.get(f"{API}/bills", params={"limit": 1}).json().get("total")
    assert before == after
    c = owner.get(f"{API}/challans/{CH24}").json()["challan"]
    assert c["checked_status"] == "rejected" and c.get("status") != "converted"


def test_challan_register_summary_excludes_rejected(owner):
    s = owner.get(f"{API}/reports/operations/challan-register", params={"period": "all"}).json()["sections"]
    assert not {CH24, CH19} & {c["source_id"] for c in s["challans"]}
    assert round(sum(c["amount"] for c in s["challans"]), 2) == round(s["summary"]["challan_amount"], 2)


# --- Payments: list/page visibility, dashboards & reports leave them out
def test_payment_shape(owner):
    for pid in REJ_PAY | {REV616}:
        j = owner.get(f"{API}/payments/{pid}").json()
        assert set(j) >= {"payment"} and j["payment"]["checked_status"] == "rejected"


def test_dashboard_payments_exclude_rejected(owner):
    d = owner.get(f"{API}/dashboard/stats").json()
    rejected = owner.get(f"{API}/payments", params={"checked_status": "rejected", "limit": 200}).json()["payments"]
    everything = owner.get(f"{API}/payments", params={"limit": 1}).json()["total"]
    assert len(rejected) >= 5
    # plain list keeps rejected; dashboard count does not
    assert d["payments"]["total"] <= everything - len(rejected)


def test_payment_summary_and_register_exclude_rejected(owner):
    for path in ("/simple-reports/payments/summary", "/reports/payment-register"):
        j = owner.get(f"{API}{path}", params={**FY, "from_date": FY["date_from"], "to_date": FY["date_to"]}).json()
        ids = {p.get("id") or p.get("source_id") for p in j["sections"]["payments"]}
        assert ids and not (REJ_PAY | {REV616}) & ids, path
        assert PAY615 in ids, path


def test_rejected_only_when_asked(owner):
    j = owner.get(f"{API}/simple-reports/payments/summary", params={**FY, "checked": "rejected"}).json()
    ids = {p.get("id") or p.get("source_id") for p in j["sections"]["payments"]}
    assert REJ_PAY <= ids


def test_audit_book_bank_check_matches(owner):
    j = owner.get(f"{API}/audit-book", params=FY).json()
    assert j["bank_check"]["matches"] is True


def test_unchecked_payment_still_in_ledger_and_bank_book(owner):
    party = owner.get(f"{API}/payments/{PAY615}").json()["payment"]["party_id"]   # PAY00615 live again (its reverse was rejected)
    led = owner.get(f"{API}/ledgers/{party}", params={"to_date": "2027-03-31", "page_size": 2000}).json()["entries"]
    live = owner.get(f"{API}/payments", params={"party_id": party, "checked_status": "unchecked", "limit": 50}).json()["payments"]
    live_ids = {p["id"] for p in live if p.get("party_id") == party and not p.get("reversal_id") and p["amount"] > 0}
    assert live_ids, "no unchecked supplier payment to spot check"
    led_ids = {e.get("entity_id") for e in led}
    assert live_ids & led_ids and PAY615 in led_ids and REV616 not in led_ids
    bank = owner.get(f"{API}/reports/bank-book", params={**FY, "from_date": FY["date_from"], "to_date": FY["date_to"]}).json()
    bank_ids = {e.get("source_id") for e in bank["sections"]["entries"]}
    assert live_ids & bank_ids and not REJ_PAY & bank_ids and REV616 not in bank_ids


def test_reverse_refusals(owner):
    r = owner.post(f"{API}/payments/7c3c4520-583a-4016-98dc-56f0b11611b8/reverse", json={"reversal_date": "2026-12-05", "reason": "TEST must be refused"})
    assert r.status_code == 409 and r.json()["detail"].startswith("Reject hua payment pehle hi hisaab se bahar hai")
    r = owner.post(f"{API}/payments/{PAY615}/reverse", json={"reversal_date": "2026-12-05", "reason": "TEST must be refused"})
    assert r.status_code == 409 and r.json()["detail"].startswith("Is payment ka reverse Reject hua tha")
    p = owner.get(f"{API}/payments/{PAY615}").json()["payment"]
    assert not p.get("status") and not p.get("reversal_id")

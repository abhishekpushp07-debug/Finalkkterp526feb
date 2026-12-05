"""Iter 367: Checking golden rule, Phase 2, pocket 2.3 Payments.

A final Rejected payment stays in the payment list and on its own page, but counts in no ledger, book, register or total.
Owner rule (same as PC): a Rejected payment is never reversed (it is already out); a reversed payment is not Rejected
(its reverse already cancels it); a Rejected reverse never happened, so its payment is live again.
Fixtures (ST7301, kept), made final Rejected by tests/tools/rj_fixture.py: PAY00580 (supplier, bank), PAY00581 (Payment + TDS),
PAY00582 (Only TDS), PAY00585 (labour) and the reverse REV00616 of PAY00615.
Writes: only the Checking "open" of PAY00678 (its reject is refused)."""
import time
import uuid

import pytest
from fastapi import HTTPException

from auth_session_helper import BASE_URL, login_session
from payment_rejects import guard_check, guard_reverse
from rejected_rule import RULE_ON, counting, counting_for

API = f"{BASE_URL}/api"
REJECTED = {"7c3c4520-583a-4016-98dc-56f0b11611b8": "PAY00580/2026-27", "6fb21f44-5913-4944-8169-c626dd6a5c2e": "PAY00581/2026-27",
            "0082ed26-249c-4dab-8d24-4720c17ed22e": "PAY00585/2026-27", "7ef327cf-5e44-4f5d-a780-a8a245a68996": "PAY00582/2026-27"}
SUPPLIER, LABOUR = "e6611284-e674-40aa-89c8-553e2c0bc019", "7d93ce00-0b79-4262-8e2a-5b2c49c6075c"
PAY580, PAY585 = "7c3c4520-583a-4016-98dc-56f0b11611b8", "0082ed26-249c-4dab-8d24-4720c17ed22e"
REV616, PAY615 = "406a098f-f37d-477a-a7b7-a342f35eb835", "ebab603b-5883-4aad-a27c-9f5dc5950463"
PAY678 = "5b2dccbf-1fae-4903-9c2a-712eb2f5afc7"   # reversed by REV00681 (unchecked)
BOTH = {"from_date": "2026-04-01", "to_date": "2027-03-31", "date_from": "2026-04-01", "date_to": "2027-03-31"}


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def test_payments_switched_on():
    q = {"company_id": "c"}
    assert {"bills", "challans", "payments"} <= RULE_ON
    assert counting_for("payments", q) == counting(q)
    assert counting_for("labour_register", q) is q   # not switched on (labour deals are frozen)


def test_guards():
    with pytest.raises(HTTPException) as e:
        guard_check({"status": "reversed", "reversal_id": "r"}, "rejected")
    assert e.value.status_code == 409
    guard_check({"status": "reversed", "reversal_id": "r"}, "checked")
    guard_check({"checked_status": "unchecked"}, "rejected")
    for original, existing in (({"checked_status": "rejected"}, None), ({"checked_status": "checked"}, {"checked_status": "rejected"})):
        with pytest.raises(HTTPException) as e:
            guard_reverse(original, existing)
        assert e.value.status_code == 409
    guard_reverse({"checked_status": "flagged"}, None)   # 2nd Opinion still counts: it can be reversed


def test_rejected_payment_visible_in_list_and_page(owner):
    listed = owner.get(f"{API}/payments", params={"checked_status": "rejected", "limit": 200}).json()["payments"]
    assert set(REJECTED) <= {p["id"] for p in listed}
    for pid in REJECTED:
        r = owner.get(f"{API}/payments/{pid}")
        assert r.status_code == 200 and r.json()["payment"]["checked_status"] == "rejected"


@pytest.mark.parametrize("party,gone", [(SUPPLIER, {"7c3c4520-583a-4016-98dc-56f0b11611b8", "6fb21f44-5913-4944-8169-c626dd6a5c2e"}),
                                        (LABOUR, {PAY585})])
def test_rejected_payment_out_of_party_ledger(owner, party, gone):
    r = owner.get(f"{API}/ledgers/{party}", params={"to_date": "2027-03-31", "page_size": 2000})
    assert r.status_code == 200, r.text
    assert not gone & {e.get("entity_id") for e in r.json()["entries"]}


def test_rejected_payment_out_of_tds_register(owner):
    j = owner.get(f"{API}/reports/tds-register", params={"fy": "2026-27"}).json()
    assert not set(REJECTED) & {row.get("id") for row in j["from_payments"]}


def _bank_ids(owner):
    j = owner.get(f"{API}/reports/bank-book", params=BOTH).json()
    return {e.get("source_id") for e in j["sections"]["entries"]}


def test_rejected_payment_out_of_bank_book_and_rejected_reverse_brings_payment_back(owner):
    ids = _bank_ids(owner)
    assert not set(REJECTED) & ids and REV616 not in ids
    assert PAY615 in ids
    original = owner.get(f"{API}/payments/{PAY615}").json()["payment"]
    assert not original.get("status") and not original.get("reversal_id")
    assert owner.get(f"{API}/payments/{REV616}").json()["payment"]["checked_status"] == "rejected"


@pytest.mark.parametrize("pid,words", [(PAY580, "pehle hi hisaab se bahar"), (PAY615, "reverse Reject hua tha")])
def test_reverse_refused(owner, pid, words):
    r = owner.post(f"{API}/payments/{pid}/reverse", json={"reversal_date": "2026-12-05", "reason": "TEST iter367 must be refused"})
    assert r.status_code == 409 and words in r.json()["detail"]


def test_reversed_payment_cannot_be_rejected(owner):
    checker = login_session("ST7301", "9111107303")
    assert checker.post(f"{API}/checking/payments/{PAY678}/open", json={"page_session_id": str(uuid.uuid4())}).status_code == 200
    time.sleep(31)
    r = checker.post(f"{API}/checking/payments/{PAY678}/verify",
                     json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST iter367 must be refused"})
    assert r.status_code == 409 and "reverse ho chuka" in r.json()["detail"]
    assert owner.get(f"{API}/payments/{PAY678}").json()["payment"]["checked_status"] == "unchecked"


def test_rejected_payment_allocation_refused(owner):
    r = owner.put(f"{API}/supplier-settlements/payments/{PAY580}/allocations", json={"allocations": [], "reason": "TEST iter367 must be refused"})
    assert r.status_code == 409 and "Edit kariye" in r.json()["detail"]
    assert owner.get(f"{API}/payments/{PAY580}").json()["payment"]["checked_status"] == "rejected"

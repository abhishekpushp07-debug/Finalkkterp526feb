"""Iter 364: Checking golden rule, Phase 2, pocket 2.1 Bills. Read-only (no writes).

A final Rejected bill stays in the bill list and on its own page, but counts in no ledger or total.
Pending and 2nd Opinion bills still count. Payments are ledger payments and never follow a bill.
Fixtures (ST7301): four bills made final Rejected by tests/tools/rj_fixture.py (Step Checker, then Step Checker Two)."""
import pytest

from auth_session_helper import BASE_URL, login_session
from rejected_rule import COUNTS, counted, counting, counting_for, counts

API = f"{BASE_URL}/api"
REJECTED_BILLS = ["8ac6b25d-e941-4d82-9e16-fa8fac690f19", "44c04ddc-c30b-4b43-913c-1dff1cf86dbf",
                  "63baddb2-4db8-487a-b1d1-56b201099b95", "fe844379-8541-4810-9ace-2bed919002ae"]


# ── the rule itself (no data) ─────────────────────────────────────────────
def test_counting_keeps_the_query_and_its_own_nor():
    q = {"company_id": "c", "checked_status": "checked"}
    assert counting(q) == {**q, **COUNTS} and q == {"company_id": "c", "checked_status": "checked"}
    nor = {"company_id": "c", "$nor": [{"status": "cancelled"}]}
    assert counting(nor) == {"$and": [nor, COUNTS]}


def test_only_switched_on_modules_change():
    q = {"company_id": "c"}
    assert counting_for("bills", q) == counting(q)
    assert counting_for("not_switched_on", q) is q   # each pocket switches its own module on (rejected_rule.RULE_ON)


def test_pipeline_and_document_rule():
    assert counted([{"$group": {"_id": None}}])[0] == {"$match": COUNTS}
    assert not counts({"checked_status": "rejected"})
    for waiting in ("unchecked", "flagged", "checked", None):
        assert counts({"checked_status": waiting})


# ── real ST7301 data (read only) ──────────────────────────────────────────
@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def _ledger(owner, party_id):
    r = owner.get(f"{API}/ledgers/{party_id}", params={"page_size": 10000})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize("bill_id", REJECTED_BILLS)
def test_rejected_bill_is_visible_but_not_in_its_ledger(owner, bill_id):
    r = owner.get(f"{API}/bills/{bill_id}")
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    assert bill["checked_status"] == "rejected"
    listed = owner.get(f"{API}/bills", params={"checked_status": "rejected", "limit": 200}).json()["bills"]
    assert bill_id in {b["id"] for b in listed}
    rows = _ledger(owner, bill["party_id"])["entries"]
    assert bill_id not in {e.get("entity_id") for e in rows}


def test_waiting_and_second_opinion_bills_still_count(owner):
    """2nd Opinion fixture BILL00228/2026-27 became final Rejected on 2026-12-07: a 2nd Opinion bill is checked whenever ST7301 has one."""
    seen, there = set(), {"unchecked"}
    for state in ("unchecked", "flagged"):
        bills = owner.get(f"{API}/bills", params={"checked_status": state, "limit": 5}).json()["bills"]
        there |= {state} if bills else set()
        for bill in bills[:2]:
            rows = _ledger(owner, bill["party_id"])["entries"]
            assert bill["id"] in {e.get("entity_id") for e in rows}, (state, bill["bill_no"])
            seen.add(state)
    assert seen == there, (seen, there)


def test_payments_of_a_rejected_bill_party_still_count(owner):
    checked = 0
    for bill_id in REJECTED_BILLS:
        bill = owner.get(f"{API}/bills/{bill_id}").json()["bill"]
        paid = owner.get(f"{API}/payments", params={"party_id": bill["party_id"], "page_size": 2000}).json()["payments"]
        payments = [p for p in paid if p.get("party_id") == bill["party_id"]
                    and p.get("status") != "cancelled" and p.get("checked_status") != "rejected"]
        rows = {e.get("entity_id") for e in _ledger(owner, bill["party_id"])["entries"] if e.get("entity_type") == "payment"}
        for p in payments:
            assert p["id"] in rows, p.get("payment_no")
            checked += 1
    assert checked, "no payment found beside a rejected bill"

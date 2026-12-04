"""Iter 366: Checking golden rule, Phase 2, pocket 2.2 Challans. Read-only (no writes).

A final Rejected challan stays in the challan list and on its own page, but counts in no total, register or
"Make the bill" step, and it cannot be billed until it is corrected (Edit -> Checking -> passed).
A challan whose only bill is Rejected waits for that bill's correction, not for a new bill.
Fixtures (ST7301, kept): CH00024 (approved, GST) and CH00019 made final Rejected by tests/tools/rj_fixture.py,
the five TEST Rs 1 challans of tests/test_second_opinion_iter363.py, BILL00009 (Rejected bill of challan CH00017)."""
import pytest

from auth_session_helper import BASE_URL, login_session
from rejected_rule import RULE_ON, counting, counting_for

API = f"{BASE_URL}/api"
CH24, CH19 = "745f4de1-b5df-4668-be92-9738ff7d2c4e", "c1bc0f40-2067-43bd-ac93-2dce0cafdfb4"
REJECTED_BILL_CHALLAN = "CH00017/2026-27"


def test_challans_switched_on():
    q = {"company_id": "c"}
    assert "challans" in RULE_ON and counting_for("challans", q) == counting(q)
    assert counting_for("not_switched_on", q) is q


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def _report(owner, path, **params):
    r = owner.get(f"{API}/reports/operations/{path}", params={"period": "all", **params})
    assert r.status_code == 200, r.text
    return r.json()["sections"]


@pytest.mark.parametrize("challan_id", [CH24, CH19])
def test_rejected_challan_visible_in_list_and_page(owner, challan_id):
    r = owner.get(f"{API}/challans/{challan_id}")
    assert r.status_code == 200, r.text
    assert r.json()["challan"]["checked_status"] == "rejected"
    listed = owner.get(f"{API}/challans", params={"checked_status": "rejected", "limit": 200}).json()["challans"]
    assert challan_id in {c["id"] for c in listed}


def test_rejected_challan_cannot_be_billed(owner):
    r = owner.post(f"{API}/challans/{CH24}/convert-to-bill", json={"bill_date": "2026-12-04"})   # refused before any write
    assert r.status_code == 409 and "Rejected challan" in r.text, r.text
    for challan_id in (CH24, CH19):
        party = owner.get(f"{API}/challans/{challan_id}").json()["challan"]["party_id"]
        r = owner.get(f"{API}/bills/invoice-group/open-challans", params={"party_id": party})
        assert r.status_code == 200, r.text
        assert challan_id not in {c["id"] for c in r.json()["challans"]}


def test_register_leaves_rejected_out_unless_asked(owner):
    rows = _report(owner, "challan-register")["challans"]
    assert not {CH24, CH19} & {c["source_id"] for c in rows}
    assert all(c["checked_status"] != "rejected" for c in rows)


def test_approval_workflow_corrects_not_bills(owner):
    waiting = _report(owner, "approval-workflow")["waiting"]
    billing = {w["source_id"] for w in waiting if w["stage"] == "billing"}
    correction = {w["source_id"] for w in waiting if w["stage"] == "correction"}
    assert not {CH24, CH19} & billing
    assert {CH24, CH19} <= correction
    assert not any(w["stage"] == "billing" and REJECTED_BILL_CHALLAN in w["ref"] for w in waiting)

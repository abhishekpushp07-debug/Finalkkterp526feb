"""Iter 363: Checking golden rule, Phase 1 (2nd Opinion). Writes only in ST7301 (write-test company).

Each run the S1 Site Supervisor makes two TEST challans of Rs 1 (S1 Cement). Step Checker gives the first look,
Step1 Owner the 2nd Opinion: one challan ends Checked, the other ends final Rejected (kept on purpose, Phase 1 changes no money)."""
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

import second_opinion
from auth_session_helper import BASE_URL, login_session

TAG = f"so{int(time.time()) % 100000}"
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
SITE, PARTY, ITEM = "4784f552-7518-428b-9b16-f7ef423f3cf7", "101cb9b7-5fcb-400c-b10c-8235692b0de5", "7d4d4673-4456-48fe-b346-6f8f71e133a4"
CHECK = f"{BASE_URL}/api/checking"


# ── the rule itself (no data) ─────────────────────────────────────────────
A, B = {"id": "a", "name": "A"}, {"id": "b", "name": "B"}


def test_first_reject_goes_to_second_opinion():
    fields, outcome = second_opinion.decide({"checked_status": "unchecked"}, "rejected", A, "galat rakam", "t")
    assert outcome == "flagged" and fields["flag_kind"] == "reject" and fields["flagged_by"] == "a" and fields["flag_reason"] == "galat rakam"
    assert "checked_by" not in fields


def test_flag_goes_to_second_opinion_and_pass_is_direct():
    assert second_opinion.decide({}, "flagged", A, "dekho", "t")[1] == "flagged"
    assert second_opinion.decide({"checked_status": "unchecked"}, "checked", A, None, "t") == (
        {"checked_status": "checked", "checked_by": "a", "checked_at": "t", "checker_comment": None}, "checked")


def test_second_opinion_rules():
    waiting = {"checked_status": "flagged", "flagged_by": "a"}
    for wanted in ("checked", "rejected"):
        with pytest.raises(HTTPException) as e:
            second_opinion.decide(waiting, wanted, A, "x", "t")
        assert e.value.status_code == 403
    with pytest.raises(HTTPException) as e:
        second_opinion.decide(waiting, "flagged", B, "x", "t")
    assert e.value.status_code == 409
    assert second_opinion.decide(waiting, "rejected", B, "x", "t")[1] == "rejected"
    assert second_opinion.decide(waiting, "checked", B, None, "t")[1] == "checked"


def test_final_rejected_never_passes_as_it_is():
    for wanted in ("checked", "rejected", "flagged"):
        with pytest.raises(HTTPException) as e:
            second_opinion.decide({"checked_status": "rejected"}, wanted, B, "x", "t")
        assert e.value.status_code == 409


def test_two_checkers_at_once_only_one_wins():
    assert second_opinion.unchanged({}) == {"checked_status": {"$in": ["unchecked", None, ""]}}
    assert second_opinion.unchanged({"checked_status": "flagged"}) == {"checked_status": "flagged"}



# ── the journey through the public URL ────────────────────────────────────
@pytest.fixture(scope="module")
def w():
    people = {"sup": login_session("ST7301", "9111107302"), "checker": login_session("ST7301", "9111107303"), "owner": login_session("ST7301", "9111107301")}
    made = []
    for n in (1, 2):
        body = {"challan_date": TODAY, "site_id": SITE, "party_id": PARTY, "company_challan_no": f"TEST {TAG}-{n}", "remarks": f"TEST second opinion {TAG}",
                "line_items": [{"item_id": ITEM, "item_name": "S1 Cement 53 230741", "unit": "bag230741", "quantity": 1, "rate": 1, "amount": 1}],
                "total_amount": 1, "grand_total": 1}
        r = people["sup"].post(f"{BASE_URL}/api/challans", json=body)
        assert r.status_code == 200, r.text
        made.append((r.json().get("challan") or r.json())["id"])
    return {**people, "made": made}


def look(s, entry_id, status, comment=None, wait=True):
    p = f"{CHECK}/challans/{entry_id}"
    if wait:
        o = s.post(f"{p}/open", json={"page_session_id": f"t363-{TAG}-{status}"})
        assert o.status_code == 200, o.text
        time.sleep(o.json()["remaining_seconds"] + 1)
    return s.post(f"{p}/verify", json={"checked_status": status, "checkbox_confirmed": True, "comment": comment})


def row(s, entry_id):
    rows = s.get(f"{CHECK}/pending", params={"module": "challans", "light": "true"}).json()["entries"]
    return next((e for e in rows if e["id"] == entry_id), None)


def test_reject_needs_two_people_then_approve(w):
    eid = w["made"][0]
    first = look(w["checker"], eid, "rejected", "TEST galat rakam")
    assert first.status_code == 200, first.text
    assert first.json()["checked_status"] == "flagged" and "2nd Opinion" in first.json()["message"]
    waiting = row(w["owner"], eid)
    assert waiting and waiting["checked_status"] == "flagged" and waiting["flag_kind"] == "reject"
    assert waiting["flagged_by_name"] == "Step Checker" and waiting["flag_reason"] == "TEST galat rakam"
    own = look(w["checker"], eid, "checked", wait=False)
    assert own.status_code == 403 and own.json()["detail"] == second_opinion.FIRST_IS_YOURS
    again = w["checker"].post(f"{CHECK}/challans/{eid}/verify", json={"checked_status": "flagged", "comment": "x"})
    assert again.status_code in (403, 409)
    flow = w["owner"].get(f"{BASE_URL}/api/reports/operations/approval-workflow").json()["sections"]["waiting"]
    mine = [r for r in flow if r.get("check_id") == eid]
    assert mine and mine[0]["stage"] == "senior review" and mine[0]["check_first_mine"] is False
    ok = look(w["owner"], eid, "checked")
    assert ok.status_code == 200 and ok.json()["checked_status"] == "checked", ok.text
    assert row(w["owner"], eid) is None


def test_second_reject_is_final_and_cannot_pass(w):
    eid = w["made"][1]
    assert look(w["checker"], eid, "flagged", "TEST dekh lo", wait=False).json()["checked_status"] == "flagged"
    final = look(w["owner"], eid, "rejected", "TEST sahi nahi")
    assert final.status_code == 200 and final.json()["checked_status"] == "rejected", final.text
    late = look(w["checker"], eid, "checked")
    assert late.status_code == 409 and late.json()["detail"] == second_opinion.DONE_REJECTED
    flow = w["owner"].get(f"{BASE_URL}/api/reports/operations/approval-workflow").json()["sections"]["waiting"]
    assert any(r.get("source_id") == eid and r["stage"] == "correction" for r in flow)

"""Owner plan 13 (Approve From Report): Approval Workflow rows waiting for the checker carry the entry to open in the
Checking window; the same server rules (30 seconds, maker never checks) apply. In-process, preview company WA2606 (fictional).
Checks the waiting govt receipt TEST277 made by the owner through the UI (the journey ends checked by the checker)."""
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER, CHECKER = "WA2606", "9111102606", "9111102607"
from approval_reports import CHECKABLE  # noqa: E402
import checking_types  # noqa: E402


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def w(loop):
    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        out = {"cid": cid}
        for name, phone in (("owner", OWNER), ("checker", CHECKER)):
            u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
            out[name] = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
        return out
    data = loop.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["call"] = lambda who, method, path, **kw: loop.run_until_complete(client.request(method, "/api" + path, headers=data[who], **kw))
    yield data
    loop.run_until_complete(client.aclose())


def waiting(w):
    r = w["call"]("owner", "GET", "/reports/operations/approval-workflow")
    assert r.status_code == 200, r.text[:300]
    return r.json()["sections"]["waiting"]


def test_rows_carry_the_entry_to_check(w):
    rows = waiting(w)
    marked = [r for r in rows if r.get("check_module")]
    assert marked, "no checkable row in WA2606"
    allowed = CHECKABLE | set(checking_types.TYPES)
    assert all(r["check_module"] in allowed and r["check_id"] and r["check_label"] and r["stage"] in ("checking", "senior review") for r in marked)
    # Phase 2.8: wallet category kharch (no party) is on the Checking screen; a party wallet spend is checked as its Payment, so no button
    listed = {e["id"] for e in w["call"]("checker", "GET", "/checking/pending", params={"module": "roznamcha_expenses"}).json()["entries"]}
    assert {r["check_id"] for r in rows if r.get("check_module") == "roznamcha_expenses"} <= listed
    assert not any(r.get("check_module") for r in rows if r["stage"] not in ("checking", "senior review"))


def test_check_from_report_follows_the_checking_rules(w):
    receipt = next((r for r in waiting(w) if r.get("check_module") == "govt_receipts" and r["stage"] == "checking"), None)
    if not receipt:
        pytest.skip("no govt receipt waiting for the checker")
    path = f"/checking/govt_receipts/{receipt['check_id']}"
    assert w["call"]("owner", "POST", f"{path}/open", json={"page_session_id": "t277-owner"}).status_code in (200, 403)
    owner_pass = w["call"]("owner", "POST", f"{path}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert owner_pass.status_code in (403, 429), owner_pass.text   # the maker never checks his own entry
    opened = w["call"]("checker", "POST", f"{path}/open", json={"page_session_id": "t277-checker"})
    assert opened.status_code == 200, opened.text
    early = w["call"]("checker", "POST", f"{path}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert early.status_code == 429, early.text                     # 30-second rule, counted by the server
    time.sleep(max(0, opened.json().get("remaining_seconds", 30)) + 1)
    ok = w["call"]("checker", "POST", f"{path}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert ok.status_code == 200, ok.text
    assert not any(r.get("check_id") == receipt["check_id"] for r in waiting(w))   # the row leaves the report


def test_reject_needs_a_reason_and_the_clock_is_per_person(w):
    rows = [r for r in waiting(w) if r.get("check_module") in ("bills", "payments", "challans") and r["stage"] == "checking"]
    if not rows:
        pytest.skip("nothing waiting")
    path = f"/checking/{rows[0]['check_module']}/{rows[0]['check_id']}"
    bare = w["call"]("checker", "POST", f"{path}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True})
    assert bare.status_code == 400 and "reason" in bare.json()["detail"], bare.text
    flag = w["call"]("checker", "POST", f"{path}/verify", json={"checked_status": "flagged", "comment": "  "})
    assert flag.status_code == 400, flag.text
    assert w["call"]("owner", "POST", f"{path}/open", json={"page_session_id": "t277-owner-2"}).status_code == 200
    borrowed = w["call"]("checker", "POST", f"{path}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert borrowed.status_code == 429, borrowed.text               # the owner's open never counts for the checker
    mine = w["call"]("checker", "POST", f"{path}/open", json={"page_session_id": "t277-checker-2"})
    assert mine.status_code == 200 and mine.json()["remaining_seconds"] >= 28   # his own clock starts now


def test_own_rows_are_marked(w):
    marked = [r for r in waiting(w) if r.get("check_module")]
    assert all(isinstance(r.get("check_mine"), bool) for r in marked)
    assert any(r["check_mine"] for r in marked)                       # WK Owner made most of WA2606's entries



def test_checking_pending_reports_cap(w, monkeypatch):
    """Past the per-type cap the page gets the real total and a capped note."""
    import routers.transactions as tx
    monkeypatch.setattr(tx, "PENDING_CAP", 2)
    body = w["call"]("checker", "GET", "/checking/pending").json()
    q = {"company_id": w["cid"], "checked_status": {"$in": ["unchecked", "flagged"]}}
    from tests.inprocess_loop import LOOP
    n = LOOP.run_until_complete(raw_db.bills.count_documents(q))
    assert n > 2, "WA2606 needs more than 2 bills waiting"
    assert body["capped"]["bills"] == n and body["cap"] == 2
    assert len([e for e in body["entries"] if e["_module"] == "bills"]) == 2
    assert next(t for t in body["types"] if t["key"] == "bills")["count"] == n
    assert body["total"] >= n

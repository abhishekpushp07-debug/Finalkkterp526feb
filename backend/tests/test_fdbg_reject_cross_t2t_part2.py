"""T2T part 2 (runs after test_fdbg_reject_cross_t2t.py, reads /app/test_reports/fdbg_t2t_ids.json): more faces of the FD / BG Rejected rule.
- BG charge Rejected is out of site cost (other-expenses summary == DB sum of non-rejected bg_expenses).
- New release on FD K after its closure was Rejected: K2 not counted, K3 is a plain release (not closure); K1 now earlier -> its final Reject waits.
- Opening-balance FD: final Reject refused (409). Edit of the Rejected BG N1 brings it back (lien taken, exposure counted again)."""
import json
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db
from test_fdbg_reject_cross_t2t import call, ok, one, verify

API = f"{BASE_URL}/api"
LATER = (date.fromisoformat(TODAY) + timedelta(days=365)).isoformat()
IDS = {}   # filled in the fixture (part 1 writes the file when it runs first in the same session)


@pytest.fixture(scope="module")
def env():
    IDS.update(json.load(open("/app/test_reports/fdbg_t2t_ids.json")))
    TAG = IDS["TAG"]
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    k = one("fd_master", IDS["K"])
    fx = {"owner": owner, "second": second, "site": k["site_id"], "bank": k["bank_account_id"]}
    fx["K3"] = ok(call(owner.post, f"{API}/source-actions/fd_master/{IDS['K']}",
                       json={"action": "release", "date": TODAY, "reason": f"TEST {TAG} K3", "amount": 100, "interest": 2}))["result"]["cash_movement"]
    r = call(owner.post, f"{API}/fd-bg/fd", json={"site_id": fx["site"], "bank_account_id": fx["bank"], "fd_number": f"{TAG}O", "principal_amount": 100,
                                                  "start_date": TODAY, "maturity_date": LATER, "funding_basis": "opening_balance"})
    fx["O_create"] = r
    fx["O"] = r.json().get("fd") if r.status_code == 200 else None
    picks = [("fd_cash_movements", IDS["K1"])] + ([("fd_master", fx["O"]["id"])] if fx["O"] else [])
    fx["answers"] = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        for module, eid in picks:
            ok(call(person.post, f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}))
        time.sleep(31)
        for module, eid in picks:
            fx["answers"][(round_, eid)] = verify(person, module, eid)
    return fx


def test_new_release_after_rejected_closure(env):
    assert env["K3"]["movement_type"] == "release"
    fd = one("fd_master", IDS["K"])
    assert fd["principal_remaining"] == 400 and fd["status"] == "ACTIVE" and fd["interest_earned"] == 8, fd


def test_earlier_release_waits_behind_new_one(env):
    r = env["answers"][(2, IDS["K1"])]
    assert r.status_code == 409 and "rukta" in r.text, r.text[:300]
    assert one("fd_cash_movements", IDS["K1"])["checked_status"] == "flagged"


def test_opening_balance_fd_reject_refused(env):
    if not env["O"]:
        pytest.skip(f"opening_balance FD create refused: {env['O_create'].status_code} {env['O_create'].text[:200]}")
    assert env["answers"][(1, env["O"]["id"])].status_code == 200
    r = env["answers"][(2, env["O"]["id"])]
    assert r.status_code == 409 and "Opening" in r.text, r.text[:300]
    assert one("fd_master", env["O"]["id"])["checked_status"] == "flagged"


def test_rejected_bg_charge_out_of_site_cost(env):
    data = ok(call(env["owner"].get, f"{API}/other-expenses/summary", params={"site_id": env["site"], "date_from": TODAY, "date_to": TODAY}))
    total = next(t["total"] for t in data["by_type"] if t["type"] == "bg_charges")

    async def sums(db):
        rows = await db.bg_expenses.find({"site_id": env["site"], "expense_date": TODAY}, {"_id": 0, "amount": 1, "checked_status": 1}).to_list(None)
        return round(sum(r["amount"] for r in rows if r.get("checked_status") != "rejected"), 2), round(sum(r["amount"] for r in rows), 2)
    standing, everything = _db(sums)
    assert total == standing and everything - standing >= 20, (total, standing, everything)


def test_edit_brings_rejected_bg_back(env):
    owner = env["owner"]
    before = ok(owner.get(f"{API}/fd-bg/intent-summary"))["running_bg"]["amount"]
    n1 = one("bg_master", IDS["N1"])
    ok(call(owner.put, f"{API}/fd-bg/bg/{IDS['N1']}", json={"site_id": env["site"], "bg_number": n1["bg_number"], "bank_account_id": env["bank"], "bg_amount": 410,
                                                            "issue_date": TODAY, "expiry_date": LATER, "linked_fd_id": IDS["N"], "purpose_id": n1["purpose_id"]}))
    n1 = one("bg_master", IDS["N1"])
    assert n1["checked_status"] == "unchecked" and n1["total_charges"] == 35.4
    assert round(ok(owner.get(f"{API}/fd-bg/intent-summary"))["running_bg"]["amount"] - before, 2) == 410
    free = {f["id"] for f in ok(owner.get(f"{API}/fd-bg/free-fds", params={"site_id": env["site"]}))["fds"]}
    assert IDS["N"] not in free
    # the Rejected charge stays out after the BG comes back
    assert one("bg_charges", IDS["N1c2"])["checked_status"] == "rejected"

"""Iter 397: Phase 3 Salary TDS deposit Rejected rule (ST7301, new TEST staff, P2 precedent).
A final Rejected deposit counts nowhere (register, bank book) and lets go of its slip line; it is never cancelled, Edit holds the line again.
A cancelled deposit is not Rejected. A Rejected cancel never happened: the deposit is live again; the cancel entry is Edited and sent again.
Kept as fixtures: D2 Rejected (its line re-deposited by D4), staff made inactive."""
import datetime
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
MONTH = "2026-11"
MADE, S = [], {}


def api(session, method, path, **kw):
    for _ in range(6):
        r = session.request(method, f"{BASE_URL}/api{path}", timeout=180, **kw)
        if r.status_code != 423:
            return r
        time.sleep(3)
    return r


def ok(r):
    assert r.status_code == 200, (r.status_code, r.text[:400])
    return r.json()


def register(owner):
    return ok(api(owner, "GET", "/reports/tds-register", params={"fy": "2026-27", "quarter": "Q3"}))


def line(data, slip_id):
    return next(r for r in data["from_salary"] if r["id"] == slip_id)


def book_rows(owner, ref):
    book = ok(api(owner, "GET", "/reports/bank-book", params={"from_date": "2026-04-01", "to_date": TODAY}))["sections"]
    return sorted((e["source"], e["debit"], e["credit"]) for e in book["entries"] if e["reference"] == ref)


def slip(owner, name, tds):
    body = {"name": f"TEST STR {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": 20000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}],
            "salary_tds_enabled": True, "salary_tds_type": "fixed", "salary_tds_value": tds}
    staff = ok(api(owner, "POST", "/salary-v2/staff", json=body))["staff"]
    MADE.append(staff["id"])
    return ok(api(owner, "POST", "/salary-v2/payroll/run", json={"month": MONTH, "staff_ids": [staff["id"]]}))["slips"][0]["id"]


def review(person, module, ids, status, sid):
    for i in ids:
        ok(api(person, "POST", f"/checking/{module}/{i}/open", json={"page_session_id": sid}))
    time.sleep(31)
    return {i: api(person, "POST", f"/checking/{module}/{i}/verify", json={"checked_status": status, "checkbox_confirmed": True,
                                                                           "comment": f"TEST {TAG} {status}"}) for i in ids}


def deposit(owner, slip_id, ref):
    return ok(api(owner, "POST", "/salary-tds/deposits", json={"slip_ids": [slip_id], "deposit_date": TODAY, "bank_account_id": S["bank"],
                                                               "reference": ref, "remarks": f"TEST {TAG}"}))["deposit"]


def cancel(owner, deposit_id):
    return api(owner, "POST", f"/salary-tds/deposits/{deposit_id}/cancel", json={"cancel_date": TODAY, "reason": f"TEST {TAG} wrong challan"})


def doc(deposit_id):
    from test_rejected_stock_iter370 import _db

    async def go(db):
        return await db.salary_tds_deposits.find_one({"id": deposit_id}, {"_id": 0})
    return _db(go)


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    S["bank"] = ok(api(owner, "GET", "/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    slips = {k: slip(owner, k, tds) for k, tds in (("A", 1000), ("B", 600), ("C", 400), ("E", 300))}
    rs = review(first, "salary_slips", list(slips.values()), "checked", f"t397 slips {TAG}")
    assert all(r.status_code == 200 for r in rs.values()), {k: r.text[:200] for k, r in rs.items()}
    refs = {k: f"TEST-STR-{k}-{TAG}" for k in ("D1", "D2", "D3", "D5")}
    d = {"D1": deposit(owner, slips["A"], refs["D1"]), "D2": deposit(owner, slips["B"], refs["D2"]),
         "D3": deposit(owner, slips["C"], refs["D3"]), "D5": deposit(owner, slips["E"], refs["D5"])}
    d["X3"], d["X5"] = ok(cancel(owner, d["D3"]["id"]))["cancel"], ok(cancel(owner, d["D5"]["id"]))["cancel"]
    d["D6"] = deposit(owner, slips["E"], f"TEST-STR-D6-{TAG}")       # E's line, freed by the cancel X5, is deposited again
    # first Reject -> 2nd Opinion for everything the test rejects
    sid = f"t397 {TAG} {uuid.uuid4()}"
    flagged = review(first, "salary_tds_deposits", [d[k]["id"] for k in ("D1", "D2", "D3", "X3", "X5")], "rejected", sid)
    assert all(r.status_code == 200 and r.json()["checked_status"] == "flagged" for r in flagged.values()), {k: r.text[:200] for k, r in flagged.items()}
    yield {"owner": owner, "first": first, "second": second, "slips": slips, "d": d, "refs": refs}
    for staff_id in MADE:
        api(owner, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def final(env, keys):
    return review(env["second"], "salary_tds_deposits", [env["d"][k]["id"] for k in keys], "rejected", f"t397 final {TAG} {uuid.uuid4()}")


def test_final_rejects(env):
    """One review round: D1 / D2 / X3 go; a cancelled deposit (D3) and a cancel whose line is in another live deposit (X5) wait."""
    out = final(env, ["D1", "D2", "D3", "X3", "X5"])
    d = env["d"]
    for k in ("D1", "D2", "X3"):
        assert out[d[k]["id"]].status_code == 200 and out[d[k]["id"]].json()["checked_status"] == "rejected", (k, out[d[k]["id"]].text[:300])
    assert out[d["D3"]["id"]].status_code == 409 and "cancel ho chuka" in out[d["D3"]["id"]].text
    assert out[d["X5"]["id"]].status_code == 409 and d["D6"]["deposit_no"] in out[d["X5"]["id"]].text
    assert doc(d["D3"]["id"])["checked_status"] == "unchecked" and doc(d["X5"]["id"])["checked_status"] == "flagged"


def test_rejected_deposit_counts_nowhere_and_lets_go_of_the_line(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    d1 = doc(d["D1"]["id"])
    assert (d1["checked_status"], d1["active"], d1.get("reject_withdrawn")) == ("rejected", False, True)
    data = register(owner)
    a = line(data, slips["A"])
    assert (a["status"], a["deposited"], a["due"], a["challans"]) == ("To deposit", 0, 1000, [])
    assert d["D1"]["id"] not in {x["id"] for x in data["salary_deposits"]}
    assert book_rows(owner, env["refs"]["D1"]) == []
    pending = {x["slip_id"]: x for x in ok(api(owner, "GET", "/salary-tds/pending"))["lines"]}
    assert pending[slips["A"]]["amount"] == 1000 and pending[slips["A"]]["blocked"] == ""
    rejected = {x["id"]: x for x in ok(api(owner, "GET", "/salary-tds/rejected"))["rows"]}
    assert rejected[d["D1"]["id"]]["kind"] == "Deposit" and rejected[d["X3"]["id"]]["kind"] == "Cancel"
    r = cancel(owner, d["D1"]["id"])
    assert r.status_code == 409 and "Edit" in r.text


def test_rejected_cancel_makes_the_deposit_live_again(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    d3 = doc(d["D3"]["id"])
    assert (d3["active"], d3.get("cancelled_by_id"), d3["checked_status"], len(d3["rejected_cancels"])) == (True, None, "unchecked", 1)
    data = register(owner)
    c = line(data, slips["C"])
    assert (c["deposited"], c["due"]) == (400, 0)
    assert d["X3"]["id"] not in {x["id"] for x in data["salary_deposits"]}
    assert book_rows(owner, env["refs"]["D3"]) == [("Salary TDS deposited", 400, 0)]
    r = cancel(owner, d["D3"]["id"])
    assert r.status_code == 409 and "Edit" in r.text


def edit(owner, deposit_id, ref, **over):
    body = {"deposit_date": TODAY, "bank_account_id": S["bank"], "reference": ref, "remarks": f"TEST {TAG} edited", "correction_reason": "", **over}
    return api(owner, "PUT", f"/salary-tds/deposits/{deposit_id}", json=body)


def test_edit_resends_the_rejected_cancel(env):
    owner, first, d, slips = env["owner"], env["first"], env["d"], env["slips"]
    assert edit(first, d["X3"]["id"], env["refs"]["D3"], remarks=f"TEST {TAG} resend").status_code == 403
    assert edit(owner, d["X3"]["id"], env["refs"]["D3"], remarks="x").status_code == 400
    ok(edit(owner, d["X3"]["id"], env["refs"]["D3"], remarks=f"TEST {TAG} cancel was right"))
    x3, d3 = doc(d["X3"]["id"]), doc(d["D3"]["id"])
    assert (x3["checked_status"], x3["reason"], x3["revision"]) == ("unchecked", f"TEST {TAG} cancel was right", 2)
    assert (d3["active"], d3["cancelled_by_id"]) == (False, d["X3"]["id"])
    c = line(register(owner), slips["C"])
    assert (c["deposited"], c["due"]) == (0, 400)


def test_edit_holds_the_rejected_deposit_again(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    ok(edit(owner, d["D1"]["id"], env["refs"]["D1"]))
    d1 = doc(d["D1"]["id"])
    assert (d1["checked_status"], d1["active"], d1.get("reject_withdrawn")) == ("unchecked", True, None)
    a = line(register(owner), slips["A"])
    assert (a["deposited"], a["due"]) == (1000, 0)
    assert book_rows(owner, env["refs"]["D1"]) == [("Salary TDS deposited", 1000, 0)]
    assert d["D1"]["id"] not in {x["id"] for x in ok(api(owner, "GET", "/salary-tds/rejected"))["rows"]}


def test_edit_refused_when_the_line_is_deposited_elsewhere(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    d4 = deposit(owner, slips["B"], f"TEST-STR-D4-{TAG}")
    r = edit(owner, d["D2"]["id"], env["refs"]["D2"])
    assert r.status_code == 409 and d4["deposit_no"] in r.text
    assert doc(d["D2"]["id"])["checked_status"] == "rejected"


def test_wait_cleared_then_checked(env):
    """X5 waits while D6 holds E's line; after D6 is cancelled the final Reject goes and D5 is live again."""
    owner, d, slips = env["owner"], env["d"], env["slips"]
    x6 = ok(cancel(owner, d["D6"]["id"]))["cancel"]
    out = final(env, ["X5"])[d["X5"]["id"]]
    assert out.status_code == 200 and out.json()["checked_status"] == "rejected", out.text[:300]
    d5 = doc(d["D5"]["id"])
    assert (d5["active"], d5.get("cancelled_by_id")) == (True, None)
    e = line(register(owner), slips["E"])
    assert (e["deposited"], e["due"]) == (300, 0)
    assert x6["amount"] == -300

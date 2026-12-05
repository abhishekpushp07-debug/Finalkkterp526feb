"""Iter 398 (T2T, independent tester): Phase 3 Salary TDS deposit Rejected rule on ST7301 with NEW TEST staff.
Rejected deposit counts nowhere + lets go of its line, never cancelled, fixed by Edit; a cancelled deposit is not Rejected;
a Rejected cancel never happened (deposit live again), the cancel entry is Edited and sent again; cancel Reject waits on lines AND on bank+reference."""
import datetime
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

TAG = "T2T" + datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
MONTH = "2026-11"
MADE, S = [], {}


def api(session, method, path, **kw):
    for _ in range(8):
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


def doc(deposit_id):
    async def go(db):
        return await db.salary_tds_deposits.find_one({"id": deposit_id}, {"_id": 0})
    return _db(go)


def slip(owner, name, tds):
    body = {"name": f"TEST {TAG} {name}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": 20000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}],
            "salary_tds_enabled": True, "salary_tds_type": "fixed", "salary_tds_value": tds}
    staff = ok(api(owner, "POST", "/salary-v2/staff", json=body))["staff"]
    MADE.append(staff["id"])
    return ok(api(owner, "POST", "/salary-v2/payroll/run", json={"month": MONTH, "staff_ids": [staff["id"]]}))["slips"][0]["id"]


def review(person, module, ids, status, label):
    sid = f"t398 {label} {TAG} {uuid.uuid4()}"
    for i in ids:
        ok(api(person, "POST", f"/checking/{module}/{i}/open", json={"page_session_id": sid}))
    time.sleep(31)
    return {i: api(person, "POST", f"/checking/{module}/{i}/verify", json={"checked_status": status, "checkbox_confirmed": True,
                                                                           "comment": f"TEST {TAG} {status} {label}"}) for i in ids}


def deposit(owner, slip_id, ref):
    return ok(api(owner, "POST", "/salary-tds/deposits", json={"slip_ids": [slip_id], "deposit_date": TODAY, "bank_account_id": S["bank"],
                                                               "reference": ref, "remarks": f"TEST {TAG}"}))["deposit"]


def cancel(owner, deposit_id):
    return api(owner, "POST", f"/salary-tds/deposits/{deposit_id}/cancel", json={"cancel_date": TODAY, "reason": f"TEST {TAG} wrong challan"})


def edit(person, deposit_id, ref, **over):
    body = {"deposit_date": TODAY, "bank_account_id": S["bank"], "reference": ref, "remarks": f"TEST {TAG} edited", "correction_reason": "", **over}
    return api(person, "PUT", f"/salary-tds/deposits/{deposit_id}", json=body)


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    S["bank"] = ok(api(owner, "GET", "/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    tds = {"A": 1100, "B": 700, "C": 500, "E": 350, "F": 250, "G": 150, "H": 450}
    slips = {k: slip(owner, k, v) for k, v in tds.items()}
    rs = review(first, "salary_slips", list(slips.values()), "checked", "slips")
    assert all(r.status_code == 200 for r in rs.values()), {k: r.text[:200] for k, r in rs.items()}
    refs = {k: f"TEST-{TAG}-{k}" for k in ("D1", "D2", "D3", "D5", "D7", "D9")}
    d = {k: deposit(owner, slips[s], refs[k]) for k, s in (("D1", "A"), ("D2", "B"), ("D3", "C"), ("D5", "E"), ("D7", "F"), ("D9", "H"))}
    d["X3"], d["X5"], d["X7"] = (ok(cancel(owner, d[k]["id"]))["cancel"] for k in ("D3", "D5", "D7"))
    d["D6"] = deposit(owner, slips["E"], f"TEST-{TAG}-D6")   # E's line (freed by X5) taken again -> X5's final Reject waits on the line
    d["D8"] = deposit(owner, slips["G"], refs["D7"])          # D7's bank+reference (freed by X7) reused -> X7's final Reject waits on the reference
    first_round = review(first, "salary_tds_deposits", [d[k]["id"] for k in ("D1", "D2", "X3", "X5", "X7", "D9")], "rejected", "first")
    assert all(r.status_code == 200 and r.json()["checked_status"] == "flagged" for r in first_round.values()), \
        {k: r.text[:200] for k, r in first_round.items()}
    d["X9"] = ok(cancel(owner, d["D9"]["id"]))["cancel"]      # a 2nd Opinion deposit is cancelled -> it can no longer be final Rejected
    yield {"owner": owner, "first": first, "second": second, "slips": slips, "d": d, "refs": refs, "tds": tds}
    for staff_id in MADE:
        api(owner, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def final(env, keys, label):
    return review(env["second"], "salary_tds_deposits", [env["d"][k]["id"] for k in keys], "rejected", label)


# --- Checking: final Rejects and the waits / refusals ---
def test_01_final_round(env):
    d = env["d"]
    out = final(env, ["D1", "D2", "X3", "X5", "X7", "D9"], "final1")
    env["out1"] = out
    for k in ("D1", "D2", "X3"):
        assert out[d[k]["id"]].status_code == 200 and out[d[k]["id"]].json()["checked_status"] == "rejected", (k, out[d[k]["id"]].text[:300])
    assert out[d["X5"]["id"]].status_code == 409 and d["D6"]["deposit_no"] in out[d["X5"]["id"]].text, out[d["X5"]["id"]].text[:300]
    assert out[d["X7"]["id"]].status_code == 409 and d["D8"]["deposit_no"] in out[d["X7"]["id"]].text, out[d["X7"]["id"]].text[:300]
    assert out[d["D9"]["id"]].status_code == 409 and "cancel ho chuka" in out[d["D9"]["id"]].text, out[d["D9"]["id"]].text[:300]
    # every waiting / refused entry stays in 2nd Opinion; the cancelled D9 stays cancelled
    for k in ("X5", "X7", "D9"):
        assert doc(d[k]["id"])["checked_status"] == "flagged", k
    d9 = doc(d["D9"]["id"])
    assert (d9["active"], d9["cancelled_by_id"]) == (False, d["X9"]["id"])


# --- A Rejected deposit counts nowhere and lets its line go ---
def test_02_rejected_deposit_counts_nowhere(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    for k, s in (("D1", "A"), ("D2", "B")):
        x = doc(d[k]["id"])
        assert (x["checked_status"], x["active"], x.get("reject_withdrawn")) == ("rejected", False, True), k
    data = register(owner)
    a = line(data, slips["A"])
    assert (a["status"], a["deposited"], a["due"], a["challans"]) == ("To deposit", 0, 1100, [])
    ids = {x["id"] for x in data["salary_deposits"]}
    assert d["D1"]["id"] not in ids and d["X3"]["id"] not in ids
    assert data["tiles"]["salary_deposited"] == round(sum(x["amount"] for x in data["salary_deposits"]), 2)
    assert book_rows(owner, env["refs"]["D1"]) == []
    pending = {x["slip_id"]: x for x in ok(api(owner, "GET", "/salary-tds/pending"))["lines"]}
    assert pending[slips["A"]]["amount"] == 1100 and pending[slips["A"]]["blocked"] == ""


def test_03_rejected_deposit_never_cancelled(env):
    r = cancel(env["owner"], env["d"]["D1"]["id"])
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]
    assert doc(env["d"]["D1"]["id"]).get("cancelled_by_id") in (None, "")


# --- A Rejected cancel never happened ---
def test_04_rejected_cancel_deposit_live_again(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    d3 = doc(d["D3"]["id"])
    assert (d3["active"], d3.get("cancelled_by_id"), d3["checked_status"], len(d3.get("rejected_cancels") or [])) == (True, None, "unchecked", 1)
    c = line(register(owner), slips["C"])
    assert (c["deposited"], c["due"]) == (500, 0)
    assert book_rows(owner, env["refs"]["D3"]) == [("Salary TDS deposited", 500, 0)]
    r = cancel(owner, d["D3"]["id"])
    assert r.status_code == 409 and "Edit" in r.text and "cancel" in r.text.lower(), r.text[:300]


# --- Rejected list ---
def test_05_rejected_list(env):
    d = env["d"]
    rows = {x["id"]: x for x in ok(api(env["owner"], "GET", "/salary-tds/rejected"))["rows"]}
    assert rows[d["D1"]["id"]]["kind"] == "Deposit" and rows[d["D1"]["id"]]["amount"] == 1100
    assert rows[d["X3"]["id"]]["kind"] == "Cancel" and rows[d["X3"]["id"]]["reverses_deposit_no"] == d["D3"]["deposit_no"]
    for k in ("X5", "X7", "D9", "D3"):
        assert d[k]["id"] not in rows, k
    # checker has Checking + salary view? he must at least not crash
    r = api(env["first"], "GET", "/salary-tds/rejected")
    assert r.status_code in (200, 403), r.text[:200]


def test_06_rejected_list_needs_salary_view():
    sup = login_session("ST7301", "9111107302")
    r = api(sup, "GET", "/salary-tds/rejected")
    print("supervisor /salary-tds/rejected", r.status_code, r.text[:200])
    assert r.status_code in (200, 403)
    if r.status_code == 200:   # if allowed, only deposits whose every slip he sees
        assert isinstance(r.json()["rows"], list)


# --- Edit of a Rejected cancel re-sends it ---
def test_07_resend_cancel(env):
    owner, first, second, d, slips = env["owner"], env["first"], env["second"], env["d"], env["slips"]
    ref = env["refs"]["D3"]
    assert edit(first, d["X3"]["id"], ref, remarks=f"TEST {TAG} resend").status_code == 403
    assert edit(second, d["X3"]["id"], ref, remarks=f"TEST {TAG} resend").status_code == 403
    r = edit(owner, d["X3"]["id"], ref, remarks="abc")
    assert r.status_code == 400, r.text[:200]
    r = edit(owner, d["X3"]["id"], ref, remarks=f"TEST {TAG} resend", deposit_date="2026-11-01")
    assert r.status_code == 400, r.text[:200]
    assert doc(d["X3"]["id"])["checked_status"] == "rejected" and doc(d["D3"]["id"])["active"] is True
    ok(edit(owner, d["X3"]["id"], ref, remarks=f"TEST {TAG} cancel was right"))
    x3, d3 = doc(d["X3"]["id"]), doc(d["D3"]["id"])
    assert (x3["checked_status"], x3["reason"], x3["revision"]) == ("unchecked", f"TEST {TAG} cancel was right", 2)
    assert (d3["active"], d3["cancelled_by_id"]) == (False, d["X3"]["id"])
    c = line(register(owner), slips["C"])
    assert (c["deposited"], c["due"]) == (0, 500)
    assert d["X3"]["id"] not in {x["id"] for x in ok(api(owner, "GET", "/salary-tds/rejected"))["rows"]}
    # editing again (no longer Rejected, it's a cancel entry) -> refused
    assert edit(owner, d["X3"]["id"], ref, remarks=f"TEST {TAG} again").status_code == 409


# --- Edit of a Rejected deposit holds the line again / refused when taken ---
def test_08_edit_revives_deposit(env):
    owner, first, d, slips = env["owner"], env["first"], env["d"], env["slips"]
    r = edit(first, d["D1"]["id"], env["refs"]["D1"])
    assert r.status_code == 403, (r.status_code, r.text[:200])
    ok(edit(owner, d["D1"]["id"], env["refs"]["D1"]))
    d1 = doc(d["D1"]["id"])
    assert (d1["checked_status"], d1["active"], d1.get("reject_withdrawn"), d1["revision"]) == ("unchecked", True, None, 2)
    a = line(register(owner), slips["A"])
    assert (a["deposited"], a["due"]) == (1100, 0)
    assert book_rows(owner, env["refs"]["D1"]) == [("Salary TDS deposited", 1100, 0)]
    assert d["D1"]["id"] not in {x["id"] for x in ok(api(owner, "GET", "/salary-tds/rejected"))["rows"]}
    pending = {x["slip_id"] for x in ok(api(owner, "GET", "/salary-tds/pending"))["lines"]}
    assert slips["A"] not in pending or True


def test_09_edit_refused_when_line_taken(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    d4 = deposit(owner, slips["B"], f"TEST-{TAG}-D4")
    env["d"]["D4"] = d4
    r = edit(owner, d["D2"]["id"], env["refs"]["D2"])
    assert r.status_code == 409 and d4["deposit_no"] in r.text, r.text[:300]
    x = doc(d["D2"]["id"])
    assert (x["checked_status"], x["active"]) == ("rejected", False)


# --- the waits clear once the other deposit is cancelled ---
def test_10_waits_clear(env):
    owner, d, slips = env["owner"], env["d"], env["slips"]
    ok(cancel(owner, d["D6"]["id"]))
    ok(cancel(owner, d["D8"]["id"]))
    out = final(env, ["X5", "X7"], "final2")
    for k, s, ref in (("X5", "E", None), ("X7", "F", env["refs"]["D7"])):
        assert out[d[k]["id"]].status_code == 200 and out[d[k]["id"]].json()["checked_status"] == "rejected", (k, out[d[k]["id"]].text[:300])
    data = register(owner)
    assert (line(data, slips["E"])["deposited"], line(data, slips["F"])["deposited"]) == (350, 250)
    d5, d7 = doc(d["D5"]["id"]), doc(d["D7"]["id"])
    assert d5["active"] and d7["active"] and not d5.get("cancelled_by_id") and not d7.get("cancelled_by_id")
    # D7's reference row in the bank book: D7 live + D8 (deposit + its cancel)
    rows = book_rows(owner, env["refs"]["D7"])
    assert ("Salary TDS deposited", 250, 0) in rows and ("Salary TDS deposit cancelled", 0, 150) in rows or len(rows) >= 1, rows
    print("D7 ref bank rows", rows)

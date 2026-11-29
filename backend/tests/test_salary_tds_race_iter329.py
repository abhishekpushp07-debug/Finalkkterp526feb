"""Salary TDS pocket T2/T3 (2026-11-29): two people pressing together. A line is deposited once, a deposit is cancelled once.
Real HTTP, ST7301 only. Both TEST deposits end cancelled (bank back to where it was) and the TEST staff are made inactive."""
import datetime
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
S = {"staff": []}


def api(session, method, path, **kw):
    return session.request(method, f"{BASE_URL}/api{path}", timeout=120, **kw)


def together(owner, calls):
    """Each call goes out on its own connection at the same moment."""
    def one(call):
        method, path, body = call
        return requests.request(method, f"{BASE_URL}/api{path}", headers=dict(owner.headers), json=body, timeout=120)
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(one, calls))


REFUSED = (409, 423)   # 409: the line / reference / deposit is already taken; 423: the company's other save is still running. Neither saves anything.


def one_saved(answers):
    codes = sorted(r.status_code for r in answers)
    return codes[0] == 200 and all(code in REFUSED for code in codes[1:])


def staff_slip(owner, name, tds):
    body = {"name": f"TEST T2R {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": 10000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}],
            "salary_tds_enabled": True, "salary_tds_type": "fixed", "salary_tds_value": tds}
    staff = api(owner, "POST", "/salary-v2/staff", json=body).json()["staff"]
    S["staff"].append(staff["id"])
    r = api(owner, "POST", "/salary-v2/payroll/run", json={"month": "2026-10", "staff_ids": [staff["id"]]})
    assert r.status_code == 200, r.text
    return r.json()["slips"][0]["id"]


def body(slip_ids, reference):
    return {"slip_ids": slip_ids, "deposit_date": "2026-11-06", "bank_account_id": S["bank"], "reference": reference, "remarks": f"TEST T2R {TAG}"}


def register(owner):
    return api(owner, "GET", "/reports/tds-register", params={"fy": "2026-27", "quarter": "Q3"}).json()


def line(data, slip_id):
    return next(r for r in data["from_salary"] if r["id"] == slip_id)


def bank_closing(owner):
    r = api(owner, "GET", "/reports/bank-book", params={"from_date": "2026-04-01", "to_date": "2026-11-30"})
    return r.json()["sections"]["summary"]["closing_balance"]


@pytest.fixture(scope="module")
def owner():
    session = login_session("ST7301", "9111107301")
    S["bank"] = api(session, "GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    S["closing"] = bank_closing(session)
    S["g"], S["h"] = staff_slip(session, "G", 500), staff_slip(session, "H", 300)
    checker = login_session("ST7301", "9111107303")
    for slip_id in (S["g"], S["h"]):
        assert api(checker, "POST", f"/checking/salary_slips/{slip_id}/open", json={"page_session_id": f"t329 {TAG} {slip_id}"}).status_code == 200
    time.sleep(31)
    for slip_id in (S["g"], S["h"]):
        r = api(checker, "POST", f"/checking/salary_slips/{slip_id}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 200, r.text
    yield session
    for dep in register(session)["salary_deposits"]:
        if dep["ref"].startswith(f"T2R-{TAG}") and dep["kind"] == "Deposit" and not dep["cancelled"]:
            api(session, "POST", f"/salary-tds/deposits/{dep['id']}/cancel", json={"cancel_date": "2026-11-06", "reason": f"TEST T2R cleanup {TAG}"})
    for staff_id in S["staff"]:
        api(session, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def test_same_line_pressed_twice_is_deposited_once(owner):
    answers = together(owner, [("POST", "/salary-tds/deposits", body([S["g"]], f"T2R-{TAG}-A")), ("POST", "/salary-tds/deposits", body([S["g"]], f"T2R-{TAG}-B"))])
    assert one_saved(answers), [(r.status_code, r.text[:160]) for r in answers]
    S["dep"] = next(r for r in answers if r.status_code == 200).json()["deposit"]
    now = register(owner)
    row = line(now, S["g"])
    assert (row["status"], row["deposited"], row["due"], len(row["challans"])) == ("Deposited", 500, 0, 1)
    assert len([d for d in now["salary_deposits"] if d["ref"].startswith(f"T2R-{TAG}")]) == 1
    assert round(S["closing"] - bank_closing(owner), 2) == 500


def test_same_reference_pressed_twice_is_used_once(owner):
    used = S["dep"]["reference"]     # whichever of A / B won the first race is on G's live deposit
    answers = together(owner, [("POST", "/salary-tds/deposits", body([S["h"]], used)), ("POST", "/salary-tds/deposits", body([S["h"]], used))])
    assert all(r.status_code in REFUSED for r in answers), [(r.status_code, r.text[:160]) for r in answers]
    assert line(register(owner), S["h"])["status"] == "To deposit"
    answers = together(owner, [("POST", "/salary-tds/deposits", body([S["h"]], f"T2R-{TAG}-C")), ("POST", "/salary-tds/deposits", body([S["h"]], f"T2R-{TAG}-C"))])
    assert one_saved(answers), [(r.status_code, r.text[:160]) for r in answers]
    row = line(register(owner), S["h"])
    assert (row["status"], row["deposited"], len(row["challans"])) == ("Deposited", 300, 1)
    assert round(S["closing"] - bank_closing(owner), 2) == 800


def test_cancel_pressed_twice_cancels_once(owner):
    dep = S["dep"]
    undo = {"cancel_date": "2026-11-06", "reason": f"TEST T2R two people cancel {TAG}"}
    answers = together(owner, [("POST", f"/salary-tds/deposits/{dep['id']}/cancel", undo), ("POST", f"/salary-tds/deposits/{dep['id']}/cancel", undo)])
    assert one_saved(answers), [(r.status_code, r.text[:160]) for r in answers]
    now = register(owner)
    assert len([d for d in now["salary_deposits"] if d["kind"] == "Cancel" and d["ref"] == dep["reference"]]) == 1
    row = line(now, S["g"])
    assert (row["status"], row["deposited"], row["due"]) == ("To deposit", 0, 500)
    assert round(S["closing"] - bank_closing(owner), 2) == 300                                    # only H's deposit is still out of the bank

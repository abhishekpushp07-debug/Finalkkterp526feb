"""Salary TDS pockets T1-T3 (2026-11-29): TDS Register "Salary TDS", "Deposit Salary TDS" (bank only, Checking) and "Cancel deposit".
Real HTTP, ST7301 only. TEST staff are made inactive at the end; one live TEST deposit (B, 800) and one cancelled pair are kept as fixtures."""
import datetime
import io
import time

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
REF = f"TEST-STD-{TAG}"
MADE = []
S = {}


def api(session, method, path, **kw):
    return session.request(method, f"{BASE_URL}/api{path}", timeout=120, **kw)


def register(session, quarter="Q3"):
    r = api(session, "GET", "/reports/tds-register", params={"fy": "2026-27", "quarter": quarter})
    assert r.status_code == 200, r.text
    return r.json()


def bank_book(session):
    r = api(session, "GET", "/reports/bank-book", params={"from_date": "2026-04-01", "to_date": "2026-11-30"})
    assert r.status_code == 200, r.text
    return r.json()


def staff_slip(owner, name, base, months, **options):
    body = {"name": f"TEST T1 {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": base, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}], **options}
    staff = api(owner, "POST", "/salary-v2/staff", json=body).json()["staff"]
    MADE.append(staff["id"])
    slips = {}
    for month in months:
        r = api(owner, "POST", "/salary-v2/payroll/run", json={"month": month, "staff_ids": [staff["id"]]})
        assert r.status_code == 200, r.text
        slips[month] = r.json()["slips"][0]
    return staff, slips


def check(checker, module, ids):
    for i in ids:
        assert api(checker, "POST", f"/checking/{module}/{i}/open", json={"page_session_id": f"t327 {TAG} {i}"}).status_code == 200
    time.sleep(31)
    for i in ids:
        r = api(checker, "POST", f"/checking/{module}/{i}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 200, r.text


def deposit(session, slip_ids, **over):
    body = {"slip_ids": slip_ids, "deposit_date": "2026-11-05", "bank_account_id": S["bank"], "reference": REF, "remarks": f"TEST T2 {TAG}", **over}
    return api(session, "POST", "/salary-tds/deposits", json=body)


def line(data, slip):
    return next(r for r in data["from_salary"] if r["id"] == slip["id"])


@pytest.fixture(scope="module")
def owner():
    session = login_session("ST7301", "9111107301")
    S["bank"] = api(session, "GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    S["before"], S["before_q2"], S["book_before"] = register(session), register(session, "Q2"), bank_book(session)
    _, S["a"] = staff_slip(session, "A fixed", 30000, ["2026-09", "2026-10"], salary_tds_enabled=True, salary_tds_type="fixed", salary_tds_value=1500)
    _, S["b"] = staff_slip(session, "B percent", 8000, ["2026-10"], salary_tds_enabled=True, salary_tds_type="pct_of_basic", salary_tds_value=10)
    _, S["c"] = staff_slip(session, "C unchecked", 9000, ["2026-10"], salary_tds_enabled=True, salary_tds_type="fixed", salary_tds_value=700)
    _, S["d"] = staff_slip(session, "D no tds", 9000, ["2026-10"])
    yield session
    for staff_id in MADE:
        api(session, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


@pytest.fixture(scope="module")
def checker(owner):
    session = login_session("ST7301", "9111107303")
    check(session, "salary_slips", [S["a"]["2026-09"]["id"], S["a"]["2026-10"]["id"], S["b"]["2026-10"]["id"]])
    return session


# ── T1: the register ──────────────────────────────────────────────────────────

def test_register_counts_salary_tds_lines(owner):
    now, q2 = register(owner), register(owner, "Q2")
    a, b, c = line(now, S["a"]["2026-10"]), line(now, S["b"]["2026-10"]), line(now, S["c"]["2026-10"])
    assert (a["tds"], b["tds"], c["tds"]) == (1500, 800, 700)
    assert all(r["status"] == "To deposit" and r["deposited"] == 0 and r["due"] == r["tds"] and not r["challans"] for r in (a, b, c))
    assert (a["month_label"], a["date"], a["site"], a["base"], a["gross"], a["party_type"], a["pan_status"]) == ("Oct 2026", "2026-10-31", "S1 Site", 30000, 30000, "staff", "not needed")
    assert all(r["id"] != S["d"]["2026-10"]["id"] for r in now["from_salary"])                 # no Salary TDS line -> not in the register
    assert all(r["id"] != S["a"]["2026-09"]["id"] for r in now["from_salary"])                 # September belongs to Q2
    assert line(q2, S["a"]["2026-09"])["date"] == "2026-09-30"
    t, old = now["tiles"], S["before"]["tiles"]
    assert round(t["salary_tds"] - old["salary_tds"], 2) == 3000 and round(t["tds"] - old["tds"], 2) == 3000
    assert round(t["to_deposit"] - old["to_deposit"], 2) == 4500                                # Q3 lines 3,000 + September's 1,500 brought forward
    assert round(t["salary_to_deposit"] - old["salary_to_deposit"], 2) == 4500
    assert (t["bill_tds"], t["payment_tds"], t["govt_tds"]) == (old["bill_tds"], old["payment_tds"], old["govt_tds"])
    assert round(q2["tiles"]["salary_tds"] - S["before_q2"]["tiles"]["salary_tds"], 2) == 1500
    person = next(r for r in now["individuals"] if r["party_id"] == a["party_id"])
    assert (person["salary_tds"], person["opening"], person["tds"], person["deposited"], person["to_deposit"], person["bill_tds"], person["payment_tds"]) == (1500, 1500, 1500, 0, 3000, 0, 0)
    assert round(sum(r["tds"] for r in now["from_salary"]), 2) == t["salary_tds"] == round(sum(r["salary_tds"] for r in now["individuals"]), 2)


def test_register_excel_has_salary_sheets(owner):
    from openpyxl import load_workbook
    r = api(owner, "GET", "/reports/tds-register/excel", params={"fy": "2026-27", "quarter": "Q3"})
    assert r.status_code == 200, r.text
    book = load_workbook(io.BytesIO(r.content))
    assert {"Salary TDS", "Salary TDS deposits", "All individuals", "Summary"} <= set(book.sheetnames)
    rows = list(book["Salary TDS"].values)
    assert rows[0][:3] == ("Salary month", "Cut on", "Staff") and any(f"TEST T1 A fixed {TAG}" in str(r[2]) for r in rows)
    assert any(str(r[0]).strip().startswith("from salary") for r in book["Summary"].values if r[0])


# ── T2: the deposit ───────────────────────────────────────────────────────────

def test_pending_list_marks_slips_in_checking(owner, checker):
    data = api(owner, "GET", "/salary-tds/pending", params={"month": "2026-10"}).json()
    rows = {r["slip_id"]: r for r in data["lines"]}
    assert rows[S["a"]["2026-10"]["id"]]["blocked"] == "" and rows[S["b"]["2026-10"]["id"]]["blocked"] == ""
    assert rows[S["c"]["2026-10"]["id"]]["blocked"] == "Slip is waiting in Checking"
    assert S["d"]["2026-10"]["id"] not in rows and S["a"]["2026-09"]["id"] not in rows
    assert data["can_deposit"] is True and data["can_cancel"] is True
    everything = api(owner, "GET", "/salary-tds/pending").json()
    assert {"2026-09", "2026-10"} <= {m["month"] for m in everything["months"]}
    seen = api(checker, "GET", "/salary-tds/pending").json()
    assert seen["can_deposit"] is False and seen["can_cancel"] is False


def test_refused_deposits_save_nothing(owner, checker):
    a9, a10, b, c, d = S["a"]["2026-09"]["id"], S["a"]["2026-10"]["id"], S["b"]["2026-10"]["id"], S["c"]["2026-10"]["id"], S["d"]["2026-10"]["id"]
    tries = [(deposit(owner, [a10], bank_account_id=""), 422), (deposit(owner, [a10], bank_account_id="no-such-bank"), 400),
             (deposit(owner, [a10], reference="x"), 422), (deposit(owner, [a10], deposit_date="2026-10-30"), 400),
             (deposit(owner, [a9, a10], deposit_date="2026-10-15"), 400), (deposit(owner, [a10], deposit_date="2099-01-01"), 400),
             (deposit(owner, [c]), 409), (deposit(owner, [d]), 404), (deposit(owner, ["no-such-slip"]), 404), (deposit(owner, []), 422),
             (deposit(owner, [a10, b, c]), 409), (deposit(checker, [a10]), 403)]
    assert [r.status_code for r, _ in tries] == [code for _, code in tries], [(r.status_code, r.text[:120]) for r, _ in tries]
    now = register(owner)
    assert len(now["salary_deposits"]) == len(S["before"]["salary_deposits"]) and now["tiles"]["salary_deposited"] == S["before"]["tiles"]["salary_deposited"]
    assert bank_book(owner)["sections"]["summary"] == S["book_before"]["sections"]["summary"]


def test_deposit_many_staff_and_months_in_one_challan(owner, checker):
    a9, a10, b = S["a"]["2026-09"]["id"], S["a"]["2026-10"]["id"], S["b"]["2026-10"]["id"]
    r = deposit(owner, [a9, a10, b, a10])           # a line ticked twice still counts once
    assert r.status_code == 200, r.text
    dep = r.json()["deposit"]
    S["dep"] = dep
    assert (dep["amount"], dep["staff_count"], dep["checked_status"], dep["reference"], dep["event_type"]) == (3800, 3, "unchecked", REF, "deposit")
    assert dep["deposit_no"].startswith("STD") and dep["months"] == "Sep 2026, Oct 2026"
    now = register(owner)
    for slip, amount in ((S["a"]["2026-10"], 1500), (S["b"]["2026-10"], 800)):
        row = line(now, slip)
        assert (row["status"], row["deposited"], row["due"], row["deposit_date"]) == ("Deposited", amount, 0, "2026-11-05")
        assert row["challans"] == [{"date": "2026-11-05", "ref": REF, "amount": amount, "no": dep["deposit_no"]}]
    assert line(now, S["c"]["2026-10"])["status"] == "To deposit"
    made = next(x for x in now["salary_deposits"] if x["id"] == dep["id"])
    assert (made["amount"], made["staff_count"], made["kind"], made["cancelled"], made["checking"], made["ref"]) == (3800, 3, "Deposit", False, "unchecked", REF)
    assert round(S["before"]["tiles"]["to_deposit"] + 4500 - now["tiles"]["to_deposit"], 2) == 3800
    assert round(now["tiles"]["salary_deposited"] - S["before"]["tiles"]["salary_deposited"], 2) == 3800
    person = next(x for x in now["individuals"] if x["party_id"] == line(now, S["a"]["2026-10"])["party_id"])
    assert (person["opening"], person["tds"], person["deposited"], person["to_deposit"]) == (1500, 1500, 3000, 0)
    assert line(register(owner, "Q2"), S["a"]["2026-09"])["status"] == "To deposit"          # as on 30 Sep it was not yet deposited
    book = bank_book(owner)["sections"]
    mine = [e for e in book["entries"] if e["reference"] == REF]
    assert len(mine) == 1 and (mine[0]["source"], mine[0]["debit"], mine[0]["credit"], mine[0]["date"]) == ("Salary TDS deposited", 3800, 0, "2026-11-05")
    assert round(S["book_before"]["sections"]["summary"]["closing_balance"] - book["summary"]["closing_balance"], 2) == 3800


def test_deposited_line_is_closed(owner):
    a10, b = S["a"]["2026-10"], S["b"]["2026-10"]
    assert deposit(owner, [a10["id"]], reference=f"{REF}-2").status_code == 409                # the line is deposited once
    assert deposit(owner, [S["c"]["2026-10"]["id"]]).status_code == 409                        # same reference, same bank (and C is unchecked)
    r = api(owner, "POST", f"/salary-v2/slips/{a10['id']}/correct-options", json={"salary_tds": 1000, "reason": "TEST T2 locked line"})
    assert r.status_code == 409 and "deposited" in r.json()["detail"], r.text
    slip = api(owner, "GET", f"/salary-v2/slips/{b['id']}").json()["slip"]
    wrong = [x for x in slip["deductions"] if x.get("code") != "salary_tds"]
    assert api(owner, "PUT", f"/salary-v2/slips/{b['id']}", json={"deductions": wrong, "correction_reason": "TEST T2 locked line"}).status_code == 409
    same = api(owner, "GET", f"/salary-v2/slips/{a10['id']}").json()["slip"]
    assert (same["deductions"], same["net_salary"], same["checked_status"]) == (a10["deductions"], a10["net_salary"], "checked")
    assert "salary_tds_deposit_id" not in same                                                 # the slip itself is never written by a deposit
    other = api(owner, "POST", f"/salary-v2/slips/{a10['id']}/correct-options", json={"hra": 500, "reason": "TEST T2 other line still open"})
    assert other.status_code == 200, other.text                                                # the slip's other lines follow today's rules
    assert line(register(owner), a10)["status"] == "Deposited"


def test_deposit_goes_to_checking_and_maker_cannot_check(owner, checker):
    dep = S["dep"]
    waiting = api(checker, "GET", "/checking/pending", params={"module": "salary_tds_deposits"}).json()["entries"]
    row = next(e for e in waiting if e["id"] == dep["id"])
    assert (row["_label"], row["_amount"], row["_ref"], row["_date"]) == ("Salary TDS deposit", 3800, dep["deposit_no"], "2026-11-05")
    detail = api(checker, "GET", f"/checking/salary_tds_deposits/{dep['id']}/detail").json()
    assert len(detail["lines"]) == 3 and sorted(x["amount"] for x in detail["lines"]) == [800, 1500, 1500]
    assert any(f["label"] == "Reference" and f["value"] == REF for f in detail["fields"]) and "lines" not in detail["entry"]
    assert api(owner, "POST", f"/checking/salary_tds_deposits/{dep['id']}/open", json={"page_session_id": f"t327 own {TAG}"}).status_code == 200
    own = api(owner, "POST", f"/checking/salary_tds_deposits/{dep['id']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert own.status_code == 403, own.text
    check(checker, "salary_tds_deposits", [dep["id"]])
    assert next(x for x in register(owner)["salary_deposits"] if x["id"] == dep["id"])["checking"] == "checked"


# ── T3: the cancel ────────────────────────────────────────────────────────────

def cancel(session, deposit_id, **over):
    return api(session, "POST", f"/salary-tds/deposits/{deposit_id}/cancel", json={"cancel_date": "2026-11-10", "reason": f"TEST T3 wrong challan {TAG}", **over})


def test_cancel_is_for_owner_only_and_dated_right(owner, checker):
    dep = S["dep"]
    tries = [(cancel(checker, dep["id"]), 403), (cancel(owner, dep["id"], cancel_date="2026-11-04"), 400), (cancel(owner, dep["id"], cancel_date="2099-01-01"), 400),
             (cancel(owner, dep["id"], reason="x"), 422), (cancel(owner, "no-such-deposit"), 404)]
    assert [r.status_code for r, _ in tries] == [code for _, code in tries], [(r.status_code, r.text[:120]) for r, _ in tries]
    assert next(x for x in register(owner)["salary_deposits"] if x["id"] == dep["id"])["cancelled"] is False


def test_cancel_puts_money_back_and_lines_to_deposit_again(owner, checker):
    dep = S["dep"]
    r = cancel(owner, dep["id"])
    assert r.status_code == 200, r.text
    undo = r.json()["cancel"]
    assert (undo["amount"], undo["event_type"], undo["reverses_deposit_id"], undo["deposit_date"], undo["checked_status"]) == (-3800, "cancel", dep["id"], "2026-11-10", "unchecked")
    assert undo["deposit_no"] != dep["deposit_no"] and sorted(x["amount"] for x in undo["lines"]) == [-1500, -1500, -800]
    now = register(owner)
    for slip in (S["a"]["2026-10"], S["b"]["2026-10"]):
        row = line(now, slip)
        assert (row["status"], row["deposited"], row["due"], row["challans"], row["deposit_date"]) == ("To deposit", 0, row["tds"], [], "")
    rows = {x["id"]: x for x in now["salary_deposits"]}
    assert (rows[dep["id"]]["cancelled"], rows[dep["id"]]["amount"], rows[undo["id"]]["kind"], rows[undo["id"]]["amount"]) == (True, 3800, "Cancel", -3800)
    assert round(now["tiles"]["salary_deposited"] - S["before"]["tiles"]["salary_deposited"], 2) == 0
    assert round(now["tiles"]["to_deposit"] - S["before"]["tiles"]["to_deposit"], 2) == 4500
    book = bank_book(owner)["sections"]
    mine = sorted((e["date"], e["source"], e["debit"], e["credit"]) for e in book["entries"] if e["reference"] == REF)
    assert mine == [("2026-11-05", "Salary TDS deposited", 3800, 0), ("2026-11-10", "Salary TDS deposit cancelled", 0, 3800)]
    assert book["summary"]["closing_balance"] == S["book_before"]["sections"]["summary"]["closing_balance"]
    assert cancel(owner, dep["id"]).status_code == 409 and cancel(owner, undo["id"]).status_code == 404   # a cancel is never cancelled
    waiting = api(checker, "GET", "/checking/pending", params={"module": "salary_tds_deposits"}).json()["entries"]
    assert next(e for e in waiting if e["id"] == undo["id"])["_label"] == "Salary TDS deposit cancel"


def test_after_cancel_line_opens_and_reference_is_free(owner, checker):
    a10, b = S["a"]["2026-10"], S["b"]["2026-10"]
    fix = api(owner, "POST", f"/salary-v2/slips/{a10['id']}/correct-options", json={"salary_tds": 1400, "reason": "TEST T3 line open again"})
    assert fix.status_code == 200, fix.text
    assert line(register(owner), a10)["tds"] == 1400
    again = deposit(owner, [b["id"]])                                                           # the same challan reference works after the cancel
    assert again.status_code == 200, again.text
    assert again.json()["deposit"]["amount"] == 800
    row = line(register(owner), b)
    assert (row["status"], row["due"], [c["ref"] for c in row["challans"]]) == ("Deposited", 0, [REF])
    assert deposit(owner, [a10["id"]], reference=f"{REF}-3").status_code == 409                 # A's slip went back to Checking with its correction


def test_site_limited_person_without_salary_right_sees_nothing():
    supervisor = login_session("ST7301", "9111107302")
    assert api(supervisor, "GET", "/salary-tds/pending").status_code == 403
    assert api(supervisor, "POST", "/salary-tds/deposits", json={"slip_ids": ["x"], "deposit_date": "2026-11-05", "bank_account_id": "x", "reference": "abc"}).status_code == 403

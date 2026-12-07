"""Salary TDS pocket T6 (2026-11-29): the other reports. Payables get one new line "Salary TDS (to deposit)" (old total + new line = new total);
the deposit is bank money out and never a cost; the staff member's own due stays the slip's Net; every figure returns after a cancel.
Real HTTP, ST7301 only. The TEST deposit ends cancelled and the TEST staff is made inactive."""
import csv
import datetime
import io
import time

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
REF = f"T6-CHALLAN-{TAG}"
NAME = f"TEST T6 K {TAG}"
D = {"date_from": "2026-04-01", "date_to": "2026-12-31"}
R = {"from_date": "2026-04-01", "to_date": "2026-12-31"}
S = {"staff": []}
LABEL = "Salary TDS (to deposit)"


def api(session, method, path, **kw):
    return session.request(method, f"{BASE_URL}/api{path}", timeout=180, **kw)


def read(session, path, params):
    r = api(session, "GET", path, params=params)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def family(rows, label):
    return round(sum(r["amount"] or 0 for r in rows if r["family_label"] == label), 2)


def snap(session):
    pay = read(session, "/reports/financial/outstanding-payables", R)["sections"]
    money = read(session, "/simple-reports/company/money-summary", D)["sections"]
    tax = read(session, "/reports/financial/tax-summary", R)["sections"]["summary"]
    site = next(r for r in read(session, "/simple-reports/sites/money-snapshot", D)["sections"]["sites"] if r["site_id"] == SITE)
    flow = read(session, "/simple-reports/company/cashflow", D)["sections"]
    statement = read(session, "/reports/financial/cash-flow", R)["sections"]["summary"]
    expense = read(session, "/detailed-reports/total-expense", D)["summary"]
    finance = read(session, "/reports/financial/summary", R)["sections"]["summary"]
    dues = read(session, "/dues-advance-book", D)["summary"]
    grand = read(session, "/simple-reports/company/total-party-dues", D)["grand_total"]   # since 2026-11-30 the card keeps dues and advance apart
    party_dues = round(grand["advance"] - grand["dues"], 2)
    staff = read(session, "/salary-v2/reports/staff-ledger-summary", {})["sections"]["summary"]
    register = read(session, "/reports/tds-register", {"fy": "2026-27", "quarter": "Q3"})["tiles"]
    credit = read(session, "/reports/parties/credit-analysis", R)["sections"]["summary"]   # same period end as the other books (future-dated deposits exist)
    purpose = lambda name: round(sum(r["amount"] for r in flow["money_out"] if r["purpose"] == name), 2)  # noqa: E731
    return {
        "payables": pay["summary"]["verified_gross_payables"], "payable_tds_line": family(pay["payables"], LABEL), "payable_salary": family(pay["payables"], "Salary payable"),
        "payable_individual_tds": family(pay["payables"], "Individual TDS withheld (to deposit)"),
        "you_owe": money["summary"]["total_payables"], "you_owe_tds_line": family(money["payables"], LABEL), "bank": money["summary"]["bank_balance"],
        "money_out": money["summary"]["period_money_out"], "source_cost": money["summary"]["source_cost"],
        "tax_cut": tax["salary_tds_period_cut"], "tax_deposited": tax["salary_tds_period_deposited"], "tax_due": tax["salary_tds_due"], "tax_opening": tax["salary_tds_opening_due"],
        "individual": (tax["opening_tax_due"], tax["period_withholding"], tax["period_tax_remitted"], tax["tax_due"]),
        "site_tds_payable": site["tax_withheld_payable"], "site_payables": site["total_payables"], "site_tax_remitted": site["tax_remitted"], "site_money_paid": site["money_paid"],
        "site_salary_cost": site["salary_cost"], "site_salary_payable": site["salary_payable"], "site_salary_paid": site["salary_paid"],
        "flow_out": flow["summary"]["money_out"], "flow_tds": purpose("Salary TDS deposited"), "statement_out": statement["money_out"],
        "statement_operating": statement["net_operating"], "total_expense": expense["total_expense"], "salary_expense": expense["salary"],
        "net_profit": finance["net_profit"], "finance_payables": finance["total_payables"],
        "dues": (dues["dues"], dues["advance"], dues["billed"], dues["paid"]), "party_dues": party_dues,
        "staff_due": staff["total_balance"], "staff_cost": staff["period_salary_cost"], "ctc": staff["total_ctc"],
        "register_due": register["salary_to_deposit"], "we_owe": credit["we_owe_amount"], "they_owe": credit["they_owe_amount"]}


def moved(a, b, keys):
    return tuple(round(b[k] - a[k], 2) for k in keys)


def register_row(session):
    data = read(session, "/salary-v2/reports/salary-register", {"month": "2026-10"})["sections"]
    return next(r for r in data["salary_slips"] if r["source_id"] == S["slip"]), data["summary"]


def csv_rows(session):
    r = api(session, "GET", "/salary-v2/export/salary-register", params={"month": "2026-10"})
    assert r.status_code == 200, r.text[:200]
    return list(csv.reader(io.StringIO(r.text)))


@pytest.fixture(scope="module")
def st():
    owner = login_session("ST7301", "9111107301")
    S["bank"] = api(owner, "GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    S["before"] = snap(owner)
    body = {"name": NAME, "designation": "Supervisor", "salary_type": "monthly", "base_salary": 14000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}],
            "salary_tds_enabled": True, "salary_tds_type": "fixed", "salary_tds_value": 700}
    staff = api(owner, "POST", "/salary-v2/staff", json=body).json()["staff"]
    S["staff"].append(staff["id"])
    run = api(owner, "POST", "/salary-v2/payroll/run", json={"month": "2026-10", "staff_ids": [staff["id"]]})
    assert run.status_code == 200, run.text
    S["slip"] = run.json()["slips"][0]["id"]
    S["cut"], S["cut_row"], S["cut_csv"] = snap(owner), register_row(owner), csv_rows(owner)
    checker = login_session("ST7301", "9111107303")
    assert api(checker, "POST", f"/checking/salary_slips/{S['slip']}/open", json={"page_session_id": f"t331 {TAG}"}).status_code == 200
    time.sleep(31)
    r = api(checker, "POST", f"/checking/salary_slips/{S['slip']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert r.status_code == 200, r.text
    r = api(owner, "POST", "/salary-tds/deposits", json={"slip_ids": [S["slip"]], "deposit_date": "2026-11-09", "bank_account_id": S["bank"], "reference": REF,
                                                         "remarks": f"TEST T6 {TAG}"})
    assert r.status_code == 200, r.text
    S["dep"] = r.json()["deposit"]
    S["deposited"], S["deposited_row"], S["deposited_csv"] = snap(owner), register_row(owner), csv_rows(owner)
    S["deposited_slip"] = api(owner, "GET", f"/salary-v2/slips/{S['slip']}").json()["slip"]
    yield owner
    for dep in read(owner, "/reports/tds-register", {"fy": "2026-27", "quarter": "Q3"})["salary_deposits"]:
        if dep["ref"] == REF and dep["kind"] == "Deposit" and not dep["cancelled"]:
            api(owner, "POST", f"/salary-tds/deposits/{dep['id']}/cancel", json={"cancel_date": "2026-11-10", "reason": f"TEST T6 cleanup {TAG}"})
    for staff_id in S["staff"]:
        api(owner, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def test_new_payable_line_adds_to_the_old_total(st):
    b, c = S["before"], S["cut"]
    assert moved(b, c, ("payable_tds_line", "payable_salary", "payables", "you_owe_tds_line", "you_owe", "finance_payables", "site_tds_payable", "site_salary_payable",
                        "site_payables", "we_owe")) == (700, 13300, 14000, 700, 14000, 14000, 700, 13300, 14000, 14000)     # Net to the staff member + Salary TDS to the Govt = Gross
    for snap_ in (b, c):
        assert snap_["payables"] == snap_["you_owe"] == snap_["finance_payables"] == snap_["we_owe"]
        assert snap_["payable_tds_line"] == snap_["you_owe_tds_line"] == snap_["register_due"] == snap_["tax_due"]          # one figure: payables = TDS Register = Tax report
    assert moved(b, c, ("tax_cut", "tax_deposited", "tax_due", "tax_opening")) == (700, 0, 700, 0)
    assert c["individual"] == b["individual"] and c["payable_individual_tds"] == b["payable_individual_tds"]
    assert moved(b, c, ("bank", "money_out", "flow_out", "flow_tds", "statement_out", "site_tax_remitted", "site_money_paid")) == (0,) * 7   # cutting moves no money
    # Kharcha Pocket 4 (owner 2026-12-07): earned salary is no longer kharcha; it counts when paid or when the Salary TDS is deposited
    assert moved(b, c, ("total_expense", "salary_expense", "source_cost", "site_salary_cost", "staff_cost")) == (0, 0, 0, 0, 14000)
    assert moved(b, c, ("staff_due",)) == (13300,) and c["they_owe"] == b["they_owe"]
    assert round(c["dues"][0] - b["dues"][0], 2) == 13300 and c["dues"][1] == b["dues"][1]          # Dues & Advance Book: the staff member is owed the Net, not the Gross
    assert abs(round(c["party_dues"] - b["party_dues"], 2)) in (0, 13300)


def test_deposit_is_bank_money_out_and_not_a_cost(st):
    c, d = S["cut"], S["deposited"]
    assert moved(c, d, ("payable_tds_line", "payables", "you_owe_tds_line", "you_owe", "finance_payables", "site_tds_payable", "site_payables", "we_owe", "register_due",
                        "tax_due")) == (-700,) * 10
    assert moved(c, d, ("tax_cut", "tax_deposited", "tax_opening")) == (0, 700, 0)
    assert moved(c, d, ("bank", "money_out", "flow_out", "flow_tds", "statement_out", "statement_operating", "site_tax_remitted", "site_money_paid")) == (
        -700, 700, 700, 700, 700, -700, 700, 700)
    # Kharcha Pocket 4 (owner 2026-12-07): the deposited Salary TDS is kharcha, once
    assert moved(c, d, ("total_expense", "salary_expense", "source_cost", "site_salary_cost", "net_profit")) == (700, 700, 700, 700, -700)
    same = ("staff_cost", "ctc", "staff_due", "payable_salary", "site_salary_payable",
            "site_salary_paid", "payable_individual_tds", "party_dues", "they_owe")
    assert moved(c, d, same) == (0,) * len(same)                                                    # the staff member's due stays the Net
    assert d["dues"] == c["dues"] and d["individual"] == c["individual"]


def test_salary_register_components_slip_and_csv_say_deposited(st):
    (cut, cut_sum), (dep, dep_sum) = S["cut_row"], S["deposited_row"]
    words = f"Deposited (challan {REF}, 09 Nov 2026)"
    assert (cut["salary_tds"], cut["salary_tds_deposited"], cut["salary_tds_to_deposit"], cut["salary_tds_status"]) == (700, 0, 700, "To deposit")
    assert (dep["salary_tds"], dep["salary_tds_deposited"], dep["salary_tds_to_deposit"], dep["salary_tds_status"]) == (700, 700, 0, words)
    assert moved(cut_sum, dep_sum, ("salary_tds", "salary_tds_deposited", "salary_tds_to_deposit", "gross", "net_payable", "residual_due")) == (0, 700, -700, 0, 0, 0)
    assert round(dep_sum["salary_tds_deposited"] + dep_sum["salary_tds_to_deposit"], 2) == dep_sum["salary_tds"]       # month: cut = deposited + to deposit
    parts = read(st, "/salary-v2/reports/components-breakdown", {"month": "2026-10"})["sections"]["summary"]
    assert (parts["salary_tds"], parts["salary_tds_deposited"], parts["salary_tds_to_deposit"]) == (dep_sum["salary_tds"], dep_sum["salary_tds_deposited"], dep_sum["salary_tds_to_deposit"])
    mark = S["deposited_slip"]["salary_tds_deposit"]
    assert (mark["status"], mark["ref"], mark["date"], mark["no"], mark["amount"], mark["text"]) == ("Deposited", REF, "2026-11-09", S["dep"]["deposit_no"], 700, words)
    listed = next(s for s in read(st, "/salary-v2/slips", {"month": "2026-10", "staff_id": S["staff"][-1], "limit": 200})["slips"] if s["id"] == S["slip"])
    assert listed["salary_tds_deposit"]["status"] == "Deposited"
    for rows, text, deposited in ((S["cut_csv"], "To deposit", 0), (S["deposited_csv"], words, 700)):
        assert rows[0][-1] == "Salary TDS deposit" and len(rows[0]) == 15
        mine = next(r for r in rows if len(r) > 1 and r[1] == NAME)
        assert (mine[7], mine[-1]) in (("700", text), ("700.0", text))
    tail = lambda rows: {r[0]: float(r[1]) for r in rows if r and r[0].startswith("Salary TDS ") and len(r) == 2}  # noqa: E731
    a, z = tail(S["cut_csv"]), tail(S["deposited_csv"])
    assert round(z["Salary TDS deposited"] - a["Salary TDS deposited"], 2) == 700 and round(a["Salary TDS to deposit"] - z["Salary TDS to deposit"], 2) == 700
    assert a["Salary TDS cut"] == z["Salary TDS cut"] == round(z["Salary TDS deposited"] + z["Salary TDS to deposit"], 2)


def test_cancel_brings_every_figure_back(st):
    r = api(st, "POST", f"/salary-tds/deposits/{S['dep']['id']}/cancel", json={"cancel_date": "2026-11-10", "reason": f"TEST T6 wrong challan {TAG}"})
    assert r.status_code == 200, r.text
    now, c = snap(st), S["cut"]
    numbers = [k for k, v in c.items() if not isinstance(v, tuple)]
    assert moved(c, now, numbers) == (0,) * len(numbers), {k: (c[k], now[k]) for k in numbers if c[k] != now[k]}
    assert now["dues"] == c["dues"] and now["individual"] == c["individual"]
    row, _ = register_row(st)
    assert (row["salary_tds_deposited"], row["salary_tds_to_deposit"], row["salary_tds_status"]) == (0, 700, "To deposit")
    slip = api(st, "GET", f"/salary-v2/slips/{S['slip']}").json()["slip"]
    assert slip["salary_tds_deposit"] == {"status": "To deposit", "amount": 700, "text": "To deposit"}

"""T1 iteration 427 — Kharcha Pocket 4 (staff = paid) cross-checks: one number everywhere for ST7301 + WA2606, salary drill
labels, total_expense drill never counts earned salary, dues/ledger still show earned as baaki. Read-only."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

SPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
COS = [("ST7301", "9111107301"), ("WA2606", "9111102606")]
_S = {}


def sess(code, phone):
    if code not in _S:
        _S[code] = login_session(code, phone)
    return _S[code]


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=240)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def card(s):
    return get(s, "/api/dashboard/company-report/current_status_v1", from_date=SPAN["date_from"], to_date=SPAN["date_to"])


# One number everywhere (card == analysis == expense report == owner check) for both companies
@pytest.mark.parametrize("code,phone", COS)
def test_one_number(code, phone):
    s = sess(code, phone)
    t = card(s)["company_totals"]
    an = get(s, "/api/simple-reports/company/detailed-analysis", **SPAN)
    eb = next(k["expense_breakdown"] for k in an["kpis"] if k.get("drilldown_type") == "expense_aggregate")
    es = get(s, "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    print(code, t["total_expense"], an["grand_totals"]["total_expense"], eb["total"], es["total_expense"])
    # Pocket 5 closed the old WA2606 gap: interest is now byaaj diya and sits on the card too
    assert abs(t["total_expense"] - eb["total"]) < 0.01 and abs(eb["total"] - es["total_expense"]) < 0.01
    assert abs(eb["salary"] - es["salary"]) < 0.01 and abs(eb["advance"] - es["advance"]) < 0.01
    ck = get(s, "/api/owner-app/v1/check/current-status")
    assert ck["ok"] is True, ck


# Salary kharcha drill: first grand total == KPI, earned shown separately; card salary == paid + tds
@pytest.mark.parametrize("code,phone", COS)
def test_salary_drill(code, phone):
    s = sess(code, phone)
    c = card(s)
    an = get(s, "/api/simple-reports/company/detailed-analysis", **SPAN)
    kpi = next(k for k in an["kpis"] if k.get("drilldown_type") == "cost_salary")
    d = get(s, "/api/simple-reports/kpi-drilldown", type="cost_salary", **SPAN)
    g = {x["label"]: x["value"] for x in d["grand_totals"]}
    assert d["grand_totals"][0]["label"] == "Salary kharcha (paid + TDS jama)"
    assert d["grand_totals"][0]["value"] == kpi["value"]
    assert "Salary Earned (sirf baaki)" in g
    site_sal = round(sum((x.get("cost_components") or {}).get("salary", 0) for x in c["site_table"]), 2)
    assert abs(site_sal - kpi["value"]) < 0.05, (site_sal, kpi["value"])
    assert abs(g["Salary Paid (cash)"] - c["company_totals"]["salary_paid"]) < 0.05
    assert abs(g["Salary Earned (sirf baaki)"] - c["company_totals"]["salary_earned"]) < 0.05


# total_expense / other_cost drills never carry earned salary rows; reconcile to card
@pytest.mark.parametrize("code,phone", COS)
@pytest.mark.parametrize("field", ["other_cost", "total_expense", "non_supplier_cost"])
def test_drills_no_earned(code, phone, field):
    s = sess(code, phone)
    t = card(s)["company_totals"]
    d = get(s, "/api/simple-reports/company/partb-drilldown", field=field, **SPAN)
    sources = {r["source"] for r in d["rows"]}
    assert "Salary earned" not in sources and "Legacy salary cash basis" not in sources, sources
    assert d["meta"]["reconciliation_difference"] == 0
    assert abs(d["meta"]["total"] - t[field]) < 0.01, (d["meta"]["total"], t[field])


# Dues unchanged: staff ledger still owes earned salary (due - paid = balance; period cost == earned)
def test_staff_ledger_still_earned():
    s = sess(*COS[0])
    c = card(s)["company_totals"]
    sm = get(s, "/api/salary-v2/reports/staff-ledger-summary")["sections"]["summary"]
    assert abs(sm["total_salary_due"] - sm["total_salary_paid"] - sm["total_balance"]) < 0.05
    assert sm["total_salary_due"] > sm["total_salary_paid"] > 0
    assert abs(sm["period_salary_cost"] - c["salary_earned"]) < 0.05
    book = get(s, "/api/dues-advance-book")
    staff = next(x for x in book["types"] if x["type"] == "staff")["total"]
    print("dues staff", staff)
    assert staff["billed"] > staff["paid"] and staff["dues"] > 0

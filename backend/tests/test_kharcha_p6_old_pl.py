"""Kharcha Pocket 6 (owner 2026-12-07, Milaan): Site-wise P&L and Site Performance show the Current Status card's kharcha.
Per site: old cost = card total expense − internal transfer kharcha + FD principal loss. ST7301 + WA2606 (preview test companies)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session

import old_pl_kharcha

COS = {"ST7301": "9111107301", "WA2606": "9111102606"}
F, T = "2026-04-01", "2026-12-31"
_S, _C = {}, {}


def get(code, path, **params):
    if code not in _S:
        _S[code] = login_session(code, COS[code])
    key = (code, path, tuple(sorted(params.items())))
    if key not in _C:
        r = _S[code].get(f"{BASE_URL}{path}", params=params, timeout=300)
        assert r.status_code == 200, (path, r.status_code, r.text[:200])
        _C[key] = r.json()
    return _C[key]


def card(code):
    return get(code, "/api/dashboard/company-report/current_status_v1", from_date=F, to_date=T)


def perf(code):
    return get(code, "/api/reports/projects/site-performance", period="custom", from_date=F, to_date=T)["sections"]


def test_rule_is_on():
    assert old_pl_kharcha.old_pl_rule()


@pytest.mark.parametrize("code", list(COS))
def test_site_performance_site_by_site_is_the_card(code):
    rows = {r["site_id"]: r for r in card(code)["site_table"]}
    for p in perf(code)["by_site"]:
        r = rows[p["site_id"]]
        cc = r["cost_components"]
        assert abs(p["total_expense"] - (r["total_expense"] - r["transfer_kharcha"] + p["fd_principal_loss"])) < 0.01, p["name"]
        assert (p["salary"], p["interest"], p["non_supplier_payments"], p["supplier_bills"]) == \
            (cc["salary"], cc["interest_paid"], r["non_supplier_cost"], r["total_bill_value"]), p["name"]


@pytest.mark.parametrize("code", list(COS))
def test_site_wise_pl_total_is_card_and_insights(code):
    legacy = get(code, "/api/reports/site-profit", from_date=F, to_date=T)
    an = get(code, "/api/simple-reports/company/detailed-analysis", date_from=F, date_to=T)
    eb = next(k["expense_breakdown"] for k in an["kpis"] if k.get("expense_breakdown"))
    fd = sum(p["fd_principal_loss"] for p in perf(code)["by_site"])
    assert abs(legacy["total_cost"] - (card(code)["company_totals"]["total_expense"] + fd)) < 0.01
    assert abs(legacy["total_cost"] - eb["total"]) < 0.01
    assert "salary earned" not in legacy["basis"] and "card" in legacy["basis"]


@pytest.mark.parametrize("code", list(COS))
def test_profit_is_revenue_minus_the_card_kharcha(code):
    for p in perf(code)["by_site"]:
        assert abs(p["net_profit"] - (p["total_revenue"] - p["total_expense"])) < 0.01, p["name"]
        assert abs(p["gross_profit"] - (p["revenue"] - p["supplier_bills"] - p["non_supplier_payments"]
                                        - (p["total_expense"] - p["supplier_bills"] - p["non_supplier_payments"] - p["interest"]))) < 0.01, p["name"]
    assert "salary earned" not in perf(code)["note"]


STALE = ("salary earned, advance until", "Earned salary and accrued interest are kharcha", "interest accrued; govt income",
         "salary earned at the slip's site split", "Earned is the period salary cost")
REPORTS = [("/api/reports/operations/kpi-dashboard", {"period": "custom", "from_date": F, "to_date": T}),
           ("/api/simple-reports/company/net-profit", {"date_from": F, "date_to": T}),
           ("/api/simple-reports/company/gross-profit", {"date_from": F, "date_to": T}),
           ("/api/simple-reports/sites/cost-split", {"date_from": F, "date_to": T}),
           ("/api/reports/projects/labour-analysis", {"period": "custom", "from_date": F, "to_date": T}),
           ("/api/simple-reports/people/staff-advance", {"date_from": F, "date_to": T})]


@pytest.mark.parametrize("path,params", REPORTS)
def test_report_words_follow_the_rule(path, params):
    text = str(get("ST7301", path, **params))
    assert not [w for w in STALE if w in text], path
    if "staff-advance" not in path:
        assert "byaaj diya" in text and "salary paid + Salary TDS jama" in text, path


def test_owner_app_expense_heads_words():
    no = next(k["no"] for k in get("ST7301", "/api/simple-reports/company/detailed-analysis", date_from=F, date_to=T)["kpis"]
              if k["drilldown_type"] == "expense_aggregate")
    popup = str(get("ST7301", "/api/owner-app/v1/reports/company-insights.expenses", no=no, date_from=F, date_to=T))
    assert "Interest Paid (Byaaj Diya)" in popup and "Salary Kharcha (Paid + TDS Jama)" in popup and "Interest Accrued" not in popup

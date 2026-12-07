"""T1 iter429: Kharcha Pocket 5b (loan India date) + Pocket 6a (old P&L Milaan) + 6b (words). ST7301 / WA2606 preview test companies.
Invariants only (totals drift). The one write: a TEST 10 rupee loan repayment dated India-today on ST7301 LOAN00001, reversed at the end."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
COS = {"ST7301": "9111107301", "WA2606": "9111102606"}
F, T = "2026-04-01", "2026-12-31"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
IST_TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
_S, _C = {}, {}


def s(code):
    if code not in _S:
        _S[code] = login_session(code, COS[code])
    return _S[code]


def get(code, path, **params):
    key = (code, path, tuple(sorted(params.items())))
    if key not in _C:
        r = s(code).get(f"{BASE_URL}{path}", params=params, timeout=300)
        assert r.status_code == 200, (path, r.status_code, r.text[:300])
        _C[key] = r.json()
    return _C[key]


# ---- Pocket 5b: loan engine uses India's calendar day
def test_loan_stats_as_of_is_india_today():
    loan = s("ST7301").get(f"{API}/loans-v2/{LOAN}", timeout=120).json()
    assert loan.get("as_of") == IST_TODAY, (loan.get("as_of"), IST_TODAY)


def test_payment_dated_india_today_is_in_stats():
    owner = s("ST7301")
    before = owner.get(f"{API}/loans-v2/{LOAN}", timeout=120).json()["stats"]["interest_paid_total"]
    banks = owner.get(f"{API}/bank-accounts").json()
    bank = next(b["id"] for b in banks.get("accounts") or banks.get("bank_accounts") or [] if (b.get("status") or "active") == "active")
    r = owner.post(f"{API}/loans-v2/{LOAN}/payments", json={"date": IST_TODAY, "amount_total": 10, "allocation_interest": 10,
                                                            "allocation_principal": 0, "bank_account_id": bank, "remarks": "TEST T1 iter429 IST day"})
    assert r.status_code == 200, r.text[:300]
    pay = r.json()["payment"]
    try:
        after = owner.get(f"{API}/loans-v2/{LOAN}", timeout=120).json()
        assert after["as_of"] == IST_TODAY
        assert abs(after["stats"]["interest_paid_total"] - (before + 10)) < 0.01, (before, after["stats"]["interest_paid_total"])
    finally:
        rev = owner.post(f"{API}/loans-v2/{LOAN}/payments/{pay['id']}/reverse", json={"date": IST_TODAY, "reason": "TEST T1 iter429 cleanup"})
        assert rev.status_code == 200, rev.text[:300]
    back = owner.get(f"{API}/loans-v2/{LOAN}", timeout=120).json()["stats"]["interest_paid_total"]
    assert abs(back - before) < 0.01


# ---- Pocket 6a: Site-wise P&L per site = card per site (minus transfers, plus FD loss)
@pytest.mark.parametrize("code", list(COS))
def test_site_wise_pl_rows_match_card_rows(code):
    card = {r["site_id"]: r for r in get(code, "/api/dashboard/company-report/current_status_v1", from_date=F, to_date=T)["site_table"]}
    perf = {p["site_id"]: p for p in get(code, "/api/reports/projects/site-performance", period="custom", from_date=F, to_date=T)["sections"]["by_site"]}
    legacy = get(code, "/api/reports/site-profit", from_date=F, to_date=T)
    assert legacy["sites"], "no rows"
    for row in legacy["sites"]:
        c, p = card[row["site_id"]], perf[row["site_id"]]
        assert abs(row["total_cost"] - (c["total_expense"] - c["transfer_kharcha"] + p["fd_principal_loss"])) < 0.01, row["site_name"]
        assert abs(row["profit"] - (row["total_revenue"] - row["total_cost"])) < 0.01, row["site_name"]
        assert (row["salary"], row["interest"]) == (c["cost_components"]["salary"], c["cost_components"]["interest_paid"])
        assert abs(row["total_revenue"] - p["total_revenue"]) < 0.01
    assert abs(legacy["total_profit"] - sum(r["profit"] for r in legacy["sites"])) < 0.05
    assert "salary earned" not in legacy["basis"].lower()


def test_site_wise_pl_cache_is_stable():
    a = get("ST7301", "/api/reports/site-profit", from_date=F, to_date=T)
    b = s("ST7301").get(f"{BASE_URL}/api/reports/site-profit", params={"from_date": F, "to_date": T}, timeout=300).json()
    assert abs(a["total_cost"] - b["total_cost"]) < 0.01


def test_site_wise_pl_without_dates_works():
    r = s("WA2606").get(f"{API}/reports/site-profit", timeout=300)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert abs(d["total_profit"] - (d["total_revenue"] - d["total_cost"])) < 0.05


def test_profit_engine_old_pl_net_formula():
    d = get("ST7301", "/api/reports/financial/profitability", period="custom", from_date=F, to_date=T)
    text = json.dumps(d)
    assert "Earned salary and accrued interest are kharcha" not in text and "loan interest accrued is kharcha" not in text


# ---- Pocket 6b: words follow the rule
STALE = ("salary earned is kharcha", "loan interest accrued is kharcha", "Earned salary and accrued interest are kharcha",
         "Earned is the period salary cost", "Interest Accrued", "Staff Advances (Not Yet Adjusted)", "Salary (earned)", "Loan interest (accrued)")


@pytest.mark.parametrize("path,params", [
    ("/api/simple-reports/company/net-profit", {"date_from": F, "date_to": T}),
    ("/api/simple-reports/company/gross-profit", {"date_from": F, "date_to": T}),
    ("/api/reports/financial/profitability", {"period": "custom", "from_date": F, "to_date": T}),
    ("/api/reports/operations/kpi-dashboard", {"period": "custom", "from_date": F, "to_date": T}),
    ("/api/reports/projects/labour-analysis", {"period": "custom", "from_date": F, "to_date": T}),
    ("/api/reports/projects/cost-analysis", {"period": "custom", "from_date": F, "to_date": T}),
    ("/api/simple-reports/sites/cost-split", {"date_from": F, "date_to": T}),
    ("/api/simple-reports/people/staff-advance", {"date_from": F, "date_to": T}),
])
@pytest.mark.parametrize("code", list(COS))
def test_no_stale_kharcha_words(code, path, params):
    text = json.dumps(get(code, path, **params), ensure_ascii=False)
    assert not [w for w in STALE if w in text], [w for w in STALE if w in text]


def test_cost_analysis_kind_labels():
    kinds = [k["kind"] for k in get("ST7301", "/api/reports/projects/cost-analysis", period="custom", from_date=F, to_date=T)["sections"]["by_cost_kind"]]
    assert "Salary (paid + TDS jama)" in kinds and "Loan byaaj (diya)" in kinds, kinds


def test_cost_split_advance_label():
    text = json.dumps(get("ST7301", "/api/simple-reports/sites/cost-split", date_from=F, date_to=T), ensure_ascii=False)
    assert "Staff advance (diya − wapsi)" in text


@pytest.mark.parametrize("code", list(COS))
def test_owner_app_expense_popup_heads(code):
    no = next(k["no"] for k in get(code, "/api/simple-reports/company/detailed-analysis", date_from=F, date_to=T)["kpis"]
              if k["drilldown_type"] == "expense_aggregate")
    text = json.dumps(get(code, "/api/owner-app/v1/reports/company-insights.expenses", no=no, date_from=F, date_to=T), ensure_ascii=False)
    assert "Interest Paid (Byaaj Diya)" in text and "Salary Kharcha (Paid + TDS Jama)" in text
    assert "Interest Accrued" not in text and "Salary Expense" not in text


def test_profit_settings_not_mounted():
    assert s("ST7301").get(f"{API}/profit-settings/site", timeout=60).status_code == 404

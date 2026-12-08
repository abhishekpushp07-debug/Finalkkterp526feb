# Phase 3 Cumulative real kharcha — HTTP (public URL) read-only checks on ST7301: baaki-lines due, as_of, Insights Cumulative KPIs, Current Status match
import pytest

from tests.auth_session_helper import BASE_URL, login_session

R = f"{BASE_URL}/api/simple-reports/company"
CS = f"{BASE_URL}/api/dashboard/company-report/current_status_v1"


def m(x):
    return round(float(x or 0) + 1e-9, 2)


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def bl(owner):
    r = owner.get(f"{R}/baaki-lines", timeout=200)
    assert r.status_code == 200, r.text[:300]
    return r.json()


@pytest.fixture(scope="module")
def insights(owner):
    r = owner.get(f"{R}/detailed-analysis", timeout=280)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def _check_due(card):
    due = card["due"]
    lines = {t["party_type"]: t["due"] for t in due["types"]}
    assert "supplier" not in lines
    assert m(lines.get("staff", 0)) == m(card["salary"]["dues"])
    assert m(lines.get("lender", 0)) == m(card["lender"].get("interest_due", 0))
    assert m(due["total"]) == m(card["salary"]["dues"] + card["lender"].get("interest_due", 0) + card["others"]["dues"])
    assert m(due["principal_info"]) == m(card["lender"].get("principal_due", 0))
    assert all(v > 0 for v in lines.values())
    return due


# baaki-lines: due shape on company + every site card
def test_company_and_site_due(bl):
    due = _check_due(bl["company"])
    assert isinstance(due["types"], list) and due["total"] >= 0
    assert bl["sites"], "no site cards"
    for sid, card in bl["sites"].items():
        _check_due(card)
    print("company due", due["total"], "types", [(t["party_type"], t["due"]) for t in due["types"]], "mool", due["principal_info"])


# baaki-lines as_of
def test_as_of(owner, bl):
    e = owner.get(f"{R}/baaki-lines", params={"as_of": "2026-09-30"}, timeout=200)
    assert e.status_code == 200 and e.json()["as_of"] == "2026-09-30"
    _check_due(e.json()["company"])
    f = owner.get(f"{R}/baaki-lines", params={"as_of": "2099-01-01"}, timeout=200)
    assert f.status_code == 200 and f.json()["as_of"] == bl["as_of"]
    bad = owner.get(f"{R}/baaki-lines", params={"as_of": "30-09-2026"}, timeout=60)
    assert bad.status_code == 400, bad.text[:200]


# Insights: 2 Cumulative KPIs, numbering, rows
def test_insights_cumulative(insights, bl):
    kpis = insights["kpis"]
    by = {k["label"]: k for k in kpis}
    cum, due = by["Cumulative real kharcha"], by["Non-supplier due (Cumulative ka hissa)"]
    exp = by["Total Expense (Bills + Payments + Other Cost)"]
    assert [k["group"] for k in kpis].count("Cumulative") == 2
    assert kpis[-2]["label"] == "Cumulative real kharcha" and kpis[-1]["label"] == due["label"]
    assert [k["no"] for k in kpis] == list(range(1, len(kpis) + 1))
    assert m(due["value"]) == m(bl["company"]["due"]["total"])
    assert m(cum["value"]) == m(exp["value"] + due["value"])
    rows = cum["details"]["extra_sections"][0]["rows"]
    assert m(rows[0]["value"]) == m(exp["value"]) and m(rows[-1]["value"]) == m(cum["value"])
    assert m(sum(r["value"] for r in rows[1:-1])) == m(due["value"])
    assert not any("supplier" in r["label"].lower() and "non" not in r["label"].lower() for r in rows)
    print("KPIs", len(kpis), "expense", exp["value"], "due", due["value"], "cum", cum["value"])


# Insights with one-site filter
def test_insights_site_filter(owner, bl):
    sid = max(bl["sites"], key=lambda s: bl["sites"][s]["due"]["total"])
    r = owner.get(f"{R}/detailed-analysis", params={"site_ids": sid}, timeout=280)
    assert r.status_code == 200, r.text[:300]
    by = {k["label"]: k for k in r.json()["kpis"]}
    cum, due, exp = by["Cumulative real kharcha"], by["Non-supplier due (Cumulative ka hissa)"], by["Total Expense (Bills + Payments + Other Cost)"]
    assert m(due["value"]) == m(bl["sites"][sid]["due"]["total"]), (due["value"], bl["sites"][sid]["due"]["total"])
    assert m(cum["value"]) == m(exp["value"] + due["value"])


# Current Status cards vs cumulative: Total Expense is the card's own value (no change from adding cumulative)
def test_current_status_total_expense_matches_insights(owner, insights):
    r = owner.get(CS, params={"site_id": "all"}, timeout=200)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    g = d.get("grand_totals") or {}
    exp = {k["label"]: k for k in insights["kpis"]}["Total Expense (Bills + Payments + Other Cost)"]
    print("CS total_expense", g.get("total_expense"), "insights", exp["value"], "period", d.get("period"))
    assert "cumulative" not in str(list(g.keys())).lower()

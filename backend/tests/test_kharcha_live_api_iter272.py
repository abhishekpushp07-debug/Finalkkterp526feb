"""Iter 272: live kharcha rule v26 + per-counterpart site transfer (FU1750, read-only API checks)."""
import pytest
import requests

from auth_session_helper import BASE_URL, login_session

DF, DT = "2026-04-01", "2026-11-30"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
CS = f"{BASE_URL}/api/dashboard/company-report/current_status_v1"
COMPARE = ["total_bill_value", "advance_to_supplier", "non_supplier_cost", "transfer_kharcha", "transfer_income", "total_expense", "status_value"]


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def cs(owner):
    r = owner.get(CS, params={"from_date": DF, "to_date": DT}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def sites_of(data):
    return data.get("site_table") or data.get("sites") or data.get("site_rows") or data.get("rows") or []


def by_name(data, name):
    return next(s for s in sites_of(data) if (s.get("site_name") or s.get("site")) == name)


# Current Status: rule basis, per-site fields, formula
def test_current_status_basis_and_fields(cs):
    assert cs["company_totals"]["calculation_basis"] == "kharcha_rule_v26"
    rows = sites_of(cs)
    assert rows, list(cs.keys())
    for s in rows:
        for k in ("transfer_kharcha", "transfer_income", "transfer_pairs", "advance_to_supplier"):
            assert k in s, (k, s.get("site_name"))
        for p in s["transfer_pairs"]:
            assert set(["site_id", "site", "received", "sent", "net", "counted_as", "transfers", "last_date"]) <= set(p)
            assert p["counted_as"] in ("kharcha", "income", "barabar")
        calc = s["effective_revenue"] + s["income_from_source"] + s["transfer_income"] - s["total_expense"]
        assert abs(calc - s["status_value"]) <= 0.01, (s.get("site_name"), calc, s["status_value"])


def test_site_b_and_office_transfer_lines(cs):
    b, o = by_name(cs, "Full175 Site B"), by_name(cs, "Full175 Office")
    assert b["transfer_kharcha"] == 4800 and b["transfer_income"] == 0
    pb = next(p for p in b["transfer_pairs"] if p["site"] == "Full175 Office")
    assert (pb["received"], pb["sent"], pb["net"], pb["counted_as"]) == (6000, 1200, 4800, "kharcha")
    assert o["transfer_income"] == 4800 and o["transfer_kharcha"] == 0
    po = next(p for p in o["transfer_pairs"] if p["site"] == "Full175 Site B")
    assert (po["received"], po["sent"], po["counted_as"]) == (1200, 6000, "income")


def test_company_totals_cancel(cs):
    t = cs["company_totals"]
    assert t["transfer_kharcha"] == 0 and t["transfer_income"] == 0
    # Kharcha Pocket 4: salary earned 2500.19 -> paid 1550.08; Pocket 5: + byaaj diya 3550 (FU1750 loan payments, Apr-Nov)
    assert abs(t["status_value"] - (-169668.72)) <= 0.01, t["status_value"]


def test_site_filter_keeps_own_lines(owner):
    r = owner.get(CS, params={"from_date": DF, "to_date": DT, "site_id": SITE_B}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert d["company_totals"]["transfer_kharcha"] == 4800, d["company_totals"].get("transfer_kharcha")
    assert all(s["site_id"] == SITE_B for s in sites_of(d))


# Part B drilldown reconciliation
@pytest.mark.parametrize("field", ["bill_value", "advance_to_supplier", "non_supplier_cost", "total_expense", "transfer_kharcha", "transfer_income"])
@pytest.mark.parametrize("site", ["Full175 Site B", "Full175 Office"])
def test_partb_drilldown_reconciles(owner, cs, field, site):
    sid = by_name(cs, site)["site_id"]
    office = by_name(cs, "Full175 Office")["site_id"]
    r = owner.get(f"{BASE_URL}/api/simple-reports/company/partb-drilldown",
                  params={"field": field, "site_id": sid, "date_from": DF, "date_to": DT}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert abs(d["meta"].get("reconciliation_difference", 0)) <= 0.01, d["meta"]
    rows = d.get("rows") or d.get("items") or []
    for row in rows:
        if row.get("source_type") == "site_transfer" or str(row.get("open_url", "")).startswith("/reports/site-transfers"):
            url = row["open_url"]
            assert url.startswith("/reports/site-transfers?report=by-item"), url
            assert SITE_B in url and office in url, url
    if field in ("transfer_kharcha", "transfer_income") and (field == "transfer_kharcha") == (site == "Full175 Site B"):
        assert any(str(x.get("open_url", "")).startswith("/reports/site-transfers?report=by-item") for x in rows), rows[:2]


# Company Insights matches Current Status
def test_insights_match_current_status(owner, cs):
    r = owner.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"date_from": DF, "date_to": DT}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    g = d["grand_totals"]
    assert g["transfer_kharcha"] == 0 and g["transfer_income"] == 0 and g.get("calculation_basis") == "kharcha_rule_v26", g
    cur = {s["site_id"]: s for s in sites_of(cs)}
    cs_key = {"total_bill_value": ["total_bill_value", "bill_value"]}
    bad = []
    for row in d["site_table"]:
        c = cur.get(row["site_id"])
        if not c:
            continue
        for k in COMPARE:
            ck = next((x for x in cs_key.get(k, [k]) if x in c), k)
            if abs((row.get(k) or 0) - (c.get(ck) or 0)) > 0.01:
                bad.append((row.get("site_name"), k, row.get(k), c.get(ck)))
    assert not bad, bad


def test_q21_report_and_net_profit(owner):
    r = owner.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"date_from": DF, "date_to": DT, "view": "report"}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    s = r.json()["sections"]["summary"]
    assert abs(s["difference"]) <= 0.01 and s["differing_lines"] == 0, s
    n = owner.get(f"{BASE_URL}/api/simple-reports/company/net-profit", params={"date_from": DF, "date_to": DT}, timeout=180)
    assert n.status_code == 200, n.text[:300]
    assert "site_transfer_income" in n.json()["sections"]["summary"]


def test_by_item_pair_report(owner, cs):
    office = by_name(cs, "Full175 Office")["site_id"]
    r = owner.get(f"{BASE_URL}/api/site-transfer-reports/by-item",
                  params={"date_from": DF, "date_to": DT, "source_sites": f"{office},{SITE_B}", "dest_sites": f"{SITE_B},{office}"}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    txt = r.text
    assert "ST00001" in txt or "7200" in txt or "7,200" in txt, txt[:600]
    print(txt[:1500])


# Site-scoped viewer
def test_site_b_viewer_scope(cs):
    v = login_session("FU1750", "9017532603")
    r = v.get(CS, params={"from_date": DF, "to_date": DT}, timeout=120)
    assert r.status_code in (200, 403), r.text[:300]
    if r.status_code == 403:
        pytest.skip("viewer has no Current Status access")
    rows = sites_of(r.json())
    names = {s.get("site_name") for s in rows}
    print("viewer sites", names, r.json()["company_totals"].get("transfer_kharcha"))
    assert names <= {"Full175 Site B"}, names
    for s in rows:
        for p in s["transfer_pairs"]:
            assert s["site_id"] == SITE_B

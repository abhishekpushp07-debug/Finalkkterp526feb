"""T1 iter411: Phase 12 site-isolation independent checks with exact expected values (read-only on FU1750/JO2026; PR1212 throwaway)."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"


@pytest.fixture(scope="module")
def fu():
    return {"viewer": login_session("FU1750", "9017532602"), "owner": login_session("FU1750", "9017532522")}


def g(s, path, **params):
    r = s.get(API + path, params=params, timeout=120)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text


# Recent activity
def test_recent_activity(fu):
    c, v = g(fu["viewer"], "/dashboard/recent-activity")
    c2, o = g(fu["owner"], "/dashboard/recent-activity")
    print("viewer", len(v["activities"]), [a.get("site_name") or a.get("site") for a in v["activities"]])
    print("owner", len(o["activities"]))
    assert c == 200 and c2 == 200
    assert len(o["activities"]) == 9
    assert len(v["activities"]) < len(o["activities"])
    assert "_id" not in json.dumps(v)


# Outstanding payables / receivables
def test_outstanding(fu):
    _, v = g(fu["viewer"], "/outstanding/payables")
    _, o = g(fu["owner"], "/outstanding/payables")
    print(v["summary"], o["summary"])
    assert v["summary"]["total_pending"] == 0
    assert o["summary"]["total_pending"] == 120000
    for path, key in (("/outstanding/payables", "site_ids"), ("/outstanding/receivables", "site_ids"), ("/outstanding/receivable-entries", "site_id")):
        c, d = g(fu["viewer"], path, **{key: SITE_B})
        print(path, c, d)
        assert c == 403
        assert g(fu["owner"], path, **{key: SITE_B})[0] == 200
    c, d = g(fu["viewer"], "/outstanding/receivables")
    assert c == 200
    c, d = g(fu["viewer"], "/outstanding/receivable-entries")
    assert c == 200


# Company insights
def test_company_insights(fu):
    c, v = g(fu["viewer"], "/dashboard/company-insights/insights_v1")
    print(c, v)
    assert c == 403 and v["detail"].startswith("Company Insights needs company-wide access")
    assert g(fu["owner"], "/dashboard/company-insights/insights_v1")[0] == 200


# Real stock status (frozen, narrowed)
def test_real_stock_status(fu):
    c, v = g(fu["viewer"], "/wp-reports/real-stock-status", only_positive="true")
    c2, o = g(fu["owner"], "/wp-reports/real-stock-status", only_positive="true")
    print("viewer", v.get("total_items"), v.get("total_stock_value"), "owner", o.get("total_items"), o.get("total_stock_value"))
    print("owner sites", {s["site"] for card in o.get("item_cards", []) for s in card.get("sites_qty", [])})
    assert c == 200 and v["total_items"] == 0
    assert o["total_items"] == 2 and o["total_stock_value"] == 150000
    assert g(fu["viewer"], "/wp-reports/real-stock-status", site_ids=SITE_B)[0] == 403
    assert g(fu["owner"], "/wp-reports/real-stock-status", site_ids=SITE_B)[0] == 200


# Expense category options
def test_expense_categories(fu):
    _, v = g(fu["viewer"], "/detailed-reports/filter-options/expense-categories")
    _, o = g(fu["owner"], "/detailed-reports/filter-options/expense-categories")
    print(v, o)
    assert v["categories"] == []
    assert o["categories"] == ["T1 Iron"]


# Site transfer KPI
def test_site_transfer_kpi(fu):
    _, v = g(fu["viewer"], "/site-transfer-kpi/1-summary")
    _, o = g(fu["owner"], "/site-transfer-kpi/1-summary")
    assert v["tiles"]["total_transfers"] == 0 and o["tiles"]["total_transfers"] == 2
    _, vu = g(fu["viewer"], "/site-transfer-kpi/8-stock-utilization")
    _, ou = g(fu["owner"], "/site-transfer-kpi/8-stock-utilization")
    print(json.dumps(vu)[:400], json.dumps(ou)[:400])
    def analyzed(d):
        return d.get("sites_analyzed", (d.get("tiles") or {}).get("sites_analyzed"))
    assert analyzed(vu) == 0 and analyzed(ou) == 2
    # all other KPI tabs load for viewer
    for n in range(1, 13):
        r = fu["viewer"].get(f"{API}/site-transfer-kpi/{n}-x", timeout=60)
        print("kpi", n, r.status_code)


# Source bank book JO2026
def test_bank_book_jo():
    sup, own = login_session("JO2026", "9000000204"), login_session("JO2026", "9000000201")
    bank = g(own, "/source-reports/bank-book/options")[1]["banks"][0]["id"]
    q = {"bank_account_id": bank, "from_date": "2026-01-01", "to_date": "2026-12-05"}
    c, m = g(sup, "/source-reports/bank-book", **q)
    c2, o = g(own, "/source-reports/bank-book", **q)
    print(m.get("scope"), m["sections"]["summary"], "|", o.get("scope"), o["sections"]["summary"])
    assert c == 200 and c2 == 200
    assert m["scope"].startswith("Your sites' bank entries, no company opening")
    assert m["sections"]["summary"]["opening_balance"] == 0
    assert o["scope"].startswith("Company bank cash, not site allocated")
    assert o["sections"]["summary"].get("closing_balance") == 639100
    for s in (sup, own):
        assert g(s, "/owner-app/v1/check/bank-book")[1]["ok"] is True


# PR1212 writes (throwaway)
def test_pr1212_cross_site_writes():
    st = json.load(open("/app/test_reports/p12_probe_company.json"))
    p, b, a = login_session(st["code"], st["person_phone"]), st["site_b"], st["site_a"]
    res = {
        "put_site": p.put(f"{API}/sites/{b}", json={"project_id": "x", "name": "P12 must not change", "code": "NOPE"}, timeout=60),
        "cc_post": p.post(f"{API}/masters/cost-centers", json={"name": "TEST_P12 CC", "code": "TP12CC", "site_id": b}, timeout=60),
        "recv_post": p.post(f"{API}/outstanding/receivable-entries", json={"site_id": b, "expected_amount": 1}, timeout=60),
        "cascade": p.post(f"{API}/work-programme/sites/{b}/cascade-check", timeout=60),
        "alerts": p.post(f"{API}/work-programme/sites/{b}/run-alerts", timeout=60),
        "cc_get": p.get(f"{API}/masters/cost-centers", params={"site_id": b}, timeout=60),
    }
    for k, r in res.items():
        print(k, r.status_code, r.text[:160])
    assert all(r.status_code == 403 for r in res.values())
    # own-site cascade works (positive control)
    r = p.post(f"{API}/work-programme/sites/{a}/cascade-check", timeout=60)
    print("own cascade", r.status_code, r.text[:160])
    assert r.status_code != 403
    cc = p.get(f"{API}/masters/cost-centers", timeout=60).json()["cost_centers"]
    print("own cc", [(c.get("name"), c.get("site_id")) for c in cc])
    assert all(c.get("site_id") in (None, "", a) for c in cc)

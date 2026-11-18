"""Batch 13 T1: post-settlement money tie (E) + receipts summary (F) + position. Read-only."""
import sys
import pytest
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL

RID = "0403fe47-dc29-4617-a202-dedb33af72c8"
BANK = "02c9c65d-6f76-4214-ac41-c1d882ee11bd"
SITE_A = "784cea58-f95f-4a1a-9ecb-b02c01269803"
Q21 = f"{BASE_URL}/api/simple-reports/company/detailed-analysis"


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


def q21(s, df, dt, site=None, view="report"):
    p = {"date_from": df, "date_to": dt, "include_office": "true"}
    if view:
        p["view"] = view
    if site:
        p["site_ids"] = site
    r = s.get(Q21, params=p)
    assert r.status_code == 200, r.text
    return r.json()


def line(d, name):
    return next(x for x in d["sections"]["bridge"] if x["line"] == name)


# Receipt position after B-D
def test_position_after_steps(owner):
    p = owner.get(f"{BASE_URL}/api/govt-receipts/{RID}/position").json()
    assert p["cash_received"] == 28500.0
    assert p["revenue_recognized"] == 29200.0
    assert p["expense_recognized"] == 700.0
    assert p["balances"]["retention"] == 1000.0 and p["balances"]["tds"] == 400.0
    assert p["refund_pending"]["other"] == 0.0
    cash_events = [e for e in p["events"] if e["cash_amount"]]
    assert all(e["bank_account_id"] == BANK for e in cash_events), [(e["reference"], e.get("bank_account_id")) for e in cash_events]


def test_one_day_tie(owner):
    d = q21(owner, "2026-11-18", "2026-11-18")
    s = d["sections"]["summary"]
    assert s["difference"] == 0 and s["differing_lines"] == 0, s
    g = line(d, "Govt income")
    assert g["insights"] == g["source"] == 700.0, g


def test_fy_govt_income(owner):
    d = q21(owner, "2026-04-01", "2026-11-18")
    g = line(d, "Govt income")
    assert g["insights"] == g["source"] == 30200.0, g


@pytest.mark.parametrize("df,dt,site", [("2026-04-01", "2026-11-18", None), ("2026-10-01", "2026-10-31", None),
                                         ("2026-11-01", "2026-11-18", None), ("2026-04-01", "2026-11-18", SITE_A)])
def test_net_profit_tie(owner, df, dt, site):
    s = q21(owner, df, dt, site)["sections"]["summary"]
    assert s["insights_net_profit"] == s["source_net_profit"], s
    assert s["differing_lines"] == 0, s


# Company Insights endpoint (no view) shows the same net profit as Q21 insights_net_profit
def test_insights_endpoint_matches_q21(owner):
    rep = q21(owner, "2026-04-01", "2026-11-18")["sections"]["summary"]
    ins = q21(owner, "2026-04-01", "2026-11-18", view=None)
    assert ins["profit_components"]["net_profit"] == rep["insights_net_profit"]


def test_receipts_summary_retention(owner):
    r = owner.get(f"{BASE_URL}/api/govt-receipts-summary")
    assert r.status_code == 200
    s = r.json()["summary"]
    assert "retention_held" in s and "retention_received" in s
    assert s["retention_received"] == 600.0, s

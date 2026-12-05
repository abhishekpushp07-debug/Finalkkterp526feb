"""Phase 12 (Deep API Audit): a site-limited person's API answers carry only his own sites (iter410).
Found by the site twin (tests/tools/p12_site_twin.py): recent activity, outstanding payables / receivables, company insights,
Real Stock Status (frozen: input narrowed in access_control/site_narrow.py), expense-category options, site-transfer KPIs,
source Bank Book. The Owner's answers stay company-wide."""
import os
import sys

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session

load_dotenv("/app/backend/.env")
API = f"{BASE_URL}/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
FU = db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1})
pytestmark = pytest.mark.skipif(not FU, reason="FU1750 preview company is not here")


@pytest.fixture(scope="module")
def fu():
    viewer = login_session("FU1750", "9017532602")
    me = db.users.find_one({"company_id": FU["id"], "phone": "9017532602"}, {"_id": 0, "assigned_site_ids": 1})
    other = db.sites.find_one({"company_id": FU["id"], "id": {"$nin": me["assigned_site_ids"]}}, {"_id": 0, "id": 1, "name": 1})
    return {"viewer": viewer, "owner": login_session("FU1750", "9017532522"), "mine": me["assigned_site_ids"], "other": other}


def get(session, path, **params):
    r = session.get(API + path, params=params, timeout=120)
    return r.status_code, r.json()


def test_recent_activity_only_own_sites(fu):
    code, data = get(fu["viewer"], "/dashboard/recent-activity")
    assert code == 200
    for row in data["activities"]:
        coll = {"challan": "challans", "bill": "bills", "payment": "payments"}[row["type"]]
        doc = db[coll].find_one({"id": row["id"]}, {"_id": 0, "site_id": 1})
        assert doc["site_id"] in fu["mine"], row
    code, owner = get(fu["owner"], "/dashboard/recent-activity")
    assert code == 200 and len(owner["activities"]) >= len(data["activities"])


def test_outstanding_payables_and_receivables_scoped(fu):
    _, mine = get(fu["viewer"], "/outstanding/payables")
    _, company = get(fu["owner"], "/outstanding/payables")
    assert all(fu["other"]["name"] not in row["sites"] for row in mine["data"])
    assert mine["summary"]["total_pending"] <= company["summary"]["total_pending"]
    assert get(fu["viewer"], "/outstanding/payables", site_ids=fu["other"]["id"])[0] == 403
    assert get(fu["viewer"], "/outstanding/receivables", site_ids=fu["other"]["id"])[0] == 403
    assert get(fu["viewer"], "/outstanding/receivable-entries", site_id=fu["other"]["id"])[0] == 403


def test_company_insights_is_company_wide_only(fu):
    code, data = get(fu["viewer"], "/dashboard/company-insights/insights_v1")
    assert code == 403 and "company-wide" in data["detail"]
    assert get(fu["owner"], "/dashboard/company-insights/insights_v1")[0] == 200


def test_real_stock_status_narrowed_to_own_sites(fu):
    names = {s["name"] for s in db.sites.find({"company_id": FU["id"], "id": {"$nin": fu["mine"]}}, {"_id": 0, "name": 1})}
    code, data = get(fu["viewer"], "/wp-reports/real-stock-status", only_positive="true")
    assert code == 200
    shown = {s["site"] for card in data.get("item_cards", []) for s in card.get("sites_qty", [])}
    assert not shown & names, shown
    assert get(fu["viewer"], "/wp-reports/real-stock-status", site_ids=fu["other"]["id"])[0] == 403
    code, company = get(fu["owner"], "/wp-reports/real-stock-status", only_positive="true")
    assert code == 200 and company["total_items"] >= data["total_items"]


def test_expense_category_options_scoped(fu):
    _, mine = get(fu["viewer"], "/detailed-reports/filter-options/expense-categories")
    own = set(db.expenses.distinct("category", {"company_id": FU["id"], "site_id": {"$in": fu["mine"]}}))
    assert set(mine["categories"]) <= own
    _, company = get(fu["owner"], "/detailed-reports/filter-options/expense-categories")
    assert set(mine["categories"]) <= set(company["categories"])


def test_site_transfer_kpis_only_transfers_touching_own_sites(fu):
    touching = db.site_transfers_v2.count_documents({"company_id": FU["id"], "checked_status": {"$ne": "rejected"},
                                                     "$or": [{"source_site_id": {"$in": fu["mine"]}}, {"destination_site_id": {"$in": fu["mine"]}}]})
    _, mine = get(fu["viewer"], "/site-transfer-kpi/1-summary")
    _, company = get(fu["owner"], "/site-transfer-kpi/1-summary")
    assert mine["tiles"]["total_transfers"] == touching
    assert company["tiles"]["total_transfers"] >= touching
    _, util = get(fu["viewer"], "/site-transfer-kpi/8-stock-utilization")
    assert all(row["source_site"] not in {fu["other"]["name"]} for row in util["data"])


def test_source_bank_book_site_view_for_site_limited_person():
    if not db.companies.find_one({"code": "JO2026"}):
        pytest.skip("JO2026 preview company is not here")
    person, owner = login_session("JO2026", "9000000204"), login_session("JO2026", "9000000201")
    bank = get(owner, "/source-reports/bank-book/options")[1]["banks"][0]["id"]
    q = {"bank_account_id": bank, "from_date": "2026-01-01", "to_date": "2026-12-05"}
    code, mine = get(person, "/source-reports/bank-book", **q)
    _, company = get(owner, "/source-reports/bank-book", **q)
    assert code == 200 and mine["scope"].startswith("Your sites") and company["scope"].startswith("Company bank cash")
    assert mine["sections"]["summary"]["opening_balance"] == 0
    for session in (person, owner):
        check = get(session, "/owner-app/v1/check/bank-book")[1]
        assert check["ok"] is True, check


PROBE = "/app/test_reports/p12_probe_company.json"


@pytest.fixture(scope="module")
def pr():
    import json
    from pathlib import Path
    state = json.loads(Path(PROBE).read_text()) if os.path.exists(PROBE) else {}
    if "site_b" not in state:
        pytest.skip("throwaway PR1212 fixture not made (tests/tools/p12_site_write_probe.py fixture)")
    return {**state, "person": login_session(state["code"], state["person_phone"])}


def test_site_limited_person_cannot_write_on_another_site(pr):
    """PR1212 (throwaway): the site-A person holds every grantable right; site B stays out of his reach."""
    person, b = pr["person"], pr["site_b"]
    assert person.put(f"{API}/sites/{b}", json={"project_id": "x", "name": "P12 must not change", "code": "NOPE"}, timeout=60).status_code == 403
    assert person.post(f"{API}/masters/cost-centers", json={"name": "P12 CC", "code": "P12CC", "site_id": b}, timeout=60).status_code == 403
    assert person.post(f"{API}/outstanding/receivable-entries", json={"site_id": b, "expected_amount": 1}, timeout=60).status_code == 403
    assert person.post(f"{API}/outstanding/receivable-entries", json={"site_id": None, "expected_amount": 1}, timeout=60).status_code == 403
    for action in ("cascade-check", "run-alerts"):
        assert person.post(f"{API}/work-programme/sites/{b}/{action}", timeout=60).status_code == 403
    assert person.get(f"{API}/masters/cost-centers", params={"site_id": b}, timeout=60).status_code == 403
    own = person.get(f"{API}/masters/cost-centers", timeout=60).json()["cost_centers"]
    assert all(c.get("site_id") in (None, "", pr["site_a"]) for c in own)

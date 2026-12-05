# Lean Audit Phase 1 regression (READ-ONLY): Profit-by-site rejected receipt + Audit Trail site scope
import os, re, sys
import pytest
from pymongo import MongoClient
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import login_session

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def site_person():
    return login_session("PR1212", "9313112121")


# FIX 1: all-sites profit leaves out final Rejected govt receipt REC00026
def test_site_profit_s1_gross_excludes_rejected(owner):
    r = owner.get(f"{BASE_URL}/api/reports/site-profit", params={"from_date": "2026-11-29", "to_date": "2026-11-29"}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    rows = data.get("sites") or data.get("data") or data
    if isinstance(rows, dict):
        rows = rows.get("sites", [])
    s1 = [s for s in rows if (s.get("site_name") or s.get("name")) == "S1 Site"]
    assert s1, f"S1 Site not in response keys={list(data)[:10] if isinstance(data, dict) else ''}"
    assert float(s1[0]["gross_receipts"]) == 8200.0, s1[0]


# FIX 3: owner sees whole company audit logs
def test_audit_logs_owner_whole_company(owner):
    cid = mdb.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})["id"]
    r = owner.get(f"{BASE_URL}/api/audit-logs", params={"limit": 0}, timeout=60)
    assert r.status_code == 200
    db_total = mdb.audit_logs.count_documents({"company_id": cid})
    assert abs(r.json()["total"] - db_total) <= 5, (r.json()["total"], db_total)  # other runs may write meanwhile


# FIX 3: site-limited person sees only his sites' rows or his own actions
def test_audit_logs_site_person_scoped(site_person):
    me = site_person.get(f"{BASE_URL}/api/auth/me", timeout=60).json()
    u = me.get("user") or me
    user = mdb.users.find_one({"id": u["id"]}, {"_id": 0})
    allowed = set(user.get("assigned_site_ids") or [])
    assert allowed
    r = site_person.get(f"{BASE_URL}/api/audit-logs", params={"limit": 500}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    company_total = mdb.audit_logs.count_documents({"company_id": user["company_id"]})
    print("site person total", data["total"], "company", company_total)
    assert 0 < data["total"] < company_total
    for row in data["logs"]:
        assert row.get("site_id") in allowed or row.get("user_id") == user["id"], row.get("entity_type")
    # paging page 2 also scoped
    r2 = site_person.get(f"{BASE_URL}/api/audit-logs", params={"limit": 20, "page": 2}, timeout=60)
    assert r2.status_code == 200
    for row in r2.json()["logs"]:
        assert row.get("site_id") in allowed or row.get("user_id") == user["id"]


# FIX 3: filters can not widen the scope ($or kept when user_id/entity filters are passed)
def test_audit_logs_site_person_filter_cannot_widen(site_person):
    me = site_person.get(f"{BASE_URL}/api/auth/me", timeout=60).json()
    u = me.get("user") or me
    user = mdb.users.find_one({"id": u["id"]}, {"_id": 0})
    allowed = set(user.get("assigned_site_ids") or [])
    other = mdb.audit_logs.find_one({"company_id": user["company_id"], "user_id": {"$ne": user["id"]},
                                     "site_id": {"$nin": list(allowed)}, "entity_id": {"$exists": True}}, {"_id": 0, "user_id": 1, "entity_id": 1})
    if not other:
        pytest.skip("no other-site row to probe")
    for params in ({"user_id": other["user_id"]}, {"entity_id": other["entity_id"]}):
        r = site_person.get(f"{BASE_URL}/api/audit-logs", params={**params, "limit": 500}, timeout=60)
        assert r.status_code == 200
        for row in r.json()["logs"]:
            assert row.get("site_id") in allowed or row.get("user_id") == user["id"]

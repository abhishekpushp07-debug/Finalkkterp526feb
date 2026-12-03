"""Client Portal Phase 1 (owner plan 2026-12-03), preview FU1750. A TEST client gets Full175 Site B (it has a transfer with
Full175 Office, an outside site) and reads it through its own door. Run from /app/backend: python -m pytest tests/test_client_portal_p1.py -q"""
import os
import re
import sys
from datetime import UTC, datetime, timedelta

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
CP = f"{API}/client-portal"
SITE_A, SITE_B, OFFICE = "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7", "043c81f8-38ac-4a8a-b99a-c4312b2f4244"
NAME = "TEST CP Pytest Infra Pvt Ltd"
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
READY = ["current-status", "site-cost", "cash-day-book", "subcontract.report", "subcontract.cards"]


def j(r, code=200):
    assert r.status_code == code, (r.status_code, r.text[:300])
    return r.json()


def texts(node, out=None):
    out = [] if out is None else out
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, list):
        for x in node:
            texts(x, out)
    elif isinstance(node, dict):
        for v in node.values():
            texts(v, out)
    return out


def client_session(key, staff="Desk Test"):
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": staff}))["url"]
    code = url.split("c=")[1]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": code}))["token"]
    return s, code


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def setup(owner):
    rows = j(owner.get(f"{CP}/clients"))["clients"]
    found = next((c for c in rows if c["name"] == NAME), None)
    cid = found["id"] if found else j(owner.post(f"{CP}/clients", json={"name": NAME, "portal_name": "Pytest Infra"}))["client"]["id"]
    before = {s: (DB.sites.find_one({"id": s}) or {}).get("client_company_id") for s in (SITE_A, SITE_B)}   # put back at the end
    for site in (SITE_A, SITE_B):   # another TEST client may hold them from a probe
        j(owner.put(f"{CP}/tag/site/{site}", json={"client_id": None}))
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": cid}))
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": "https://booking.example.com"}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{cid}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{cid}/keys/rotate"))["key"]
    yield {"cid": cid, "key": key}
    j(owner.post(f"{CP}/admin/clients/{cid}/keys/revoke"))
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": None}))
    j(owner.delete(f"{CP}/clients/{cid}"))
    for site, was in before.items():
        if was and DB.client_companies.find_one({"id": was, "deleted": {"$ne": True}}):
            j(owner.put(f"{CP}/tag/site/{site}", json={"client_id": was}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))


def test_master_delete_blocked_while_tagged(owner):
    made = j(owner.post(f"{CP}/clients", json={"name": "TEST CP Delete Probe", "contact_phone": "98765 43210"}))["client"]
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": made["id"]}))
    assert owner.delete(f"{CP}/clients/{made['id']}").status_code == 409
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": None}))
    j(owner.delete(f"{CP}/clients/{made['id']}"))
    assert made["id"] not in [c["id"] for c in j(owner.get(f"{CP}/clients"))["clients"]]
    assert DB.client_companies.find_one({"id": made["id"]})["deleted"] is True   # soft: History keeps it


def test_one_time_link_and_page_frame(setup):
    s, code = client_session(setup["key"])
    assert requests.post(f"{CP}/v1/session", json={"code": code}).status_code == 401
    me = j(s.get(f"{CP}/v1/me"))
    assert [x["id"] for x in me["sites"]] == [SITE_B] and me["read_only"] and me["staff_name"] == "Desk Test"
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": setup["key"]}, json={}))["url"]
    page = requests.get(url)
    assert page.status_code == 200 and "frame-ancestors 'self' https://booking.example.com" in page.headers["content-security-policy"]
    DB.client_portal_codes.update_one({"hash": __import__("hashlib").sha256(url.split("c=")[1].encode()).hexdigest()},
                                      {"$set": {"expires_at": datetime.now(UTC) - timedelta(seconds=1)}})
    assert requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}).status_code == 401
    assert requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": "spk_wrong"}, json={}).status_code == 401


def test_client_never_reaches_staff_doors(setup):
    s, _ = client_session(setup["key"])
    for path in ("/sites", "/parties", "/client-portal/clients", "/client-portal/admin/overview", "/owner-app/v1/reports/current-status",
                 "/dashboard/company-report/current_status_v1"):
        assert s.get(f"{API}{path}").status_code in (401, 403), path
    assert s.post(f"{API}/sites", json={"name": "x", "code": "x"}).status_code in (401, 403)
    assert s.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": None}).status_code in (401, 403)
    assert s.get(f"{CP}/v1/reports/current-status", params={"sites": SITE_A}).status_code == 403
    assert s.get(f"{CP}/v1/reports/bank-book").status_code == 404
    assert not DB.users.find_one({"id": f"client:{setup['cid']}"})


def test_reports_only_client_sites_and_no_inside_names(setup):
    s, _ = client_session(setup["key"])
    staff = [u["name"] for u in DB.users.find({"company_id": DB.sites.find_one({"id": SITE_B})["company_id"]}, {"name": 1})]
    outside = re.compile(r"Full175 Site A|\bOFFICE\b")
    for rid in ["current-status", "current-status.entries", "site-cost", "cash-day-book", "cash-day-book.site", "subcontract.report", "subcontract.cards"]:
        q = {"site": SITE_B} if rid in ("site-cost", "subcontract.cards") else {}
        body = j(s.get(f"{CP}/v1/reports/{rid}", params=q))
        words = texts(body)
        assert not [w for w in words if outside.search(w)], rid
        assert not [w for w in words for n in staff if n and len(n) > 3 and n.lower() in w.lower()], rid
        assert not [w for w in words if re.search(r"(?<!\d)[6-9]\d{9}(?!\d)", w)], rid
    tr = j(s.get(f"{CP}/v1/reports/current-status.entries", params={"field": "transfer_kharcha", "site": SITE_B}))
    assert "Full175 Office" in texts(tr)   # the one outside name a client sees: the other side of its own site's transfer
    assert tr["blocks"][0]["value"] == 4800.0


def test_staff_numbers_same_with_or_without_tag(owner, setup):
    viewer = login_session("FU1750", "9017532603")
    q = {"site_id": "all", "from_date": "2026-04-01", "to_date": "2026-12-31"}
    r1 = viewer.get(f"{API}/dashboard/company-report/current_status_v1", params=q)
    if r1.status_code == 403:
        pytest.skip("viewer B cannot read Current Status")
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": None}))
    r2 = viewer.get(f"{API}/dashboard/company-report/current_status_v1", params=q)
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": setup["cid"]}))
    assert r1.json()["company_totals"] == r2.json()["company_totals"]


def test_downloads(owner, setup):
    s, _ = client_session(setup["key"])
    x = s.get(f"{CP}/v1/reports/current-status/download/xlsx")
    p = s.get(f"{CP}/v1/reports/current-status/download/pdf")
    assert x.status_code == 200 and x.content[:2] == b"PK" and p.status_code == 200 and p.content[:4] == b"%PDF"
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": READY, "downloads": False, "website": "https://booking.example.com"}))
    s2, _ = client_session(setup["key"])
    assert s2.get(f"{CP}/v1/reports/current-status/download/xlsx").status_code == 403
    assert not j(s2.get(f"{CP}/v1/me"))["downloads"]
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": "https://booking.example.com"}))


def test_off_switches_close_an_open_page(owner, setup):
    s, _ = client_session(setup["key"])
    j(s.get(f"{CP}/v1/me"))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))
    assert s.get(f"{CP}/v1/me").status_code == 403
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": False, "reports": READY, "downloads": True, "website": "https://booking.example.com"}))
    assert s.get(f"{CP}/v1/me").status_code == 403
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": "https://booking.example.com"}))
    j(owner.put(f"{CP}/clients/{setup['cid']}", json={"name": NAME, "portal_name": "Pytest Infra", "status": "inactive"}))
    assert s.get(f"{CP}/v1/me").status_code == 403
    j(owner.put(f"{CP}/clients/{setup['cid']}", json={"name": NAME, "portal_name": "Pytest Infra", "status": "active"}))
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": None}))
    assert s.get(f"{CP}/v1/me").status_code == 403   # no site left: nothing to show
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": setup["cid"]}))
    assert s.get(f"{CP}/v1/me").status_code == 200


def test_pace_idle_and_paused(owner, setup):
    s, _ = client_session(setup["key"])
    sid = j(s.get(f"{CP}/v1/me")) and DB.client_portal_sessions.find_one({"client_id": setup["cid"], "status": "open"}, sort=[("created_at", -1)])["id"]
    now = datetime.now(UTC)
    DB.client_portal_log.insert_many([{"id": f"pace-{i}", "client_id": setup["cid"], "kind": "report", "at": now, "test": True} for i in range(60)])
    try:
        assert s.get(f"{CP}/v1/reports/site-cost", params={"site": SITE_B}).status_code == 429
    finally:
        DB.client_portal_log.delete_many({"client_id": setup["cid"], "test": True})
    DB.client_companies.update_one({"id": setup["cid"]}, {"$set": {"portal.paused.site-cost": {"at": now, "why": "pytest", "report": "site-cost"}}})
    assert s.get(f"{CP}/v1/reports/site-cost", params={"site": SITE_B}).status_code == 423
    j(owner.post(f"{CP}/admin/clients/{setup['cid']}/resume/site-cost"))
    assert s.get(f"{CP}/v1/reports/site-cost", params={"site": SITE_B}).status_code == 200
    DB.client_portal_sessions.update_one({"id": sid}, {"$set": {"last_seen": now - timedelta(minutes=61)}})
    assert s.get(f"{CP}/v1/me").status_code == 401


def test_check_and_history_never_hold_a_key(owner, setup):
    check = j(owner.post(f"{CP}/admin/clients/{setup['cid']}/check", timeout=110))["check"]
    assert check["ok"], [r for r in check["reports"] if not r["ok"]]
    assert DB.audit_logs.find_one({"module_name": "client_portal", "record_id": setup["cid"], "audit_version": 2})
    assert not DB.audit_logs.find_one({"$text": {"$search": setup["key"]}}) if "text" in str(DB.audit_logs.index_information()) else True
    assert not list(DB.audit_logs.find({"record_id": setup["cid"], "new_values.key": setup["key"]}))


def test_non_boss_refused(setup):
    staff = login_session("FU1750", "9017532604")
    assert staff.post(f"{CP}/clients", json={"name": "TEST CP No"}).status_code == 403
    assert staff.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": setup["cid"]}).status_code == 403
    assert staff.get(f"{CP}/admin/overview").status_code == 403
    names = j(staff.get(f"{CP}/clients"))["clients"]
    assert names and "contact_phone" not in names[0]


def test_rotate_then_revoke(owner, setup):
    new = j(owner.post(f"{CP}/admin/clients/{setup['cid']}/keys/rotate"))
    old_row = DB.client_portal_keys.find_one({"client_id": setup["cid"], "prefix": setup["key"][:10]})
    assert abs((old_row["expires_at"].replace(tzinfo=UTC) - datetime.now(UTC)) - timedelta(hours=24)) < timedelta(minutes=2)
    old_s, _ = client_session(setup["key"])
    new_s, _ = client_session(new["key"])
    DB.client_portal_keys.update_one({"_id": old_row["_id"]}, {"$set": {"expires_at": datetime.now(UTC) - timedelta(seconds=1)}})
    assert old_s.get(f"{CP}/v1/me").status_code == 403   # a page opened with the old key ends with that key
    assert new_s.get(f"{CP}/v1/me").status_code == 200
    j(owner.post(f"{CP}/admin/clients/{setup['cid']}/keys/revoke"))
    for s in (old_s, new_s):
        assert s.get(f"{CP}/v1/me").status_code in (401, 403)
    assert requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": new["key"]}, json={}).status_code == 401

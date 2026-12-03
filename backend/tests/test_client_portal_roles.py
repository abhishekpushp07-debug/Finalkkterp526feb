"""Client Portal role-wise reports (owner rule 2026-12-03): the client's own website sends each person's role and report ids when it asks
for the open link; SitePe shows only those, and only the ones the Owner ticked. No list = every ticked report. Preview FU1750, Full175 Office.
Run from /app/backend: python -m pytest tests/test_client_portal_roles.py -q"""
import io
import json
import os
import sys
import time
import zipfile

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session

CP = f"{BASE_URL}/api/client-portal"
OFFICE = "043c81f8-38ac-4a8a-b99a-c4312b2f4244"
NAME = "TEST CP Roles Realty"
TICKS = ["current-status", "site-cost", "real-stock-status", "work-programme"]
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def j(r, code=200):
    assert r.status_code == code, (r.status_code, r.text[:300])
    return r.json()


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def setup(owner):
    found = next((c for c in j(owner.get(f"{CP}/clients"))["clients"] if c["name"] == NAME), None)
    cid = found["id"] if found else j(owner.post(f"{CP}/clients", json={"name": NAME}))["client"]["id"]
    was = DB.sites.find_one({"id": OFFICE}).get("client_company_id")
    switch_was = bool((DB.client_portal.find_one({"_id": DB.sites.find_one({"id": OFFICE})["company_id"]}) or {}).get("enabled"))
    j(owner.put(f"{CP}/tag/site/{OFFICE}", json={"client_id": cid}))
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{cid}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{cid}/keys/rotate"))["key"]
    yield {"cid": cid, "key": key}
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": False, "email": "", "sites": []}))
    j(owner.post(f"{CP}/admin/clients/{cid}/keys/revoke"))
    j(owner.put(f"{CP}/tag/site/{OFFICE}", json={"client_id": None}))
    j(owner.delete(f"{CP}/clients/{cid}"))
    if was and DB.client_companies.find_one({"id": was, "deleted": {"$ne": True}}):
        j(owner.put(f"{CP}/tag/site/{OFFICE}", json={"client_id": was}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": switch_was}))


def person(key, **body):
    """What the client's website server does for one signed-in person; returns that person's portal session."""
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json=body))["url"]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    return s


def menu(s):
    return {r["id"] for g in j(s.get(f"{CP}/v1/me"))["groups"] for r in g["reports"] if not r["level_of"]}   # the reports, not the pages inside


def test_catalog_for_the_website_admin(setup):
    assert requests.get(f"{CP}/v1/reports-catalog", headers={"X-SitePe-Key": "spk_wrong"}).status_code == 401
    got = j(requests.get(f"{CP}/v1/reports-catalog", headers={"X-SitePe-Key": setup["key"]}))
    assert len(got["reports"]) == 15 and got["reports"][-1]["id"] == "universal-book" and got["portal_on"] is True and got["client"]
    assert {r["id"] for r in got["reports"] if r["on"]} == set(TICKS)
    assert set(got["role_examples"]) == {"Director", "Super Admin", "Accountant", "Project Manager"}
    assert "value" not in json.dumps(got).lower() or all("value" not in r for r in got["reports"])   # names only, no figures


def test_a_role_sees_only_its_reports(setup):
    s = person(setup["key"], staff_name="Ravi", role="Project Manager", reports=["real-stock-status", "work-programme"])
    me = j(s.get(f"{CP}/v1/me"))
    assert me["role"] == "Project Manager" and menu(s) == {"real-stock-status", "work-programme"}
    assert s.get(f"{CP}/v1/reports/real-stock-status").status_code == 200
    assert s.get(f"{CP}/v1/reports/current-status").status_code == 404 and s.get(f"{CP}/v1/reports/site-cost").status_code == 404
    assert s.get(f"{CP}/v1/reports/site-cost/download/pdf").status_code == 404


def test_no_list_means_every_ticked_report(setup):
    assert menu(person(setup["key"], staff_name="Director Sahab", role="Director")) >= set(TICKS)


def test_wrong_lists_are_refused(setup):
    key = setup["key"]
    bad = lambda body: requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json=body)
    assert bad({"reports": "current-status"}).status_code == 400
    assert bad({"reports": ["no-such-report"]}).json()["detail"].startswith("Yeh report ID SitePe me nahi")
    assert bad({"reports": ["total-party-dues"]}).status_code == 403   # a real report the Owner did not tick for this client
    assert menu(person(key, reports=["total-party-dues", "site-cost"])) == {"site-cost"}   # only the ticked part


def test_owner_untick_wins_over_the_role(owner, setup):
    s = person(setup["key"], role="Accountant", reports=["current-status", "site-cost"])
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": ["current-status", "real-stock-status", "work-programme"],
                                                                  "downloads": True, "website": "billpe.com"}))
    assert menu(s) == {"current-status"}
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}))


def test_role_is_in_the_access_log(owner, setup):
    rows = j(owner.get(f"{CP}/admin/clients/{setup['cid']}/log"))["log"]
    assert any(r.get("kind") == "open" and r.get("role") == "Project Manager" and r.get("staff_name") == "Ravi" for r in rows)


def test_pack_only_for_a_person_with_all_its_reports(owner, setup):
    cid, key = setup["cid"], setup["key"]
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": True, "email": "delivered@resend.dev", "sites": []}))
    j(owner.post(f"{CP}/admin/clients/{cid}/packs/make"))
    for _ in range(25):
        time.sleep(4)
        packs = j(owner.get(f"{CP}/admin/clients/{cid}/packs"))["packs"]
        if packs and packs[0]["status"] != "making" and (packs[0]["mail"] or packs[0]["status"] == "failed"):
            break
    assert packs[0]["status"] == "ready", packs[0]
    some = person(key, role="Project Manager", reports=["real-stock-status"])
    assert j(some.get(f"{CP}/v1/packs"))["packs"] == [] and some.get(f"{CP}/v1/packs/{packs[0]['id']}/pdf").status_code == 404
    everyone = person(key, role="Director")
    assert j(everyone.get(f"{CP}/v1/packs"))["packs"][0]["id"] == packs[0]["id"]


def test_guide_has_the_complete_report_setup(owner):
    z = zipfile.ZipFile(io.BytesIO(owner.get(f"{CP}/admin/guide.zip").content))
    names = z.namelist()
    assert "sitepe-client-portal/04-REPORTS.md" in names and "sitepe-client-portal/reports.json" in names
    listed = json.loads(z.read("sitepe-client-portal/reports.json"))
    assert len(listed["reports"]) == 15 and "`company-insights.site-suppliers`" in z.read("sitepe-client-portal/04-REPORTS.md").decode()
    assert '"reports"' in z.read("sitepe-client-portal/01-STEPS.md").decode()

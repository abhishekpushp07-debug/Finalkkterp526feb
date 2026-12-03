"""Client Portal Phase 3 (owner rule 2026-12-03): client logo, Real Stock Status + Work Programme, site-wise / party-wise Company
Insights, and the Monthly Client Pack (PDF in the portal + one mail with a download link). Preview FU1750: Full175 Office has stock and
a site transfer with Full175 Site B (not the client's); Full175 Site A has a Work Programme.
Run from /app/backend: python -m pytest tests/test_client_portal_p3.py -q"""
import hashlib
import io
import os
import sys
import time
from datetime import UTC, datetime, timedelta

import pytest
import requests
from dotenv import dotenv_values
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session

CP = f"{BASE_URL}/api/client-portal"
OFFICE, SITE_A, SITE_B = "043c81f8-38ac-4a8a-b99a-c4312b2f4244", "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7"
NAME = "TEST CP P3 Stock Realty"
INSIGHTS = ["company-insights.site-suppliers", "company-insights.site-parties", "company-insights.suppliers", "company-insights.parties"]
TICKS = ["real-stock-status", "work-programme", *INSIGHTS]
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
TEST_MAIL = "delivered@resend.dev"   # the mail service's own test inbox


def j(r, code=200):
    assert r.status_code == code, (r.status_code, r.text[:300])
    return r.json()


def blocks(page, kind):
    return [b for b in page["blocks"] if b and b.get("type") == kind]


def tiles(page):
    return {t["label"]: t["value"] for b in blocks(page, "tiles") for t in b["items"]}


FORM = {"Content-Type": None}   # the sign-in session sends JSON by default; a file goes as a form


def png():
    out = io.BytesIO()
    Image.new("RGB", (120, 40), (15, 118, 110)).save(out, "PNG")
    return out.getvalue()


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def setup(owner):
    found = next((c for c in j(owner.get(f"{CP}/clients"))["clients"] if c["name"] == NAME), None)
    cid = found["id"] if found else j(owner.post(f"{CP}/clients", json={"name": NAME}))["client"]["id"]
    was = {s: DB.sites.find_one({"id": s}).get("client_company_id") for s in (OFFICE, SITE_A, SITE_B)}
    switch_was = bool((DB.client_portal.find_one({"_id": DB.sites.find_one({"id": OFFICE})["company_id"]}) or {}).get("enabled"))
    for s, val in ((OFFICE, cid), (SITE_A, cid), (SITE_B, None)):
        j(owner.put(f"{CP}/tag/site/{s}", json={"client_id": val}))
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{cid}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{cid}/keys/rotate"))["key"]
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "P3 Desk"}))["url"]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    yield {"cid": cid, "s": s}
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": False, "email": "", "sites": []}))
    j(owner.post(f"{CP}/admin/clients/{cid}/keys/revoke"))
    for site in (OFFICE, SITE_A):
        j(owner.put(f"{CP}/tag/site/{site}", json={"client_id": None}))
    j(owner.delete(f"{CP}/clients/{cid}"))
    for site, old in was.items():
        if old and DB.client_companies.find_one({"id": old, "deleted": {"$ne": True}}):
            j(owner.put(f"{CP}/tag/site/{site}", json={"client_id": old}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": switch_was}))


def test_logo_set_shown_and_removed(owner, setup):
    cid, s = setup["cid"], setup["s"]
    assert s.put(f"{CP}/admin/clients/{cid}/logo", files={"file": ("x.png", png(), "image/png")}).status_code == 403   # a client never changes it
    got = j(owner.put(f"{CP}/admin/clients/{cid}/logo", files={"file": ("logo.png", png(), "image/png")}, headers=FORM))
    assert got["logo"]["width"] == 120 and got["logo"]["height"] == 40
    assert j(s.get(f"{CP}/v1/me"))["logo"] is True
    shown = s.get(f"{CP}/v1/logo")
    assert shown.status_code == 200 and shown.headers["content-type"] == "image/png" and shown.content[:4] == b"\x89PNG"
    assert j(owner.put(f"{CP}/admin/clients/{cid}/logo", files={"file": ("bad.png", b"not a picture", "image/png")}, headers=FORM), 400)
    j(owner.delete(f"{CP}/admin/clients/{cid}/logo"))
    assert j(s.get(f"{CP}/v1/me"))["logo"] is False and s.get(f"{CP}/v1/logo").status_code == 404
    j(owner.put(f"{CP}/admin/clients/{cid}/logo", files={"file": ("logo.png", png(), "image/png")}, headers=FORM))   # kept for the pack's cover


def test_menu_shows_the_new_reports_by_themselves(setup):
    me = j(setup["s"].get(f"{CP}/v1/me"))
    shown = {r["id"]: r for g in me["groups"] for r in g["reports"]}
    assert set(TICKS) <= set(shown) and all(shown[r]["level_of"] is None for r in TICKS)


def test_real_stock_status_only_the_clients_sites(setup):
    s = setup["s"]
    page = j(s.get(f"{CP}/v1/reports/real-stock-status"))
    assert tiles(page)["Stock value"] > 0 and tiles(page)["Items in stock"] >= 1
    one = j(s.get(f"{CP}/v1/reports/real-stock-status", params={"sites": OFFICE}))
    sent = next(b for b in blocks(one, "table") if b["title"].startswith("Site transfer · sent"))
    assert {r["site"] for r in sent["rows"]} == {"Full175 Site B"}   # the outside site's name only on its transfer line
    assert j(s.get(f"{CP}/v1/reports/real-stock-status", params={"sites": SITE_B}), 403)


def test_work_programme_stages_and_plan_dates(setup):
    s = setup["s"]
    page = j(s.get(f"{CP}/v1/reports/work-programme", params={"site": SITE_A}))
    stages = blocks(page, "table")[0]
    assert tiles(page)["Stages"] == len(stages["rows"]) >= 1
    assert {"plan_start", "plan_end", "planned_till", "achieved_till", "gap", "status"} <= {c["key"] for c in stages["columns"]}
    assert j(s.get(f"{CP}/v1/reports/work-programme", params={"site": SITE_B}), 403)


def test_insights_from_the_clients_sites_only(setup):
    s = setup["s"]
    for rid in INSIGHTS:
        page = j(s.get(f"{CP}/v1/reports/{rid}"))
        assert page["applied"]["period"]["from"] and page["applied"]["period"]["to"]
        rows = [r for b in blocks(page, "table") for r in b["rows"]]
        assert not {r.get("tag") for r in rows} & {"lender", "bank", "government"}, rid
        assert "Full175 Site B" not in str(page) and "Unassigned" not in str(page), rid
        link = next((r["_open"] for r in rows if r.get("_open")), None)
        if link:
            j(s.get(f"{CP}/v1/reports/{link['report']}", params=link["params"]))
    assert j(s.get(f"{CP}/v1/reports/company-insights.suppliers", params={"sites": SITE_B}), 403)
    assert j(s.get(f"{CP}/v1/reports/company-insights.parties", params={"types_out": ""}))   # the client cannot bring lenders back
    assert j(s.get(f"{CP}/v1/reports/company-insights"), 404)   # the company-wide page stays ours


def test_check_runs_clean(owner, setup):
    got = j(owner.post(f"{CP}/admin/clients/{setup['cid']}/check", timeout=110))
    bad = [(r["id"], r.get("error"), r.get("why")) for r in got["check"]["reports"] if not r["ok"]]
    assert not bad, bad


def test_pack_settings_are_checked(owner, setup):
    cid = setup["cid"]
    assert j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": True, "email": "not-an-email", "sites": []}), 400)
    assert j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": [SITE_B]}), 400)
    assert setup["s"].put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": []}).status_code == 403
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": []}))
    client = next(c for c in j(owner.get(f"{CP}/admin/overview"))["clients"] if c["id"] == cid)
    assert client["portal"]["pack"] == {"enabled": True, "email": TEST_MAIL, "sites": []}


def test_pack_made_mailed_and_downloaded(owner, setup):
    cid, s = setup["cid"], setup["s"]
    j(owner.post(f"{CP}/admin/clients/{cid}/packs/make"))
    for _ in range(30):
        time.sleep(4)
        packs = j(owner.get(f"{CP}/admin/clients/{cid}/packs"))["packs"]
        if packs and packs[0]["status"] != "making" and (packs[0]["mail"] or packs[0]["status"] == "failed"):
            break
    p = packs[0]
    assert p["status"] == "ready" and p["mail"]["status"] == "sent" and p["mail"]["to"] == TEST_MAIL, p
    assert set(p["sites"]) == {"Full175 Office", "Full175 Site A"} and "Real Stock Status" in p["reports"] and "Work Programme" in p["reports"]
    pdf = owner.get(f"{CP}/admin/clients/{cid}/packs/{p['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    mine = j(s.get(f"{CP}/v1/packs"))["packs"]
    assert mine[0]["id"] == p["id"] and "mail" not in mine[0] and "skipped" not in mine[0] and "summary" not in mine[0]
    stock = next(x for x in p["summary"] if x["title"].startswith("Real Stock Status"))   # the Owner's card: each page with its own first figures
    assert len(p["summary"]) >= len(p["reports"]) and {f["label"] for f in stock["figures"]} >= {"Stock value"}
    got = s.get(f"{CP}/v1/packs/{p['id']}/pdf")
    assert got.status_code == 200 and got.content == pdf.content
    setup["pack"] = p


def test_mail_link_rules(owner, setup):
    cid, p = setup["cid"], setup["pack"]
    token = "test-link-" + hashlib.sha256(cid.encode()).hexdigest()[:32]
    DB.client_portal_packs.update_one({"id": p["id"]}, {"$set": {"link_hash": hashlib.sha256(token.encode()).hexdigest(),
                                                                "link_until": datetime.now(UTC) + timedelta(days=1), "opens": 0}})
    assert requests.get(f"{CP}/pack/{token}").content[:5] == b"%PDF-"
    assert requests.get(f"{CP}/pack/wrong-{token}").status_code == 404
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": False, "email": TEST_MAIL, "sites": []}))
    assert requests.get(f"{CP}/pack/{token}").status_code == 403 and j(setup["s"].get(f"{CP}/v1/packs"))["packs"] == []
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": []}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))
    assert requests.get(f"{CP}/pack/{token}").status_code == 403
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    shown = {"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={**shown, "reports": [r for r in TICKS if r != "real-stock-status"]}))
    assert requests.get(f"{CP}/pack/{token}").status_code == 403 and j(setup["s"].get(f"{CP}/v1/packs"))["packs"] == []   # unticked: the old pack stops
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json=shown))
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": None}))
    assert requests.get(f"{CP}/pack/{token}").status_code == 403   # a site moved away: its data leaves with it
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": cid}))
    assert requests.get(f"{CP}/pack/{token}").content[:5] == b"%PDF-"
    DB.client_portal_packs.update_one({"id": p["id"]}, {"$set": {"link_until": datetime.now(UTC) - timedelta(minutes=1)}})
    assert requests.get(f"{CP}/pack/{token}").status_code == 404
    log = j(owner.get(f"{CP}/admin/clients/{cid}/log"))
    rows = log.get("rows") or log.get("log") or []
    assert any(r.get("staff_name") == "Email link" and r.get("kind") == "download" for r in rows)

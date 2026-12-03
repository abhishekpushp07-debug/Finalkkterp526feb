"""Client Universal Book (owner rule 2026-12-03): last month's Universal Report of only the client's sites, its own PDF and mail, and in the
portal. Chapters: Current Status + site pages, stock + item pages, Work Programme, purchases, dues, register, party pages, Definitions, Data checks.
Preview FU1750: Full175 Office + Full175 Site A for the client; Full175 Site B stays ours.
Run from /app/backend: python -m pytest tests/test_client_portal_book.py -q"""
import hashlib
import io
import os
import sys
import time
from datetime import UTC, datetime, timedelta

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient
from pypdf import PdfReader

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session

CP = f"{BASE_URL}/api/client-portal"
OFFICE, SITE_A, SITE_B = "043c81f8-38ac-4a8a-b99a-c4312b2f4244", "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7"
NAME = "TEST CP Book Realty"
TICKS = ["current-status", "real-stock-status", "work-programme", "total-party-dues"]
CHAPTERS = ["Current Status", "Site pages", "Stock status", "Stock item pages", "Work Programme", "Party-wise purchases", "Dues and advances",
            "Individuals register", "Party pages", "Definitions", "Data checks"]
MAIL = "delivered@resend.dev"   # the mail service's own test inbox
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
    was = {s: DB.sites.find_one({"id": s}).get("client_company_id") for s in (OFFICE, SITE_A, SITE_B)}
    switch_was = bool((DB.client_portal.find_one({"_id": DB.sites.find_one({"id": OFFICE})["company_id"]}) or {}).get("enabled"))
    for s, val in ((OFFICE, cid), (SITE_A, cid), (SITE_B, None)):
        j(owner.put(f"{CP}/tag/site/{s}", json={"client_id": val}))
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}))
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": False, "email": "", "sites": []}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{cid}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{cid}/keys/rotate"))["key"]
    yield {"cid": cid, "key": key}
    j(owner.put(f"{CP}/admin/clients/{cid}/book", json={"enabled": False}))
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": False, "email": "", "sites": []}))
    j(owner.post(f"{CP}/admin/clients/{cid}/keys/revoke"))
    for site in (OFFICE, SITE_A):
        j(owner.put(f"{CP}/tag/site/{site}", json={"client_id": None}))
    j(owner.delete(f"{CP}/clients/{cid}"))
    for site, old in was.items():
        if old and DB.client_companies.find_one({"id": old, "deleted": {"$ne": True}}):
            j(owner.put(f"{CP}/tag/site/{site}", json={"client_id": old}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": switch_was}))


def person(key, **body):
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json=body))["url"]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    return s


def test_book_needs_the_pack_email_and_the_owner(owner, setup):
    cid = setup["cid"]
    assert j(owner.put(f"{CP}/admin/clients/{cid}/book", json={"enabled": True}), 400)["detail"].startswith("Pehle Monthly pack")
    assert person(setup["key"]).put(f"{CP}/admin/clients/{cid}/book", json={"enabled": True}).status_code == 403
    j(owner.put(f"{CP}/admin/clients/{cid}/pack", json={"enabled": False, "email": MAIL, "sites": []}))   # the pack itself may stay Off
    j(owner.put(f"{CP}/admin/clients/{cid}/book", json={"enabled": True}))
    client = next(c for c in j(owner.get(f"{CP}/admin/overview"))["clients"] if c["id"] == cid)
    assert client["portal"]["book"] == {"enabled": True}


def test_book_made_only_from_the_clients_sites(owner, setup):
    cid = setup["cid"]
    j(owner.post(f"{CP}/admin/clients/{cid}/books/make"))
    for _ in range(40):
        time.sleep(4)
        rows = j(owner.get(f"{CP}/admin/clients/{cid}/books"))["books"]
        if rows and rows[0]["status"] != "making" and (rows[0]["mail"] or rows[0]["status"] == "failed"):
            break
    r = rows[0]
    assert r["status"] == "ready" and r["mail"]["status"] == "sent" and r["mail"]["to"] == MAIL, r
    assert r["chapters"] == CHAPTERS and r["pages"] > 5 and not r["failed"]
    assert r["checks"]["total"] and r["checks"]["passed"] == r["checks"]["total"]
    assert set(r["sites"]) == {"Full175 Office", "Full175 Site A"}
    pdf = owner.get(f"{CP}/admin/clients/{cid}/books/{r['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    text = " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf.content)).pages)
    for never in ("Full175 Site B", "Company Insights", "Budget against spend", "GSTIN", "BG Amount", "Interest Accrued", "Executive summary", "Lender", "F175 site_b_viewer"):
        assert never not in text, never
    setup["book"], setup["pdf"] = r, pdf.content


def test_client_and_role_access(owner, setup):
    key, r = setup["key"], setup["book"]
    everyone = person(key, role="Director")
    assert j(everyone.get(f"{CP}/v1/books"))["books"][0]["id"] == r["id"]
    got = everyone.get(f"{CP}/v1/books/{r['id']}/pdf")
    assert got.status_code == 200 and got.content == setup["pdf"]
    assert "mail" not in j(everyone.get(f"{CP}/v1/books"))["books"][0]
    narrow = person(key, role="Project Manager", reports=TICKS)   # every report, but the role's list does not name the book
    assert j(narrow.get(f"{CP}/v1/books"))["books"] == [] and narrow.get(f"{CP}/v1/books/{r['id']}/pdf").status_code == 404
    named = person(key, role="Accountant", reports=["real-stock-status", "universal-book"])
    assert j(named.get(f"{CP}/v1/books"))["books"][0]["id"] == r["id"]
    only_book = person(key, role="Director", reports=["universal-book"])
    assert j(only_book.get(f"{CP}/v1/books"))["books"][0]["id"] == r["id"] and not [x for g in j(only_book.get(f"{CP}/v1/me"))["groups"] for x in g["reports"]]
    rows = j(owner.get(f"{CP}/admin/clients/{setup['cid']}/books"))["books"]
    assert rows[0]["visible"] is True


def test_mail_link_rules(owner, setup):
    cid, r = setup["cid"], setup["book"]
    token = "test-book-" + hashlib.sha256(cid.encode()).hexdigest()[:32]
    DB.client_portal_books.update_one({"id": r["id"]}, {"$set": {"link_hash": hashlib.sha256(token.encode()).hexdigest(),
                                                                "link_until": datetime.now(UTC) + timedelta(days=1), "opens": 0}})
    assert requests.get(f"{CP}/book/{token}").content[:5] == b"%PDF-"
    assert requests.get(f"{CP}/book/wrong-{token}").status_code == 404
    j(owner.put(f"{CP}/admin/clients/{cid}/book", json={"enabled": False}))
    assert requests.get(f"{CP}/book/{token}").status_code == 403
    j(owner.put(f"{CP}/admin/clients/{cid}/book", json={"enabled": True}))
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": None}))
    assert requests.get(f"{CP}/book/{token}").status_code == 403   # a site moved away: its data leaves with it
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": cid}))
    assert requests.get(f"{CP}/book/{token}").status_code == 200
    rows = j(owner.get(f"{CP}/admin/clients/{cid}/log"))["log"]
    assert any(x.get("staff_name") == "Email link" and x.get("file") == "Universal Report PDF" for x in rows)

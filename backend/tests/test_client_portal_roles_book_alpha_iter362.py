"""Iteration 362: Client Portal roles (role/reports in open-link), reports catalog, pack summary card and the client Universal Book,
tested on the live TEST client 'TEST CP Alpha Infra Pvt Ltd' (FU1750). Every setting changed is put back exactly.
Run from /app/backend: python -m pytest tests/test_client_portal_roles_book_alpha_iter362.py -q -p no:xdist"""
import hashlib
import io
import json
import os
import re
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
ALPHA = "83ad063d-f503-4e9b-b814-64fb25f80647"
OFFICE, SITE_A = "043c81f8-38ac-4a8a-b99a-c4312b2f4244", "784cea58-f95f-4a1a-9ecb-b02c01269803"
CHAPTERS = ["Current Status", "Site pages", "Stock status", "Stock item pages", "Work Programme", "Party-wise purchases", "Dues and advances",
            "Individuals register", "Party pages", "Definitions", "Data checks"]
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
STATE = {}


def j(r, code=200):
    assert r.status_code == code, (r.status_code, r.text[:300])
    return r.json()


def portal_body():
    p = DB.client_companies.find_one({"id": ALPHA})["portal"]
    return {"enabled": p["enabled"], "reports": list(p["reports"]), "downloads": p["downloads"], "website": p.get("website") or ""}


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def key(owner):
    body = portal_body()
    yield j(owner.post(f"{CP}/admin/clients/{ALPHA}/keys/rotate"))["key"]
    j(owner.put(f"{CP}/admin/clients/{ALPHA}/portal", json=body))          # restore ticks exactly
    j(owner.put(f"{CP}/admin/clients/{ALPHA}/book", json={"enabled": True}))
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": ALPHA}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))


def person(key, **body):
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json=body))["url"]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    return s


def menu(s):
    return {r["id"] for g in j(s.get(f"{CP}/v1/me"))["groups"] for r in g["reports"] if not r["level_of"]}


# --- reports catalog ---
def test_catalog(key):
    assert requests.get(f"{CP}/v1/reports-catalog", headers={"X-SitePe-Key": "spk_wrong"}).status_code == 401
    assert requests.get(f"{CP}/v1/reports-catalog").status_code == 401
    got = j(requests.get(f"{CP}/v1/reports-catalog", headers={"X-SitePe-Key": key}))
    assert len(got["reports"]) == 15 and got["reports"][-1]["id"] == "universal-book"   # 14 reports + the monthly book
    for r in got["reports"]:
        assert set(r) >= {"id", "name", "group", "about", "inside", "on"}, r
    assert {r["id"] for r in got["reports"] if r["on"]} == set(portal_body()["reports"])   # the book is never "ticked" as a report
    ex = got["role_examples"]
    assert ex["Director"] == "all" and ex["Super Admin"] == "all" and isinstance(ex["Accountant"], list) and isinstance(ex["Project Manager"], list)
    assert not re.search(r"₹|\d{4,}", json.dumps(got["reports"], ensure_ascii=False)), "catalog must carry no figures"


# --- roles on open-link ---
def test_role_narrow_session(key):
    s = person(key, staff_name="TEST_Ravi", role="Project Manager", reports=["real-stock-status"])
    me = j(s.get(f"{CP}/v1/me"))
    assert me["role"] == "Project Manager"
    assert menu(s) == {"real-stock-status"}
    assert s.get(f"{CP}/v1/reports/real-stock-status").status_code == 200
    for rid in ("current-status", "work-programme", "company-insights.parties"):
        assert s.get(f"{CP}/v1/reports/{rid}").status_code == 404, rid
    assert s.get(f"{CP}/v1/reports/current-status/download/pdf").status_code == 404
    assert s.get(f"{CP}/v1/files/subcontract-statement/anything").status_code == 404
    assert j(s.get(f"{CP}/v1/packs"))["packs"] == [] and j(s.get(f"{CP}/v1/books"))["books"] == []
    STATE["narrow"] = s


def test_no_reports_means_all_ticked(key):
    s = person(key, staff_name="TEST_Dir", role="Director")
    assert menu(s) == set(portal_body()["reports"])
    STATE["everyone"] = s


def test_bad_lists(key):
    post = lambda b: requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json=b)
    assert post({"reports": "current-status"}).status_code == 400
    assert post({"reports": [1, 2]}).status_code == 400
    r = post({"reports": ["no-such-report"]})
    assert r.status_code == 400 and r.json()["detail"].startswith("Yeh report ID SitePe me nahi"), r.text
    r = post({"reports": ["site-cost"]})   # real report, not ticked for Alpha
    assert r.status_code == 403 and r.json()["detail"] == "Is person ki koi report abhi On nahi.", r.text
    assert menu(person(key, reports=["site-cost", "work-programme"])) == {"work-programme"}
    assert post({"reports": []}).status_code == 403   # empty list = nothing allowed


def test_owner_untick_hits_live_session(owner, key):
    s = person(key, role="Accountant", reports=["current-status", "work-programme"])
    body = portal_body()
    j(owner.put(f"{CP}/admin/clients/{ALPHA}/portal", json={**body, "reports": [r for r in body["reports"] if r != "work-programme"]}))
    try:
        assert menu(s) == {"current-status"}
        assert s.get(f"{CP}/v1/reports/work-programme").status_code == 404
    finally:
        j(owner.put(f"{CP}/admin/clients/{ALPHA}/portal", json=body))
    assert menu(s) == {"current-status", "work-programme"}


def test_role_in_log_and_overview(owner):
    rows = j(owner.get(f"{CP}/admin/clients/{ALPHA}/log"))["log"]
    assert any(r.get("kind") == "open" and r.get("role") == "Project Manager" and r.get("staff_name") == "TEST_Ravi" for r in rows)
    ov = next(c for c in j(owner.get(f"{CP}/admin/overview"))["clients"] if c["id"] == ALPHA)
    print("overview last_open:", ov.get("last_open"))
    assert "role" in (ov.get("last_open") or {}), ov.get("last_open")


# --- pack summary ---
def test_pack_summary_owner_only(owner):
    packs = j(owner.get(f"{CP}/admin/clients/{ALPHA}/packs"))["packs"]
    live = [p for p in packs if p["status"] == "ready" and not p.get("replaced")]
    assert live, "no live pack"
    summ = live[0]["summary"]
    assert summ and all("title" in x and isinstance(x["figures"], list) and len(x["figures"]) <= 4 for x in summ)
    assert all(set(f) == {"label", "value", "kind"} for x in summ for f in x["figures"])
    client = j(STATE["everyone"].get(f"{CP}/v1/packs"))["packs"]
    print("client packs:", [(p["id"], p["month"]) for p in client], "owner live pack:", live[0]["id"], live[0].get("reports"))
    for p in client:
        assert not {"summary", "mail", "skipped"} & set(p), p
    STATE["client_packs"] = client


# --- client Universal Book ---
def test_book_guards(owner, key):
    assert STATE["everyone"].put(f"{CP}/admin/clients/{ALPHA}/book", json={"enabled": True}).status_code == 403
    assert STATE["everyone"].get(f"{CP}/admin/clients/{ALPHA}/books").status_code == 403


def test_book_make_and_pdf(owner):
    before = {b["id"] for b in j(owner.get(f"{CP}/admin/clients/{ALPHA}/books"))["books"]}
    j(owner.post(f"{CP}/admin/clients/{ALPHA}/books/make"))
    t0 = time.time()
    for _ in range(40):
        time.sleep(4)
        rows = [b for b in j(owner.get(f"{CP}/admin/clients/{ALPHA}/books"))["books"] if b["id"] not in before]
        if rows and rows[0]["status"] != "making" and (rows[0]["mail"] or rows[0]["status"] == "failed"):
            break
    r = rows[0]
    print(f"book made in {time.time() - t0:.0f}s pages={r['pages']} checks={r['checks']} mail={r['mail']}")
    assert r["status"] == "ready", r
    assert r["chapters"] == CHAPTERS and not r["failed"]
    assert r["checks"]["total"] and r["checks"]["passed"] == r["checks"]["total"]
    assert r["mail"]["to"] == "delivered@resend.dev" and r["mail"]["status"] == "sent"
    assert set(r["sites"]) == {"Full175 Office", "Full175 Site A"}
    pdf = owner.get(f"{CP}/admin/clients/{ALPHA}/books/{r['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    text = " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf.content)).pages)
    for never in ("Full175 Site B", "Company Insights", "Budget against spend", "Executive summary", "GSTIN", "BG Amount", "Interest Accrued",
                  "Lender", "F175 site_b_viewer", "9017532"):
        assert never not in text, never
    assert not re.search(r"(?<!\d)[6-9]\d{9}(?!\d)", text.replace(",", "")), re.findall(r"(?<!\d)[6-9]\d{9}(?!\d)", text.replace(",", ""))[:3]
    print("Other staff present:", "Other staff" in text)
    STATE["book"], STATE["pdf"] = r, pdf.content


def test_old_book_replaced(owner):
    rows = j(owner.get(f"{CP}/admin/clients/{ALPHA}/books"))["books"]
    same = [b for b in rows if b["month"] == STATE["book"]["month"] and b["status"] == "ready" and b["id"] != STATE["book"]["id"]]
    assert all(b["replaced"] for b in same)


def test_client_book_access(key):
    r = STATE["book"]
    ev = STATE["everyone"]
    got = j(ev.get(f"{CP}/v1/books"))["books"]
    assert [b["id"] for b in got] == [r["id"]] and "mail" not in got[0] and "checks" not in got[0]
    pdf = ev.get(f"{CP}/v1/books/{r['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content == STATE["pdf"]
    assert STATE["narrow"].get(f"{CP}/v1/books/{r['id']}/pdf").status_code == 404
    # a role sees the book only when its own list names "universal-book"
    full = person(key, role="Accountant", reports=["current-status", "real-stock-status", "work-programme"])
    assert j(full.get(f"{CP}/v1/books"))["books"] == []
    named = person(key, role="Accountant", reports=["current-status", "universal-book"])
    assert [b["id"] for b in j(named.get(f"{CP}/v1/books"))["books"]] == [r["id"]]


def test_book_mail_link_rules(owner):
    r = STATE["book"]
    token = "test362-" + hashlib.sha256(r["id"].encode()).hexdigest()[:32]
    DB.client_portal_books.update_one({"id": r["id"]}, {"$set": {"link_hash": hashlib.sha256(token.encode()).hexdigest(),
                                                                "link_until": datetime.now(UTC) + timedelta(days=1), "opens": 0}})
    assert requests.get(f"{CP}/book/{token}").content[:5] == b"%PDF-"
    assert requests.get(f"{CP}/book/wrong-{token}").status_code == 404
    j(owner.put(f"{CP}/admin/clients/{ALPHA}/book", json={"enabled": False}))
    try:
        assert requests.get(f"{CP}/book/{token}").status_code == 403
        assert j(STATE["everyone"].get(f"{CP}/v1/books"))["books"] == []
        assert STATE["everyone"].get(f"{CP}/v1/books/{r['id']}/pdf").status_code == 404
    finally:
        j(owner.put(f"{CP}/admin/clients/{ALPHA}/book", json={"enabled": True}))
    body = portal_body()
    j(owner.put(f"{CP}/admin/clients/{ALPHA}/portal", json={**body, "enabled": False}))
    try:
        assert requests.get(f"{CP}/book/{token}").status_code == 403
    finally:
        j(owner.put(f"{CP}/admin/clients/{ALPHA}/portal", json=body))
    j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": None}))
    try:
        assert requests.get(f"{CP}/book/{token}").status_code == 403
    finally:
        j(owner.put(f"{CP}/tag/site/{SITE_A}", json={"client_id": ALPHA}))
    assert requests.get(f"{CP}/book/{token}").status_code == 200
    DB.client_portal_books.update_one({"id": r["id"]}, {"$set": {"link_until": datetime.now(UTC) - timedelta(minutes=1)}})
    assert requests.get(f"{CP}/book/{token}").status_code == 404


# --- guide zip ---
def test_guide_zip(owner):
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(owner.get(f"{CP}/admin/guide.zip").content))
    assert {"sitepe-client-portal/04-REPORTS.md", "sitepe-client-portal/reports.json"} <= set(z.namelist())
    steps = z.read("sitepe-client-portal/01-STEPS.md").decode()
    assert '"role"' in steps and '"reports"' in steps
    assert len(json.loads(z.read("sitepe-client-portal/reports.json"))["reports"]) == 15

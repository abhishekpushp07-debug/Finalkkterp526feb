"""Client Portal Phase 2 extra checks (testing agent, iteration 360) on the live ST7301 Beta client.
Party reports (Total Party Dues, Dues & Advance Book, Individual ledger): site-driven Individuals, money only from the client's site,
our-own types hidden, party/type/site gates, privacy walk over every drill link, downloads, Phase 1 regression, check, frame header.
Run from /app/backend: python -m pytest tests/test_client_portal_p2_extra.py -p no:xdist -q
Leaves Beta tagged to P13 with a live key (the final cleanup is done separately)."""
import os
import re
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
CP = f"{API}/client-portal"
BETA = ""   # the fixture finds or makes the TEST client
_ENV = __import__("dotenv").dotenv_values("/app/backend/.env")
DB = __import__("pymongo").MongoClient(_ENV["MONGO_URL"])[_ENV["DB_NAME"]]
P13 = "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"
RAMESH = "75781069-e88d-4795-a3ab-a9d3648a7933"
SURESH = "cc7fc984-ca9a-4c76-b50a-944026340533"
OURS = {"lender", "bank", "government"}
TICKS = ["current-status", "site-cost", "cash-day-book", "subcontract.report", "subcontract.cards", "total-party-dues", "dues-advance-book", "ledger"]
PHONE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
OUTSIDE = ("Lock Test Site", "S1 Site")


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
        for k, v in node.items():
            out.append(k)
            texts(v, out)
    return out


def tiles(page):
    return {t["label"]: t["value"] for b in page["blocks"] if b and b.get("type") == "tiles" for t in b["items"]}


def links(node, out=None):
    out = [] if out is None else out
    if isinstance(node, dict):
        if "_open" in node and isinstance(node["_open"], dict):
            out.append(node["_open"])
        for v in node.values():
            links(v, out)
    elif isinstance(node, list):
        for x in node:
            links(x, out)
    return out


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def s(owner):
    global BETA   # made here, taken away at the end (the suite never needs a client left behind)
    found = next((c for c in j(owner.get(f"{CP}/clients"))["clients"] if c["name"] == "TEST CP Beta Realty Pvt Ltd"), None)
    BETA = found["id"] if found else j(owner.post(f"{CP}/clients", json={"name": "TEST CP Beta Realty Pvt Ltd"}))["client"]["id"]
    was = DB.sites.find_one({"id": P13}).get("client_company_id")
    j(owner.put(f"{CP}/tag/site/{P13}", json={"client_id": BETA}))
    j(owner.put(f"{CP}/admin/clients/{BETA}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{BETA}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{BETA}/keys/rotate"))["key"]
    os.environ["CP_BETA_KEY"] = key
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "TEST Desk"}))["url"]
    sess = requests.Session()
    sess.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    yield sess
    j(owner.post(f"{CP}/admin/clients/{BETA}/keys/revoke"))
    keep = was if was and was != BETA and DB.client_companies.find_one({"id": was, "deleted": {"$ne": True}}) else None
    j(owner.put(f"{CP}/tag/site/{P13}", json={"client_id": keep}))
    j(owner.delete(f"{CP}/clients/{BETA}"))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))


# Settings: the 3 new reports are tickable next to Phase 1
def test_admin_overview_lists_new_reports(owner, s):
    ov = j(owner.get(f"{CP}/admin/overview"))
    text = " ".join(texts(ov))
    for rid in ("total-party-dues", "dues-advance-book", "ledger"):
        assert rid in text
    beta = next(c for c in texts(ov) if c == "TEST CP Beta Realty Pvt Ltd")
    assert beta


# me: the new groups appear for the client
def test_me_shows_new_reports(s):
    me = j(s.get(f"{CP}/v1/me"))
    ids = {r["id"] for g in me["groups"] for r in g["reports"]}
    assert {"total-party-dues", "dues-advance-book", "ledger", "current-status", "cash-day-book", "subcontract.report"} <= ids, ids
    assert [x["name"] for x in me["sites"]] == ["TEST P13 Photo Site"]


# Lists: only site Individuals, no ours-only types, no untagged staff
def test_party_lists(s):
    items = j(s.get(f"{CP}/v1/lists/parties"))["items"]
    names = {p["name"] for p in items}
    print("parties:", sorted((p["name"], p["type"]) for p in items))
    assert {"Ramesh hz24270", "TEST P10 TDS Supplier"} <= names
    assert SURESH not in {p["id"] for p in items}
    assert not [p for p in items if p["type"] in OURS or p["type"] == "staff"]
    types = j(s.get(f"{CP}/v1/lists/party-types"))["items"]
    print("types:", types)
    assert types and not {t["id"] for t in types} & OURS
    assert j(s.get(f"{CP}/v1/lists/parties", params={"search": "ramesh"}))["total"] >= 1


# Gates: party outside, types of ours, mixed lists, outside site
@pytest.mark.parametrize("rid,q", [
    ("ledger", {"party": SURESH}),
    ("total-party-dues.party", {"type": "labour_contractor", "party": SURESH}),
    ("dues-advance-book.party", {"party": SURESH}),
    ("dues-advance-book", {"parties": f"{RAMESH},{SURESH}"}),
    ("total-party-dues", {"party_types": "lender"}),
    ("total-party-dues", {"party_types": "labour_contractor,bank"}),
    ("total-party-dues.type", {"type": "government"}),
    ("dues-advance-book.type", {"type": "lender"}),
    ("dues-advance-book", {"party_types": "lender"}),
])
def test_gates_refuse(s, rid, q):
    assert s.get(f"{CP}/v1/reports/{rid}", params=q).status_code == 403


def test_outside_site_refused(s, owner):
    sites = j(owner.get(f"{API}/sites"))
    sites = sites if isinstance(sites, list) else sites.get("sites") or sites.get("items") or []
    other = next(x["id"] for x in sites if x["id"] != P13)
    assert s.get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "sites": other}).status_code == 403
    assert s.get(f"{CP}/v1/reports/total-party-dues", params={"sites": other}).status_code == 403


# Ledger numbers = the website's own for the client's site; all_time flag; all-sites figure never appears
def test_ledger_numbers_all_time(owner, s):
    mine = j(owner.get(f"{API}/ledgers/{RAMESH}", params={"site_ids": P13, "page_size": 500}))
    every = j(owner.get(f"{API}/ledgers/{RAMESH}", params={"page_size": 500}))
    print("closing P13", mine["summary"]["closing_balance"], "all", every["summary"]["closing_balance"])
    page = j(s.get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "all_time": "1"}))
    t = tiles(page)
    print("tiles", t)
    assert t["Closing Balance"] == mine["summary"]["closing_balance"]
    assert abs(t["Closing Balance"] - 92077.28) < 0.01
    body = " ".join(str(x) for x in texts(page))
    assert "99377.28" not in body and "99,377.28" not in body
    table = next(b for b in page["blocks"] if b and b.get("type") == "table")
    assert {r["site"] for r in table["rows"]} == {"TEST P13 Photo Site"}


# Privacy walk: every drill link of the 3 reports, no outside site, no phone, no inner columns, no ours types in choices
def test_privacy_walk(s):
    seen, queue, n = set(), [("total-party-dues", {}), ("dues-advance-book", {}), ("ledger", {"party": RAMESH, "all_time": "1"})], 0
    while queue and n < 60:
        rid, q = queue.pop(0)
        key = (rid, tuple(sorted((k, str(v)) for k, v in q.items())))
        if key in seen:
            continue
        seen.add(key)
        n += 1
        r = s.get(f"{CP}/v1/reports/{rid}", params={k: v for k, v in q.items() if v is not None})
        assert r.status_code == 200, (rid, q, r.status_code, r.text[:200])
        page = r.json()
        words = [str(w) for w in texts(page)]
        assert not [w for w in words if any(o in w for o in OUTSIDE)], (rid, q)
        assert not [w for w in words if w in ("remarks", "checked_by", "created_by", "phone", "mobile")], (rid, q)
        assert not [w for w in words if PHONE.search(w)], (rid, q, [w for w in words if PHONE.search(w)][:3])
        for k, v in (page.get("applied", {}).get("choices") or {}).items():
            assert not [o for o in v if isinstance(o, dict) and o.get("id") in OURS], (rid, k)
        for ln in links(page):
            target = ln.get("report") or ln.get("id")
            if target in ("total-party-dues.type", "total-party-dues.party", "dues-advance-book.type", "dues-advance-book.party", "ledger"):
                queue.append((target, ln.get("params") or {}))
    print("walked", n, "pages")
    assert n >= 5


# Total party dues drill: type row -> individual page tiles and site card
def test_tpd_drill_tiles(s):
    page = j(s.get(f"{CP}/v1/reports/total-party-dues.party", params={"type": "labour_contractor", "party": RAMESH}))
    labels = " ".join(tiles(page).keys())
    print("tpd party tiles", tiles(page))
    for w in ("Bill", "TDS", "Paid", "Status"):
        assert w in labels


# Downloads Excel + PDF for the new reports
@pytest.mark.parametrize("rid,q", [("total-party-dues", {}), ("dues-advance-book", {}), ("ledger", {"party": RAMESH, "all_time": "1"})])
def test_downloads(s, rid, q):
    x = s.get(f"{CP}/v1/reports/{rid}/download/xlsx", params=q)
    assert x.status_code == 200 and x.content[:2] == b"PK"
    p = s.get(f"{CP}/v1/reports/{rid}/download/pdf", params=q)
    assert p.status_code == 200 and p.content[:4] == b"%PDF"


# A tag on Ramesh changes nothing
def test_party_tag_changes_nothing(owner, s):
    before = tiles(j(s.get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "all_time": "1"})))
    other = j(owner.post(f"{CP}/clients", json={"name": "TEST CP Iter360 Other"}))["client"]["id"]
    try:
        j(owner.put(f"{CP}/tag/party/{RAMESH}", json={"client_id": other}))
        after = tiles(j(s.get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "all_time": "1"})))
        assert RAMESH in {p["id"] for p in j(s.get(f"{CP}/v1/lists/parties"))["items"]}
        j(owner.put(f"{CP}/tag/party/{RAMESH}", json={"client_id": BETA}))
        tagged = tiles(j(s.get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "all_time": "1"})))
    finally:
        owner.put(f"{CP}/tag/party/{RAMESH}", json={"client_id": None})
        owner.delete(f"{CP}/clients/{other}")
    assert before == after == tagged


# Phase 1 regression for Beta
@pytest.mark.parametrize("rid", ["current-status", "site-cost", "cash-day-book", "subcontract.report", "subcontract.cards"])
def test_phase1_reports_open(s, rid):
    page = j(s.get(f"{CP}/v1/reports/{rid}"))
    assert page["report"]["id"] == rid


# Run check covers new reports and is ok
def test_run_check(owner, s):
    check = j(owner.post(f"{CP}/admin/clients/{BETA}/check", timeout=150))["check"]
    ids = {r.get("report") or r.get("id") for r in check["reports"]}
    print("check", [(r.get("report") or r.get("id"), r["ok"]) for r in check["reports"]])
    assert {"total-party-dues", "dues-advance-book", "ledger"} <= ids
    assert check["ok"], [r for r in check["reports"] if not r["ok"]]


# Frame header for billpe.com
def test_frame_header(s):
    h = requests.get(f"{CP}/app", params={"k": BETA}).headers["content-security-policy"]
    assert "https://billpe.com" in h and "https://www.billpe.com" in h

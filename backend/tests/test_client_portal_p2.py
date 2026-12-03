"""Client Portal Phase 2 (owner rule 2026-12-03): Total Party Dues, Dues & Advance Book and Individual ledger for a client.
Individuals come only from the client's sites (a supplier / contractor may work for many clients; a site belongs to one), and only
their entries on those sites count. Preview ST7301: TEST P13 Photo Site is the client's; Ramesh hz24270 also has a bill on Lock Test Site.
Run from /app/backend: python -m pytest tests/test_client_portal_p2.py -q"""
import os
import sys

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
CP = f"{API}/client-portal"
P13 = "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"
RAMESH = "75781069-e88d-4795-a3ab-a9d3648a7933"
ONLY_ELSEWHERE = "cc7fc984-ca9a-4c76-b50a-944026340533"   # Suresh hz51751: bills only on another site
NAME, OTHER = "TEST CP P2 Realty Pvt Ltd", "TEST CP P2 Second Client"
TICKS = ["total-party-dues", "dues-advance-book", "ledger"]
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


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


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def setup(owner):
    def client(name):
        found = next((c for c in j(owner.get(f"{CP}/clients"))["clients"] if c["name"] == name), None)
        return found["id"] if found else j(owner.post(f"{CP}/clients", json={"name": name}))["client"]["id"]
    cid, other = client(NAME), client(OTHER)
    was = DB.sites.find_one({"id": P13}).get("client_company_id")
    j(owner.put(f"{CP}/tag/site/{P13}", json={"client_id": cid}))
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": TICKS, "downloads": True, "website": "billpe.com"}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{cid}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{cid}/keys/rotate"))["key"]
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "P2 Desk"}))["url"]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    yield {"cid": cid, "other": other, "s": s, "url": url}
    j(owner.post(f"{CP}/admin/clients/{cid}/keys/revoke"))
    j(owner.put(f"{CP}/tag/party/{RAMESH}", json={"client_id": None}))
    j(owner.put(f"{CP}/tag/site/{P13}", json={"client_id": None}))
    for c in (cid, other):
        j(owner.delete(f"{CP}/clients/{c}"))
    if was and DB.client_companies.find_one({"id": was, "deleted": {"$ne": True}}):
        j(owner.put(f"{CP}/tag/site/{P13}", json={"client_id": was}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))


def test_individuals_come_from_the_sites(setup):
    s = setup["s"]
    people = j(s.get(f"{CP}/v1/lists/parties"))["items"]
    assert RAMESH in {p["id"] for p in people} and ONLY_ELSEWHERE not in {p["id"] for p in people}
    assert not [p for p in people if p["type"] in ("lender", "bank", "government")]
    types = {t["id"] for t in j(s.get(f"{CP}/v1/lists/party-types"))["items"]}
    assert types and not types & {"lender", "bank", "government"}
    assert s.get(f"{CP}/v1/reports/ledger", params={"party": ONLY_ELSEWHERE}).status_code == 403
    assert s.get(f"{CP}/v1/reports/total-party-dues", params={"party_types": "lender"}).status_code == 403
    assert s.get(f"{CP}/v1/reports/dues-advance-book.type", params={"type": "lender"}).status_code == 403


def test_ledger_is_the_websites_own_for_the_client_site(owner, setup):
    mine = j(owner.get(f"{API}/ledgers/{RAMESH}", params={"site_ids": P13, "page_size": 500, "from_date": "2026-04-01"}))
    every = j(owner.get(f"{API}/ledgers/{RAMESH}", params={"page_size": 500, "from_date": "2026-04-01"}))
    assert every["summary"]["closing_balance"] != mine["summary"]["closing_balance"]   # he works on another site too
    page = j(setup["s"].get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "date_from": "2026-04-01"}))
    assert tiles(page)["Closing Balance"] == mine["summary"]["closing_balance"]
    table = next(b for b in page["blocks"] if b and b.get("type") == "table")
    assert len(table["rows"]) == len(mine["entries"]) and {r["site"] for r in table["rows"]} == {"TEST P13 Photo Site"}
    assert not {c["key"] for c in table["columns"]} & {"remarks", "created_by", "checked_status"}


def test_dues_are_the_websites_own_for_the_client_site(owner, setup):
    s = setup["s"]
    dues = j(s.get(f"{CP}/v1/reports/total-party-dues"))
    types = [t for t in dues["applied"]["filters"] if t["key"] == "party_types"][0]["value"]
    site = j(owner.get(f"{API}/simple-reports/company/total-party-dues", params={"sites": P13, "party_types": ",".join(types)}))
    assert tiles(dues)[[k for k in tiles(dues) if k.startswith("Total Dues")][0]] == site["grand_total"]["dues"]
    book = j(s.get(f"{CP}/v1/reports/dues-advance-book"))
    types = [t for t in book["applied"]["filters"] if t["key"] == "party_types"][0]["value"]
    web = j(owner.get(f"{API}/dues-advance-book", params={"site_ids": P13, "party_types": ",".join(types)}))
    assert tiles(book)["Kul Dues · humein dena hai"] == web["summary"]["dues"]
    assert not [c for c in book["applied"]["choices"].get("party_types", []) if c["id"] in ("lender", "bank", "government")]
    one = j(s.get(f"{CP}/v1/reports/dues-advance-book.party", params={"party": RAMESH}))
    assert tiles(one)["Baaki"] == next(p for t in web["types"] for p in t["parties"] if p["id"] == RAMESH)["baaki"]


def test_a_tag_on_the_individual_changes_nothing(owner, setup):
    before = j(setup["s"].get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "date_from": "2026-04-01"}))
    j(owner.put(f"{CP}/tag/party/{RAMESH}", json={"client_id": setup["other"]}))
    after = j(setup["s"].get(f"{CP}/v1/reports/ledger", params={"party": RAMESH, "date_from": "2026-04-01"}))
    j(owner.put(f"{CP}/tag/party/{RAMESH}", json={"client_id": None}))
    assert tiles(before) == tiles(after)


def test_nothing_inside_leaks_and_check_is_clean(owner, setup):
    s = setup["s"]
    for rid, q in (("total-party-dues", {}), ("total-party-dues.type", {"type": "labour_contractor"}),
                   ("total-party-dues.party", {"type": "labour_contractor", "party": RAMESH}), ("dues-advance-book", {}),
                   ("dues-advance-book.type", {"type": "labour_contractor"}), ("dues-advance-book.party", {"party": RAMESH}),
                   ("ledger", {"party": RAMESH})):
        words = texts(j(s.get(f"{CP}/v1/reports/{rid}", params=q)))
        assert not [w for w in words if "Lock Test Site" in w or "S1 Site" in w], rid
        assert not [w for w in words if w in ("remarks", "checked_by", "created_by")], rid
    x = s.get(f"{CP}/v1/reports/ledger/download/xlsx", params={"party": RAMESH})
    assert x.status_code == 200 and x.content[:2] == b"PK"
    check = j(owner.post(f"{CP}/admin/clients/{setup['cid']}/check", timeout=110))["check"]
    assert check["ok"], [r for r in check["reports"] if not r["ok"]]
    page = requests.get(setup["url"].replace("c=", "c=used-"))
    assert page.status_code == 200
    framed = requests.get(f"{CP}/app", params={"k": setup["cid"]}).headers["content-security-policy"]
    assert "https://billpe.com https://www.billpe.com" in framed

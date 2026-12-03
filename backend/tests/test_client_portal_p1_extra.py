"""Client Portal Phase 1 - extra regression (testing agent, iteration 359). Covers gaps beyond test_client_portal_p1.py:
method/inner-header spoofing, outside-site variants, tick/website validation, non-boss on every admin route, cross-company,
party tag + filter + edit keeps tag, site edit keeps tag, preview while switch Off, drill-down privacy walk, ST7301 statement PDF.
Run from /app/backend: python -m pytest tests/test_client_portal_p1_extra.py -q -p no:cacheprovider"""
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
ALPHA = "83ad063d-f503-4e9b-b814-64fb25f80647"
PARTY = "0d02dee2-607f-4158-a327-8ec1a2c953c2"   # FU1750 supplier "Hhhh" (tagged then untagged)
P13 = "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"
NAME = "TEST CP Extra Infra Pvt Ltd"
READY = ["current-status", "site-cost", "cash-day-book", "subcontract.report", "subcontract.cards"]
WEB = "https://booking.example.com"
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
        for v in node.values():
            texts(v, out)
    return out


def texts_outside_transfer(node, out=None):
    """All strings except those inside a 'Site transfer' / wallet transfer table (the allowed counterpart-site exception)."""
    out = [] if out is None else out
    if isinstance(node, dict) and node.get("type") == "table" and str(node.get("title") or "").startswith(("Site transfer", "Wallet se wallet transfer")):
        return out
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, list):
        for x in node:
            texts_outside_transfer(x, out)
    elif isinstance(node, dict):
        for v in node.values():
            texts_outside_transfer(v, out)
    return out


def opens(node, out=None):
    out = [] if out is None else out
    if isinstance(node, list):
        for x in node:
            opens(x, out)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k in ("_open", "open") and isinstance(v, dict) and v.get("report"):
                out.append(v)
            else:
                opens(v, out)
    return out


def client_session(key, staff="Desk Extra"):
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
    alpha_had_b = (DB.sites.find_one({"id": SITE_B}) or {}).get("client_company_id") == ALPHA
    rows = j(owner.get(f"{CP}/clients"))["clients"]
    found = next((c for c in rows if c["name"] == NAME), None)
    cid = found["id"] if found else j(owner.post(f"{CP}/clients", json={"name": NAME, "portal_name": "Extra Infra"}))["client"]["id"]
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": cid}))
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": WEB}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{cid}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{cid}/keys/rotate"))["key"]
    yield {"cid": cid, "key": key}
    owner.put(f"{CP}/tag/party/{PARTY}", json={"client_id": None})
    j(owner.post(f"{CP}/admin/clients/{cid}/keys/revoke"))
    j(owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": ALPHA if alpha_had_b else None}))
    j(owner.delete(f"{CP}/clients/{cid}"))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))


# Security: client token is GET-only, cannot spoof the inner pipeline header, cannot reach staff routes
def test_client_get_only_and_no_inner_spoof(setup):
    s, _ = client_session(setup["key"])
    assert s.post(f"{CP}/v1/reports/current-status", json={}).status_code in (403, 405)
    assert s.post(f"{API}/parties", json={"party_type": "supplier", "name": "TEST_x"}).status_code in (401, 403)
    assert s.delete(f"{API}/sites/{SITE_B}").status_code in (401, 403, 405)
    fake = {"X-Owner-App-Inner": "guess", "X-Client": "owner-app"}
    for path in ("/sites", "/parties", "/owner-app/v1/reports/current-status", "/auth/me", "/users"):
        assert s.get(f"{API}{path}", headers=fake).status_code in (401, 403), path
    assert j(s.get(f"{CP}/v1/me"))["read_only"] is True


# Security: outside sites in every filter shape, unticked / unknown reports
def test_outside_site_variants_and_unticked(owner, setup):
    s, _ = client_session(setup["key"])
    assert s.get(f"{CP}/v1/reports/current-status", params={"sites": f"{SITE_B},{SITE_A}"}).status_code == 403
    assert s.get(f"{CP}/v1/reports/site-cost", params={"site": SITE_A}).status_code == 403
    assert s.get(f"{CP}/v1/reports/cash-day-book", params={"sites": OFFICE}).status_code == 403
    assert s.get(f"{CP}/v1/reports/site-cost/download/pdf", params={"site": OFFICE}).status_code == 403
    for rid in ("bank-book", "nope-report", "fd-register"):
        assert s.get(f"{CP}/v1/reports/{rid}").status_code == 404, rid
    assert s.get(f"{CP}/v1/lists/users").status_code == 404
    sites = j(s.get(f"{CP}/v1/lists/sites"))["items"]
    assert [x["id"] for x in sites] == [SITE_B]
    j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": ["current-status"], "downloads": True, "website": WEB}))
    try:
        assert s.get(f"{CP}/v1/reports/site-cost", params={"site": SITE_B}).status_code == 404   # unticked now, same open page
        assert [g for g in j(s.get(f"{CP}/v1/me"))["groups"] for r in g["reports"] if r["id"] == "site-cost"] == []
    finally:
        j(owner.put(f"{CP}/admin/clients/{setup['cid']}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": WEB}))


# Admin validation: only ready reports tickable, website must be https
def test_tick_and_website_validation(owner, setup):
    cid = setup["cid"]
    assert owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": ["bank-book"], "website": WEB}).status_code == 400
    assert owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": READY, "website": "http://abc.com"}).status_code == 400
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": "https://ABC.example.com/book?x=1"}))
    row = next(c for c in j(owner.get(f"{CP}/admin/overview"))["clients"] if c["id"] == cid)
    assert row["portal"]["website"] == "https://abc.example.com"
    assert all("hash" not in k and len(k["prefix"]) == 10 for k in row["keys"])
    j(owner.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": READY, "downloads": True, "website": WEB}))
    assert owner.post(f"{CP}/clients", json={"name": NAME.lower()}).status_code == 409   # same name, any case
    assert owner.post(f"{CP}/clients", json={"name": "TEST CP Bad Phone", "contact_phone": "abc"}).status_code == 400


# Roles: read-only staff and Site B viewer refused on every admin / master write route
def test_non_boss_refused_everywhere(setup):
    cid = setup["cid"]
    for phone in ("9017532604", "9017532603"):
        st = login_session("FU1750", phone)
        calls = [("put", f"{CP}/admin/switch", {"enabled": True}), ("put", f"{CP}/admin/clients/{cid}/portal", {"enabled": True}),
                 ("post", f"{CP}/admin/clients/{cid}/keys/create", None), ("post", f"{CP}/admin/clients/{cid}/keys/revoke", None),
                 ("post", f"{CP}/admin/clients/{cid}/resume/site-cost", None), ("get", f"{CP}/admin/clients/{cid}/log", None),
                 ("post", f"{CP}/admin/clients/{cid}/preview", None), ("post", f"{CP}/admin/clients/{cid}/check", None),
                 ("get", f"{CP}/admin/guide.zip", None), ("put", f"{CP}/clients/{cid}", {"name": "TEST hack"}),
                 ("delete", f"{CP}/clients/{cid}", None), ("put", f"{CP}/tag/party/{PARTY}", {"client_id": cid})]
        for m, url, body in calls:
            r = getattr(st, m)(url, json=body) if body is not None else getattr(st, m)(url)
            assert r.status_code == 403, (phone, m, url, r.status_code)
        rows = j(st.get(f"{CP}/clients"))["clients"]
        assert rows and all("contact_phone" not in r and "sites" not in r for r in rows)


# Cross-company: JO2026 owner cannot see or touch the FU1750 client or tag FU1750 sites
def test_cross_company(setup):
    other = login_session("JO2026", "9000000201")
    assert setup["cid"] not in [c["id"] for c in j(other.get(f"{CP}/clients"))["clients"]]
    assert other.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": None}).status_code == 404
    assert other.post(f"{CP}/admin/clients/{setup['cid']}/keys/rotate").status_code == 404
    assert other.post(f"{CP}/admin/clients/{setup['cid']}/preview").status_code == 404
    assert DB.sites.find_one({"id": SITE_B})["client_company_id"] == setup["cid"]


# Tags: party tag + server filter + edit keeps tag; site edit keeps tag; bad kind 404
def test_party_and_site_tag_survive_edits(owner, setup):
    cid = setup["cid"]
    j(owner.put(f"{CP}/tag/party/{PARTY}", json={"client_id": cid}))
    def ids(q):
        body = j(owner.get(f"{API}/parties", params={"client_company_id": q, "limit": 500}))
        rows = body if isinstance(body, list) else body.get("parties") or body.get("items") or body.get("data") or []
        return [p["id"] for p in rows]
    assert ids(cid) == [PARTY]
    assert PARTY not in ids("none")
    p = j(owner.get(f"{API}/parties/{PARTY}"))
    p = p.get("party", p)
    body = {k: p.get(k) for k in ("party_type", "name", "code", "phone", "email", "address", "gstin", "pan", "bank_name", "bank_account_no",
                                  "bank_ifsc", "opening_balance", "opening_balance_type", "assigned_site_id") if k in p}
    r = owner.put(f"{API}/parties/{PARTY}", json=body)
    assert r.status_code == 200, r.text[:300]
    assert DB.parties.find_one({"id": PARTY})["client_company_id"] == cid
    s, _ = client_session(setup["key"])
    # Phase 2 owner rule 2026-12-03: Individuals come from the client's sites, never from the tag ("Hhhh" has nothing on Site B)
    assert PARTY not in [i["id"] for i in j(s.get(f"{CP}/v1/lists/parties"))["items"]]
    j(owner.put(f"{CP}/tag/party/{PARTY}", json={"client_id": None}))
    assert "client_company_id" not in DB.parties.find_one({"id": PARTY})
    site = DB.sites.find_one({"id": SITE_B}, {"_id": 0})
    r = owner.put(f"{API}/sites/{SITE_B}", json={k: site.get(k) for k in ("project_id", "name", "code", "address", "is_office")})
    assert r.status_code == 200, r.text[:300]
    assert DB.sites.find_one({"id": SITE_B})["client_company_id"] == cid
    assert owner.put(f"{CP}/tag/user/x", json={"client_id": cid}).status_code == 404
    assert owner.put(f"{CP}/tag/site/{SITE_B}", json={"client_id": "no-such-client"}).status_code == 404


# Preview works while company switch is Off; real key does not
def test_preview_while_switch_off(owner, setup):
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))
    try:
        assert requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": setup["key"]}, json={}).status_code == 403
        url = j(owner.post(f"{CP}/admin/clients/{setup['cid']}/preview"))["url"]
        code = url.split("c=")[1]
        tok = j(requests.post(f"{CP}/v1/session", json={"code": code}))["token"]
        me = j(requests.get(f"{CP}/v1/me", headers={"Authorization": f"Bearer {tok}"}))
        assert me["preview"] is True and me["portal_name"] == "Extra Infra" and me["prepared_by"]
        page = requests.get(url)   # the used link still serves the page (page itself says "already used")
        assert page.status_code == 200 and "no-store" in page.headers.get("cache-control", "")
    finally:
        j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))


# Privacy: follow every drill-down link of Current Status / Cash Day Book / Subcontract; no outside site, staff name or phone
def test_drilldown_walk_privacy(setup):
    s, _ = client_session(setup["key"])
    cid = DB.sites.find_one({"id": SITE_B})["company_id"]
    staff = [u["name"] for u in DB.users.find({"company_id": cid}, {"name": 1}) if u.get("name") and len(u["name"]) > 3]
    staff += [p["name"] for p in DB.parties.find({"company_id": cid, "party_type": "staff"}, {"name": 1})]
    outside = [x["name"] for x in DB.sites.find({"company_id": cid, "id": {"$ne": SITE_B}}, {"name": 1})]
    seen, bad = 0, []
    for rid in ("current-status", "cash-day-book", "subcontract.report"):
        top = j(s.get(f"{CP}/v1/reports/{rid}"))
        for link in [{"report": rid, "params": {}}] + opens(top)[:12]:
            r = s.get(f"{CP}/v1/reports/{link['report']}", params=link.get("params") or {})
            assert r.status_code == 200, (link, r.status_code, r.text[:200])
            seen += 1
            transfer = (link.get("params") or {}).get("field") in ("transfer_kharcha", "transfer_income")
            body = r.json()
            for w in texts(body):
                if re.search(r"(?<!\d)[6-9]\d{9}(?!\d)", w):
                    bad.append(("phone", link["report"], w))
                bad += [("staff", link["report"], w) for n in staff if n.lower() in w.lower()]
            for w in texts_outside_transfer(body):
                for n in outside:
                    if n.lower() in w.lower() and not (transfer and w.strip() == "Full175 Office"):
                        bad.append(("site", link["report"], w, link.get("params")))
    assert seen >= 3 and not bad, bad[:5]


# Old key after its 24 h: an already-open session from that key (observation: does it keep working?)
def test_rotated_key_session_after_expiry(owner, setup):
    old_s, _ = client_session(setup["key"])
    new = j(owner.post(f"{CP}/admin/clients/{setup['cid']}/keys/rotate"))
    DB.client_portal_keys.update_one({"prefix": setup["key"][:10], "client_id": setup["cid"]},
                                     {"$set": {"expires_at": datetime.now(UTC) - timedelta(seconds=5)}})
    assert requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": setup["key"]}, json={}).status_code == 401
    setup["key"] = new["key"]
    still = old_s.get(f"{CP}/v1/me").status_code
    print(f"OBSERVATION old-key session after key expiry -> {still}")
    assert still in (200, 401, 403)


# ST7301: Subcontractor ledger + Subcontractor Statement PDF through the client's door
def test_st7301_subcontract_statement_pdf():
    st = login_session("ST7301", "9111107301")
    made = j(st.post(f"{CP}/clients", json={"name": "TEST CP Statement Probe", "portal_name": "Statement Probe"}))["client"]
    cid, was = made["id"], DB.sites.find_one({"id": P13}).get("client_company_id")   # put P13's own client back at the end
    try:
        j(st.put(f"{CP}/tag/site/{P13}", json={"client_id": cid}))
        j(st.put(f"{CP}/admin/clients/{cid}/portal", json={"enabled": True, "reports": ["subcontract.report"], "downloads": True, "website": ""}))
        j(st.put(f"{CP}/admin/switch", json={"enabled": True}))
        key = j(st.post(f"{CP}/admin/clients/{cid}/keys/create"))["key"]
        s, _ = client_session(key)
        top = j(s.get(f"{CP}/v1/reports/subcontract.report"))
        links = [o for o in opens(top) if o["report"] == "subcontract.contractor"]
        assert links, "no subcontractor row link"
        party = links[0]["params"].get("party")
        j(s.get(f"{CP}/v1/reports/subcontract.contractor", params=links[0]["params"]))
        pdf = s.get(f"{CP}/v1/files/subcontract-statement/{party}")
        assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF", (pdf.status_code, pdf.text[:200])
        x = s.get(f"{CP}/v1/reports/subcontract.report/download/xlsx")
        assert x.status_code == 200 and x.content[:2] == b"PK"
    finally:
        st.post(f"{CP}/admin/clients/{cid}/keys/revoke")
        st.put(f"{CP}/tag/site/{P13}", json={"client_id": was if was and DB.client_companies.find_one({"id": was, "deleted": {"$ne": True}}) else None})
        st.delete(f"{CP}/clients/{cid}")
        st.put(f"{CP}/admin/switch", json={"enabled": False})
        assert DB.sites.find_one({"id": P13})["status"] == "active"

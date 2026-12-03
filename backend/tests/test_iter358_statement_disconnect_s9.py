"""Iter358 (testing agent): extra edges for Subcontractor Statement PDF, Work Disconnect and S9 owner-app subcontract (read only).
ST7301 / TEST P13 Photo Site / Ramesh hz24270. Tokens cached in /tmp to respect the sign-in rate limit."""
import io
import json
import os
import re
import time
import uuid

import pytest
import requests
from pypdf import PdfReader
from test_subcontract_s7_report import API, DB, SC, TODAY

TOK = "/tmp/iter358_tokens.json"
SW = f"{API}/masters/site-works"
DOOR = f"{API}/owner-app/v1"


def sess(phone):
    cache = json.load(open(TOK)) if os.path.exists(TOK) else {}
    if phone in cache and time.time() - cache[phone]["t"] < 3000:
        token = cache[phone]["token"]
    else:
        r = requests.post(f"{API}/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
        if r.status_code != 200:
            pytest.skip(f"login {phone} failed {r.status_code}")
        token = r.json()["token"]
        cache[phone] = {"token": token, "t": time.time()}
        json.dump(cache, open(TOK, "w"))
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"
    return s


@pytest.fixture(scope="module")
def fx():
    s = sess("9111107301")
    site = DB.sites.find_one({"name": "TEST P13 Photo Site"})
    party = DB.parties.find_one({"name": "Ramesh hz24270", "company_id": site["company_id"]})
    return {"s": s, "site": site["id"], "pid": party["id"], "name": party["name"]}


def text_of(content):
    return " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(io.BytesIO(content)).pages)


# Statement: ties to /ledgers statement for an explicit from..to period
def test_statement_ranged_ties_to_ledger(fx):
    p = {"site_ids": fx["site"], "date_from": "2026-11-01", "date_to": TODAY}
    r = fx["s"].get(f"{SC}/statement/{fx['pid']}", params=p, timeout=120)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    cd = r.headers["content-disposition"]
    assert f"Subcontractor_Statement_Ramesh_hz24270_2026-11-01_to_{TODAY}.pdf" in cd, cd
    led = fx["s"].get(f"{API}/ledgers/{fx['pid']}/statement", params={"site_ids": fx["site"], "from_date": "2026-11-01", "to_date": TODAY}, timeout=120)
    assert led.status_code == 200 and r.headers["x-statement-closing"] == led.headers["x-statement-closing"]
    summ = fx["s"].get(f"{API}/ledgers/{fx['pid']}", params={"site_ids": fx["site"], "from_date": "2026-11-01", "to_date": TODAY, "page_size": 10000}, timeout=120).json()
    assert float(r.headers["x-statement-paid"]) == pytest.approx(summ["summary"]["cash_paid_net"], abs=0.005)
    t = text_of(r.content)
    for w in ("SUBCONTRACTOR STATEMENT", fx["name"], "Total paid", "Subcontracts", "Ledger (every bill and payment, with running balance)", "Opening balance", "Closing balance"):
        assert w in t, w


# Statement: no site filter -> filename uses 'start', all sites, ties to ledger
def test_statement_all_sites_no_dates(fx):
    r = fx["s"].get(f"{SC}/statement/{fx['pid']}", timeout=120)
    assert r.status_code == 200
    assert f"_start_to_{TODAY}.pdf" in r.headers["content-disposition"]
    led = fx["s"].get(f"{API}/ledgers/{fx['pid']}/statement", params={"to_date": TODAY}, timeout=120)
    assert r.headers["x-statement-closing"] == led.headers["x-statement-closing"]
    t = text_of(r.content)
    names = [w["name"] for w in DB.site_works.find({"company_id": DB.sites.find_one({"id": fx["site"]})["company_id"]}, {"name": 1})]
    for n in sorted(names, key=len, reverse=True):
        t = t.replace(n, "")
    for word in (r"\bcheck(ed|ing)?\b", r"\bpending\b", r"\bkimat\b", r"\bbaaki\b", r"\bflagged\b"):
        assert not re.search(word, t, re.IGNORECASE), word


# Statement: errors
def test_statement_errors(fx):
    s = fx["s"]
    assert s.get(f"{SC}/statement/{uuid.uuid4()}", timeout=60).status_code == 404
    assert s.get(f"{SC}/statement/{fx['pid']}", params={"date_from": "2026-12-05", "date_to": "2026-12-01"}, timeout=60).status_code == 400
    bad = s.get(f"{SC}/statement/{fx['pid']}", params={"date_to": "not-a-date"}, timeout=60)
    assert bad.status_code in (400, 422), bad.status_code
    assert requests.get(f"{SC}/statement/{fx['pid']}", timeout=60).status_code in (401, 403)


# Owner app: unknown filter 400, catalog order, check endpoints, file param passthrough with date_from
def test_owner_app_edges(fx):
    s = fx["s"]
    cat = s.get(f"{DOOR}/catalog", timeout=60).json()["groups"]
    keys = [g["key"] for g in cat]
    assert "subcontract" in keys and keys.index("subcontract") == keys.index("pc") + 1, keys
    assert s.get(f"{DOOR}/reports/subcontract.report", params={"bogus": "1"}, timeout=60).status_code == 400
    assert s.get(f"{DOOR}/reports/subcontract.cards", params={"bogus": "1"}, timeout=60).status_code == 400
    for rid in ("subcontract.report", "subcontract.cards"):
        c = s.get(f"{DOOR}/check/{rid}", timeout=120).json()
        assert c.get("opens") and c.get("ok"), c
    f = s.get(f"{DOOR}/files/subcontract-statement/{fx['pid']}", params={"sites": fx["site"], "date_from": "2026-11-01", "date_to": TODAY}, timeout=120)
    w = s.get(f"{SC}/statement/{fx['pid']}", params={"site_ids": fx["site"], "date_from": "2026-11-01", "date_to": TODAY}, timeout=120)
    assert f.status_code == 200 and f.headers["content-disposition"] == w.headers["content-disposition"]
    assert len(PdfReader(io.BytesIO(f.content)).pages) == len(PdfReader(io.BytesIO(w.content)).pages)
    bad = s.get(f"{DOOR}/files/subcontract-statement/{fx['pid']}", params={"date_from": TODAY, "date_to": "2020-01-01"}, timeout=60)
    assert bad.status_code == 400, (bad.status_code, bad.text[:200])
    # read only: no POST on reports
    assert s.post(f"{DOOR}/reports/subcontract.report", json={}, timeout=60).status_code in (404, 405)


# Owner app: supervisor/checker do not see subcontract.report available in catalog
def test_owner_app_catalog_for_others():
    for phone in ("9111107302", "9111107303"):
        s = sess(phone)
        r = s.get(f"{DOOR}/catalog", timeout=60)
        if r.status_code == 403:
            continue
        g = next((g for g in r.json()["groups"] if g["key"] == "subcontract"), None)
        if g:
            assert "subcontract.report" not in [x["id"] for x in g["reports"]], g


# Work Disconnect edge cases: 404 unknown, whitespace reason, unlinked work 409
def test_unlink_edges(fx):
    s = fx["s"]
    assert s.post(f"{SW}/{uuid.uuid4()}/unlink-wp", json={"reason": "TEST nothing"}, timeout=60).status_code == 404
    tag = uuid.uuid4().hex[:5].upper()
    w = s.post(SW, json={"site_id": fx["site"], "name": f"TEST I358 {tag} Tiles"}, timeout=60)
    assert w.status_code in (200, 201), w.text
    wid = w.json()["work"]["id"]
    try:
        assert s.post(f"{SW}/{wid}/unlink-wp", json={"reason": "TEST not linked"}, timeout=60).status_code == 409
        assert s.post(f"{SW}/{wid}/unlink-wp", json={"reason": "   a    "}, timeout=60).status_code in (400, 422)
        assert s.post(f"{SW}/{wid}/unlink-wp", json={}, timeout=60).status_code == 400   # one answer for every too-short reason
    finally:
        d = s.delete(f"{SW}/{wid}", timeout=60)
        print("cleanup", d.status_code, d.text[:120])

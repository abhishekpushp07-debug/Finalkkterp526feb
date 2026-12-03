"""Subcontractor Statement PDF (2026-12-03): GET /api/labour-register/subcontracts/statement/{party_id}. Read only.
ST7301 TEST P13 Photo Site / Ramesh hz24270 (the S7 fixture). Ties to the /ledgers statement to the paisa; nothing internal is printed."""
import io
import re

import pytest
from pypdf import PdfReader
from test_subcontract_s7_report import API, DB, LR, SC, TODAY, _login

ST = f"{SC}/statement"


def busy(t):   # the statement's own rule: open, or work / attendance / bill / held retention in the period
    return t["status"] == "active" or any(k["qty"] for k in t["kaam"]) or bool(t["haazri"]) or any(t["money"][k] for k in ("billed_gross", "retention_held"))


@pytest.fixture(scope="module")
def fx():
    s = _login("9111107301")
    site = next(x for x in s.get(f"{API}/masters/site-works/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    return {"s": s, "site": site, "party": party}


def _pdf(fx, **params):
    r = fx["s"].get(f"{ST}/{fx['party']['id']}", params=params, timeout=120)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/pdf" and r.content[:4] == b"%PDF"
    return r, " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(io.BytesIO(r.content)).pages)


def _ledger_closing(fx, **params):
    r = fx["s"].get(f"{API}/ledgers/{fx['party']['id']}/statement", params=params, timeout=120)
    assert r.status_code == 200, r.text
    return r.headers["x-statement-closing"]


def test_statement_ties_to_ledger_and_lists_everything(fx):
    site = fx["site"]["id"]
    r, text = _pdf(fx, site_ids=site, date_to=TODAY)
    assert r.headers["x-statement-closing"] == _ledger_closing(fx, site_ids=site, to_date=TODAY)
    ledger = fx["s"].get(f"{API}/ledgers/{fx['party']['id']}", params={"site_ids": site, "to_date": TODAY, "page_size": 10000}, timeout=120).json()
    assert float(r.headers["x-statement-paid"]) == pytest.approx(ledger["summary"]["cash_paid_net"], abs=0.005)
    assert "SUBCONTRACTOR STATEMENT" in text and fx["party"]["name"] in text and "Total paid" in text and "running balance" in text
    rep = fx["s"].get(f"{SC}/report", params={"site_ids": site, "party_ids": fx["party"]["id"], "date_to": TODAY}, timeout=60).json()
    thekas = rep["contractors"][0]["thekas"]
    for t in thekas:   # idle closed subcontracts are counted in a note, not listed
        assert (t["work_name"] in text) == busy(t) or t["work_name"] in " ".join(x["work_name"] for x in thekas if busy(x)), t["work_name"]
    idle = sum(not busy(t) for t in thekas)
    assert (f"{idle} closed subcontracts with nothing in this period are not listed" in text) == bool(idle)
    for no in {b["bill_no"] for t in thekas for b in t["bills"] if b["in_period"]}:
        assert no in text
    for e in ledger["entries"][-5:]:
        assert (e.get("ref_no") or "") in text
    assert "attachment" in r.headers["content-disposition"] and "Subcontractor_Statement_" in r.headers["content-disposition"]


def test_nothing_internal_is_printed(fx):
    _, text = _pdf(fx, site_ids=fx["site"]["id"])
    for w in DB.site_works.find({"site_id": fx["site"]["id"]}, {"name": 1}):   # TEST work names say "Plan" / "Check"
        text = text.replace(w["name"], "")
    for word in (r"\bcheck(ed|ing)?\b", r"\bpending\b", r"\bplan\b", r"\bbaaki\b", r"\bkimat\b", r"\bflagged\b"):
        assert not re.search(word, text, re.IGNORECASE), word
    pid, cid = fx["party"]["id"], fx["site"].get("company_id")
    query = {"party_id": pid, **({"company_id": cid} if cid else {})}
    remarks = {x.get("remarks", "").strip() for col in ("bills", "payments") for x in DB[col].find(query, {"remarks": 1})}
    for words in (w for w in remarks if len(w) >= 8):
        assert " ".join(words.split()) not in text, words


def test_period_follows_the_report_dates(fx):
    site = fx["site"]["id"]
    r, text = _pdf(fx, site_ids=site, date_from=TODAY, date_to=TODAY)
    assert r.headers["x-statement-closing"] == _ledger_closing(fx, site_ids=site, from_date=TODAY, to_date=TODAY)
    assert f"{TODAY} to {TODAY}" in text and "Opening balance" in text
    bad = fx["s"].get(f"{ST}/{fx['party']['id']}", params={"date_from": TODAY, "date_to": "2020-01-01"}, timeout=60)
    assert bad.status_code == 400


def test_no_subcontract_in_filter_and_rights(fx):
    other = next((s for s in fx["s"].get(f"{API}/masters/site-works/sites", timeout=60).json()["sites"]
                  if s["id"] != fx["site"]["id"] and not DB.subcontracts.find_one({"site_id": s["id"], "party_id": fx["party"]["id"]})), None)
    if other:
        r = fx["s"].get(f"{ST}/{fx['party']['id']}", params={"site_ids": other["id"]}, timeout=60)
        assert r.status_code == 404 and "subcontract" in r.json()["detail"]
    for phone in ("9111107302", "9111107303"):
        assert _login(phone).get(f"{ST}/{fx['party']['id']}", timeout=60).status_code == 403

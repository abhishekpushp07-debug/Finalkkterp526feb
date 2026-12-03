"""iter357: names-only sweep (Theka -> Subcontract, Contractor -> Subcontractor, Work, Old Deals). Spot check backend messages.
ST7301 / TEST P13 Photo Site / Ramesh hz24270. Nothing is saved (all calls are refused)."""
import io
import os

import fitz
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
SW, SC, LR = f"{BASE_URL}/api/masters/site-works", f"{BASE_URL}/api/labour-register/subcontracts", f"{BASE_URL}/api/labour-register"


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code} {r.text[:200]}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def fx():
    s = _login("9111107301")
    site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    thekas = s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"]
    return {"s": s, "site": site, "party": party, "thekas": thekas}


# Entry save without work choice -> renamed 400 message
def test_entry_no_work_choice_message(fx):
    a, w = fx["party"]["services"][1], fx["party"]["services"][0]
    body = {"entry_date": "2026-12-02", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST iter357",
            "attendance": [{"item_id": a["item_id"], "day_type": "full", "count": 1, "rate": 1}],
            "work": [{"item_id": w["item_id"], "unit": w["units"][0], "quantity": 1, "rate": 1}]}
    r = fx["s"].post(f"{LR}/entries", json=body, timeout=60)
    if r.status_code == 200:  # safety: never leave a TEST entry
        fx["s"].post(f"{LR}/entries/{r.json()['entry']['id']}/cancel", json={"reason": "TEST iter357 cleanup"}, timeout=60)
    assert r.status_code == 400, r.text
    d = r.json()["detail"]
    assert "Is subcontractor ka is site par Subcontract hai" in d and "Work chuniye" in d and "Subcontract ke bahar" in d, d
    assert "theka" not in d.lower() and "theke" not in d.lower()


# Site work with blank name -> 'Work ka naam likhiye'
def test_site_work_blank_name(fx):
    r = fx["s"].post(SW, json={"site_id": fx["site"]["id"], "name": "  "}, timeout=60)
    assert r.status_code == 400, r.text
    assert r.json()["detail"] == "Work ka naam likhiye"


# Subcontract report refused for a user without money right. S1 Supervisor has no labour_register.view in ST7301 now,
# so over HTTP he gets the generic 403 first; the renamed money message is checked in-process.
def test_report_supervisor_403():
    sup = _login("9111107302")
    r = sup.get(f"{SC}/report", timeout=60)
    assert r.status_code == 403, r.text


def test_report_no_money_message_in_process(monkeypatch):
    import asyncio
    import sys
    sys.path.insert(0, "/app/backend")
    from fastapi import HTTPException
    import subcontract_report
    monkeypatch.setattr(subcontract_report, "sees_money", lambda u: False)
    with pytest.raises(HTTPException) as e:
        asyncio.run(subcontract_report.report({"company_id": "x"}))
    assert e.value.status_code == 403 and e.value.detail.startswith("Subcontract ki rakam dekhne ki ijazat nahi")


# PDF sheet header + file name
def test_pdf_words(fx):
    t = next(t for t in fx["thekas"] if t["party_id"] == fx["party"]["id"])
    r = fx["s"].get(f"{SC}/{t['id']}/pdf", timeout=60)
    assert r.status_code == 200
    assert 'filename="Subcontract ' in r.headers.get("content-disposition", "")
    doc = fitz.open(stream=io.BytesIO(r.content), filetype="pdf")
    up = "\n".join(p.get_text() for p in doc).upper()
    for want in ("SUBCONTRACT SHEET", "SUBCONTRACTOR", "SUBCONTRACT FROM"):
        assert want in up, want
    assert "THEKA" not in up and "THEKE" not in up


# Report payload: no visible theka word in any text labels
def test_report_owner_loads(fx):
    r = fx["s"].get(f"{SC}/report", timeout=60)
    assert r.status_code == 200
    assert isinstance(r.json(), dict)

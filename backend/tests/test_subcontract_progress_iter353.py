"""iter353: Kaam Progress ('Ab tak' on theka cards) + iteration_352 fixes (nice dates, merged warnings, checking marks, PDF pages).
ST7301 / TEST P13 Photo Site / Ramesh hz24270 on 'TEST WP 7F2B Foundation' (plan 35 bag). Every entry made is cancelled at the end."""
import io
import os
import re
import sys

import fitz
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
SW, SC, LR = f"{BASE_URL}/api/masters/site-works", f"{BASE_URL}/api/labour-register/subcontracts", f"{BASE_URL}/api/labour-register"
FOUND = "TEST WP 7F2B Foundation"
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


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
    mistri, plaster = party["services"][0], party["services"][1]
    thekas = s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"]
    theka = next(t for t in thekas if t["work_name"] == FOUND and t["party_id"] == party["id"])
    st = {"s": s, "site": site, "party": party, "m": mistri, "p": plaster, "theka": theka, "made": [], "over_plan": theka.get("over_plan")}
    yield st
    for eid in st["made"]:
        s.post(f"{LR}/entries/{eid}/cancel", json={"reason": "TEST iter353 cleanup"}, timeout=60)


def _body(fx, att=None, work=None, **extra):
    return {"entry_date": "2026-12-02", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST iter353",
            "work_id": fx["theka"]["work_id"], "attendance": att if att is not None else [], "work": work if work is not None else [], **extra}


def _w(svc, qty):
    return {"item_id": svc["item_id"], "unit": "bag", "quantity": qty, "rate": 1}


def _save(fx, body, entry_id=None):
    s = fx["s"]
    r = s.put(f"{LR}/entries/{entry_id}", json=body, timeout=60) if entry_id else s.post(f"{LR}/entries", json=body, timeout=60)
    if r.status_code == 200 and not entry_id:
        fx["made"].append(r.json()["entry"]["id"])
    return r


def _cancel(fx, eid):
    r = fx["s"].post(f"{LR}/entries/{eid}/cancel", json={"reason": "TEST iter353 cancel"}, timeout=60)
    assert r.status_code == 200, r.text
    fx["made"].remove(eid)


def _prog(fx, party_view=False):
    s = fx["s"]
    if party_view:
        thekas = s.get(SC, params={"party_id": fx["party"]["id"]}, timeout=60).json()["thekas"]
    else:
        thekas = s.get(f"{SC}/site/{fx['site']['id']}", timeout=60).json()["thekas"]
    return next(t for t in thekas if t["id"] == fx["theka"]["id"])["progress"]


def _row(rows, item_id):
    return next((r for r in rows if r["item_id"] == item_id), None)


# Kaam Progress: entries / work qty (incl. record-only line) / % plan / haazri din + overtime / cancel goes back
def test_progress_full_flow(fx):
    p0 = _prog(fx)
    assert p0["entries"] == 0 and p0["work"] == [] and p0["attendance"] == [], p0
    att = [{"item_id": fx["p"]["item_id"], "day_type": "full", "count": 2, "rate": 1},
           {"item_id": fx["p"]["item_id"], "day_type": "half", "count": 1, "rate": 1},
           {"item_id": fx["p"]["item_id"], "day_type": "overtime", "count": 3, "rate": 1}]
    r = _save(fx, _body(fx, att=att, work=[_w(fx["m"], 20), _w(fx["p"], 5)]))
    assert r.status_code == 200, r.text
    e1 = r.json()["entry"]
    assert any("Plaster" in w and "sirf record" in w for w in e1["warnings"]), e1["warnings"]
    p1 = _prog(fx)
    assert p1["entries"] == 1 and p1["last_date"] == "2026-12-02"
    m = _row(p1["work"], fx["m"]["item_id"])
    pw = _row(p1["work"], fx["p"]["item_id"])
    assert m["quantity"] == 20 and m["unit"] == "bag" and m["plan_pct"] == round(2000 / 35, 1) and m["over"] is False
    assert pw and pw["quantity"] == 5 and pw["plan_pct"] == round(500 / 35, 1)          # record-only line counts
    a = _row(p1["attendance"], fx["p"]["item_id"])
    assert a["days"] == 2.5 and a["overtime"] == 3, a
    # 2nd entry crosses plan for Mistri -> warning; progress over
    r2 = _save(fx, _body(fx, work=[_w(fx["m"], 20)], entry_date="2026-11-30"))
    assert r2.status_code == 200, r2.text
    e2 = r2.json()["entry"]
    assert any("kul naap 40 bag plan 35 bag se zyada" in w for w in e2["warnings"]), e2["warnings"]
    p2 = _prog(fx)
    m2 = _row(p2["work"], fx["m"]["item_id"])
    assert p2["entries"] == 2 and p2["last_date"] == "2026-12-02" and m2["quantity"] == 40 and m2["plan_pct"] == round(4000 / 35, 1) and m2["over"] is True
    # party view shows the same progress
    assert _prog(fx, party_view=True) == p2
    # cancel -> numbers go back
    _cancel(fx, e2["id"])
    p3 = _prog(fx)
    assert p3 == p1, (p3, p1)
    _cancel(fx, e1["id"])
    assert _prog(fx)["entries"] == 0


# Plan check uses per-service numbers incl. record-only lines; edit doesn't double count; block -> 409
def test_plan_check_record_only_and_block(fx):
    s, tid = fx["s"], fx["theka"]["id"]
    e = _save(fx, _body(fx, work=[_w(fx["p"], 30)])).json()["entry"]
    warn = _save(fx, _body(fx, work=[_w(fx["p"], 6), _w(fx["m"], 6)])).json()["entry"]["warnings"]
    assert any("Plaster hz24270: kul naap 36 bag plan 35 bag" in w for w in warn), warn
    assert not any("Mistri hz24270: kul naap" in w for w in warn), warn               # per service, not summed across services
    ed = _save(fx, _body(fx, work=[_w(fx["p"], 30)], remarks="TEST iter353 edit", reason="TEST same"), e["id"])
    assert ed.status_code == 200 and any("Plaster hz24270: kul naap 36 bag" in w for w in ed.json()["entry"]["warnings"]), ed.text
    assert s.put(f"{SC}/{tid}", json={"over_plan": "block", "reason": "TEST rokna"}, timeout=60).status_code == 200
    try:
        r = _save(fx, _body(fx, work=[_w(fx["p"], 1)]))
        assert r.status_code == 409 and "Plaster" in r.json()["detail"], r.text
        assert _save(fx, _body(fx, work=[_w(fx["m"], 2)])).status_code == 200        # Mistri at 8 bag, still under plan
    finally:
        back = s.put(f"{SC}/{tid}", json={"over_plan": fx["over_plan"] or "work", "reason": "TEST wapas"}, timeout=60)
        assert back.status_code == 200, back.text


# Fix 1: nice dates + ONE merged 'rate starts later' warning + start warning
def test_early_entry_merged_nice_warnings(fx):
    att = [{"item_id": fx["p"]["item_id"], "day_type": "full", "count": 1, "rate": 1}]
    e = _save(fx, _body(fx, att=att, work=[_w(fx["m"], 2)], entry_date="2026-10-20")).json()["entry"]
    w = e["warnings"]
    assert not any(ISO.search(x) for x in w), w
    assert "Entry subcontract ki shuruaat (01 Nov 2026) se pehle ki hai" in w, w
    merged = [x for x in w if x.startswith("Subcontract ka rate")]
    assert len(merged) == 1 and "01 Nov 2026" in merged[0] and "Plaster hz24270" in merged[0] and "Mistri hz24270" in merged[0], w
    assert len(w) == 2 and e["total_amount"] == 0
    fx["early"] = e["id"]


# Fix 2: checking detail charge_on label + line marks
def test_checking_detail_marks(fx):
    s = fx["s"]
    att = [{"item_id": fx["p"]["item_id"], "day_type": "full", "count": 1, "rate": 1}]
    e = _save(fx, _body(fx, att=att, work=[_w(fx["m"], 2), _w(fx["p"], 1)])).json()["entry"]
    d = s.get(f"{BASE_URL}/api/checking/labour_register/{e['id']}/detail", timeout=60)
    assert d.status_code == 200, d.text
    d = d.json()
    assert any(f["value"] == "Haazri + kaam (subcontract)" for f in d["fields"]), d["fields"]
    names = [li["item_name"] for li in d["lines"]]
    assert any(n.startswith("Haazri: Plaster") and n.endswith(" · subcontract ka rate") for n in names), names
    assert any(n.startswith("Kaam: Mistri") and n.endswith(" · subcontract ka rate") for n in names), names
    assert any(n.startswith("Kaam: Plaster") and n.endswith(" · sirf record (subcontract me rate nahi)") for n in names), names
    early = fx.get("early")
    if early:
        names = [li["item_name"] for li in s.get(f"{BASE_URL}/api/checking/labour_register/{early}/detail", timeout=60).json()["lines"]]
        assert all(n.endswith(" · sirf record (subcontract ka rate baad me shuru)") for n in names), names


# Fix 5: normal theka 1 page; huge theka -> more pages, repeated headers
def test_pdf_pages(fx):
    r = fx["s"].get(f"{SC}/{fx['theka']['id']}/pdf", timeout=60)
    assert r.status_code == 200 and fitz.open(stream=io.BytesIO(r.content), filetype="pdf").page_count == 1
    sys.path.insert(0, "/app/backend")
    from subcontract_pdf import theka_pdf
    lines = [{"kind": "work" if i % 2 else "attendance", "item_name": f"TEST Service {i}", "unit": "sqft", "status": "active",
              "versions": [{"rate": 100 + j, "from_date": f"2026-{j + 1:02d}-01"} for j in range(4)]} for i in range(40)]
    big = {"status": "active", "start_date": "2026-01-01", "note": "TEST long", "lines": lines,
           "fixed": {"amount": 1000000, "milestones": [{"name": f"TEST stage {i}", "percent": 5} for i in range(10)]}}
    data = theka_pdf({"name": "Step One Test Co"}, None, big, {"name": "TEST big", "planned_qty": 10, "unit_symbol": "sqft"},
                     {"name": "TEST Party", "phone": ""}, {"name": "TEST site"})
    doc = fitz.open(stream=data, filetype="pdf")
    assert doc.page_count > 1
    assert sum("SERVICE" in pg.get_text() and "RATE" in pg.get_text() for pg in doc) >= 2, [pg.get_text()[:300] for pg in doc]
    fx["big_pages"] = doc.page_count
    doc[0].get_pixmap(dpi=60).save("/tmp/i353_big_p1.png")
    doc[1].get_pixmap(dpi=60).save("/tmp/i353_big_p2.png")

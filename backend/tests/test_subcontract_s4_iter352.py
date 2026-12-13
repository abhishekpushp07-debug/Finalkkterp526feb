"""iter352: Theka Print (PDF sheet) + S4 (register entries under a theka). ST7301 / TEST P13 Photo Site / Ramesh hz24270.
Every entry made is cancelled at the end; thekas made here are deleted (unused) or closed (used)."""
import io
import os
import sys
import uuid

import fitz
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
SW, SC, LR = f"{BASE_URL}/api/masters/site-works", f"{BASE_URL}/api/labour-register/subcontracts", f"{BASE_URL}/api/labour-register"
FOUND = "TEST WP 7F2B Foundation"
TAG = uuid.uuid4().hex[:5]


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
    work_svc = party["services"][0]
    att_svc = party["services"][1]
    works = s.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"]
    thekas = s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"]
    found = next(w for w in works if w["name"] == FOUND)
    ftheka = next(t for t in thekas if t["work_id"] == found["id"] and t["party_id"] == party["id"])
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units", timeout=60).json()["units"] if u["symbol"] == work_svc["units"][0])
    st = {"s": s, "site": site, "party": party, "w": work_svc, "a": att_svc, "found": found, "ftheka": ftheka, "unit": unit,
          "made": [], "thekas": [], "works": []}
    yield st
    for eid in st["made"]:
        s.post(f"{LR}/entries/{eid}/cancel", json={"reason": "TEST iter352 cleanup"}, timeout=60)
    for tid in st["thekas"]:
        r = s.post(f"{SC}/{tid}/delete", json={"reason": "TEST iter352 cleanup"}, timeout=60)
        if r.status_code == 409:
            s.put(f"{SC}/{tid}", json={"status": "closed", "reason": "TEST iter352 cleanup"}, timeout=60)


def _body(fx, **extra):
    return {"entry_date": "2026-12-02", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST iter352",
            "attendance": [{"item_id": fx["a"]["item_id"], "day_type": "full", "count": 1, "rate": 1}],
            "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 1, "rate": 1}], **extra}


def _save(fx, body, entry_id=None):
    s = fx["s"]
    r = s.put(f"{LR}/entries/{entry_id}", json=body, timeout=60) if entry_id else s.post(f"{LR}/entries", json=body, timeout=60)
    if r.status_code == 200 and not entry_id:
        fx["made"].append(r.json()["entry"]["id"])
    return r


def _new_theka(fx, name, lines=True, **extra):
    s = fx["s"]
    w = s.post(SW, json={"site_id": fx["site"]["id"], "name": f"{name} {TAG}", "planned_qty": 10, "unit_id": fx["unit"]["id"]}, timeout=60)
    assert w.status_code == 200, w.text
    work = w.json()["work"]
    body = {"site_id": fx["site"]["id"], "work_id": work["id"], "party_id": fx["party"]["id"], "start_date": "2026-11-01", **extra}
    if lines:
        body["lines"] = [{"kind": "work", "item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "rate": 30},
                         {"kind": "attendance", "item_id": fx["a"]["item_id"], "rate": 700}]
    r = s.post(SC, json=body, timeout=60)
    assert r.status_code == 200, r.text
    fx["thekas"].append(r.json()["theka"]["id"])
    return work, r.json()["theka"]


def _pdf_text(content):
    doc = fitz.open(stream=io.BytesIO(content), filetype="pdf")
    return doc.page_count, doc[0].rect, "\n".join(pg.get_text() for pg in doc)


# ── Theka Print ─────────────────────────────────────────────
class TestThekaPdf:
    def test_foundation_sheet_one_page_full_content(self, fx):
        r = fx["s"].get(f"{SC}/{fx['ftheka']['id']}/pdf", timeout=60)
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
        assert "Subcontract Ramesh hz24270 TEST WP 7F2B Foundation.pdf" in r.headers.get("content-disposition", "")
        pages, rect, text = _pdf_text(r.content)
        assert pages == 1 and round(rect.width) == 595 and round(rect.height) == 842
        up = text.upper()
        for want in ("SUBCONTRACT SHEET", "TEST P13 PHOTO SITE", "TEST WP 7F2B FOUNDATION", "RAMESH HZ24270", "SUBCONTRACT FROM", "PLANNED QUANTITY",
                     "FIXED AMOUNT", "5,00,000.00", "KHUDAI", "PCC", "RAFT", "QUANTITY RATES", "ATTENDANCE RATES", "ONWARDS",
                     "CONTRACTOR", "FOR STEP ONE TEST CO", "SIGNATURE"):
            assert want in up, f"missing {want}\n{text}"
        assert "35" in text and "LAKH" in up               # planned qty 35 + amount in words
        assert "600" in text and "650" in text and "18" in text
        assert "90%" in text and "10%" in text             # milestones total 90 < 100 -> note
        assert "30 Nov 2026" in text or "30-11-2026" in text or "30/11/2026" in text, text   # Plaster 600 TILL day before 650

    def test_checker_forbidden(self, fx):
        c = _login("9111107303")
        r = c.get(f"{SC}/{fx['ftheka']['id']}/pdf", timeout=60)
        assert r.status_code == 403

    def test_empty_theka_short_note_and_404(self, fx):
        _, t = _new_theka(fx, "TEST i352 Empty", lines=False)
        r = fx["s"].get(f"{SC}/{t['id']}/pdf", timeout=60)
        assert r.status_code == 200
        pages, _, text = _pdf_text(r.content)
        assert pages == 1 and "No Fixed amount and no rates" in text and "QUANTITY RATES" not in text
        assert fx["s"].get(f"{SC}/nope-{TAG}/pdf", timeout=60).status_code == 404


# ── S4 API ─────────────────────────────────────────────
class TestS4Entries:
    def test_versions_half_day_both(self, fx):
        fid = fx["found"]["id"]
        b = _body(fx, work_id=fid, attendance=[{"item_id": fx["a"]["item_id"], "day_type": "half", "count": 3, "rate": 9999}],
                  work=[{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 2, "rate": 9999}])
        nov = _save(fx, {**b, "entry_date": "2026-11-20"}).json()["entry"]
        assert nov["attendance"][0]["rate"] == 600 and nov["attendance"][0]["amount"] == 900
        assert nov["work"][0]["rate"] == 18 and nov["work"][0]["amount"] == 36 and nov["total_amount"] == 936 and nov["charge_on"] == "both"
        dec = _save(fx, b).json()["entry"]
        assert dec["attendance"][0]["rate"] == 650 and dec["total_amount"] == 975 + 36 and dec["work_name"] == FOUND
        assert dec["subcontract_id"] == fx["ftheka"]["id"] and not dec.get("sc_record")
        got = fx["s"].get(f"{LR}/entries/{dec['id']}", timeout=60)
        if got.status_code == 200:
            g = got.json().get("entry", got.json())
            assert g["total_amount"] == 1011 and g["work"][0]["sc_line_id"]

    def test_no_choice_400_put_too(self, fx):
        r = _save(fx, _body(fx))
        assert r.status_code == 400 and "Work chuniye" in r.text
        e = _save(fx, _body(fx, outside_theka=True, charge_on="attendance")).json()["entry"]
        assert e["charge_on"] == "attendance" and e["total_amount"] > 0 and "subcontract_id" not in e
        assert _save(fx, _body(fx, remarks="TEST x", reason="TEST"), e["id"]).status_code == 400

    def test_wrong_work_404_and_deal_400(self, fx):
        assert _save(fx, _body(fx, work_id=f"nope-{TAG}")).status_code == 404
        assert _save(fx, _body(fx, work_id=fx["found"]["id"], deal_part_id="x")).status_code == 400

    def test_line_without_rate_record_only(self, fx):
        work, t = _new_theka(fx, "TEST i352 AttOnly", lines=False)
        s = fx["s"]
        assert s.post(f"{SC}/{t['id']}/lines", json={"kind": "attendance", "item_id": fx["a"]["item_id"], "rate": 400, "reason": "TEST"}, timeout=60).status_code == 200
        e = _save(fx, _body(fx, work_id=work["id"])).json()["entry"]
        assert e["attendance"][0]["amount"] == 400 and e["work"][0]["amount"] == 0 and "sc_line_id" not in e["work"][0]
        assert any("rate nahi" in w for w in e["warnings"]) and e["total_amount"] == 400

    def test_closed_theka_and_line_guards(self, fx):
        work, t = _new_theka(fx, "TEST i352 Close")
        s = fx["s"]
        e = _save(fx, _body(fx, work_id=work["id"])).json()["entry"]
        assert e["total_amount"] == 730
        line = next(l for l in t["lines"] if l["kind"] == "work")
        rl = s.post(f"{SC}/{t['id']}/lines/{line['id']}/remove", json={"reason": "TEST"}, timeout=60)
        assert rl.status_code == 409, rl.text
        assert s.put(f"{SC}/{t['id']}", json={"status": "closed", "reason": "TEST band"}, timeout=60).status_code == 200
        shut = _save(fx, _body(fx, work_id=work["id"]))   # a closed stage keeps only its own old entries: no live Subcontract on this Work
        assert shut.status_code == 404 and "chalu Subcontract nahi mila" in shut.text, shut.text
        ed = _save(fx, _body(fx, work_id=work["id"], work=[{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 2, "rate": 0}], reason="TEST edit"), e["id"])
        assert ed.status_code == 200, ed.text
        assert ed.json()["entry"]["total_amount"] == 760 and ed.json()["entry"]["checked_status"] == "unchecked"
        # closed theka: no live theka for the 'must choose' rule from this theka (foundation still live -> still 400)
        assert s.post(f"{SC}/{t['id']}/delete", json={"reason": "TEST"}, timeout=60).status_code == 409

    def test_early_record_excluded_from_unbilled_and_billing(self, fx):
        e = _save(fx, _body(fx, work_id=fx["found"]["id"], entry_date="2026-10-20")).json()["entry"]
        assert e["total_amount"] == 0 and e["sc_record"] is True and len(e["warnings"]) >= 1
        un = fx["s"].get(f"{LR}/entries", params={"billed": "false", "party_id": fx["party"]["id"]}, timeout=60).json()["entries"]
        assert all(x["id"] != e["id"] for x in un)
        sys.path.insert(0, "/app/backend")
        from register_billing import bill_lines
        b = _save(fx, _body(fx, work_id=fx["found"]["id"])).json()["entry"]
        lines = bill_lines([b])
        assert {l["unit"] for l in lines} == {"din", fx["w"]["units"][0]} and sum(l["amount"] for l in lines) == b["total_amount"]
        assert bill_lines([e]) == []

    def test_over_plan_existing_qty(self, fx):
        work, t = _new_theka(fx, "TEST i352 Plan")
        big = lambda q: _body(fx, work_id=work["id"], attendance=[], work=[{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": q, "rate": 0}])  # noqa: E731
        a = _save(fx, big(6)).json()["entry"]
        assert not any("plan" in w for w in a["warnings"])
        b = _save(fx, big(5)).json()["entry"]
        assert any("plan" in w for w in b["warnings"]) and b["total_amount"] == 150
        # edit of b to 4 -> 10 == plan -> no warning (own qty not double counted)
        e2 = _save(fx, {**big(4), "reason": "TEST"}, b["id"]).json()["entry"]
        assert not any("plan" in w for w in e2["warnings"])
        assert fx["s"].put(f"{SC}/{t['id']}", json={"over_plan": "block", "reason": "TEST"}, timeout=60).status_code == 200
        assert _save(fx, big(1)).status_code == 409
        # cancelled entry quantity no longer counts
        fx["s"].post(f"{LR}/entries/{a['id']}/cancel", json={"reason": "TEST iter352"}, timeout=60)
        assert _save(fx, big(1)).status_code == 200

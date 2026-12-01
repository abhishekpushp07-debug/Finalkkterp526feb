"""Subcontract S4 (2026-12-03): register entries under a theka. Uses one kept fixture work 'TEST S4 Fixture Work' on TEST P13 Photo Site
(Ramesh hz24270's theka there); every entry this test makes is cancelled at the end (a used theka is never deleted)."""
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
SW, SC, LR = f"{BASE_URL}/api/masters/site-works", f"{BASE_URL}/api/labour-register/subcontracts", f"{BASE_URL}/api/labour-register"
WORK = "TEST S4 Fixture Work"


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def fx():
    s = _login("9111107301")
    site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    work_svc, att_svc = party["services"][0], party["services"][1]
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units", timeout=60).json()["units"] if u["symbol"] == work_svc["units"][0])
    work = next((w for w in s.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"] == WORK), None)
    if not work:
        work = s.post(SW, json={"site_id": site["id"], "name": WORK, "planned_qty": 100, "unit_id": unit["id"]}, timeout=60).json()["work"]
    theka = next((t for t in s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_id"] == work["id"] and t["party_id"] == party["id"]), None)
    if not theka:
        theka = s.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": party["id"], "start_date": "2026-11-01",
                                 "lines": [{"kind": "work", "item_id": work_svc["item_id"], "unit": work_svc["units"][0], "rate": 20},
                                           {"kind": "attendance", "item_id": att_svc["item_id"], "rate": 500}]}, timeout=60).json()["theka"]
    made = []
    yield {"s": s, "site": site, "party": party, "work": work, "theka": theka, "w": work_svc, "a": att_svc, "made": made}
    for entry_id in made:
        s.post(f"{LR}/entries/{entry_id}/cancel", json={"reason": "TEST S4 cleanup"}, timeout=60)


def _body(fx, **extra):
    return {"entry_date": "2026-12-02", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": "TEST S4",
            "attendance": [{"item_id": fx["a"]["item_id"], "day_type": "half", "count": 2, "rate": 1}],
            "work": [{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 3, "rate": 1}], **extra}


def _save(fx, body, entry_id=None):
    s = fx["s"]
    r = s.put(f"{LR}/entries/{entry_id}", json=body, timeout=60) if entry_id else s.post(f"{LR}/entries", json=body, timeout=60)
    if r.status_code == 200 and not entry_id:
        fx["made"].append(r.json()["entry"]["id"])
    return r


def test_choice_needed_and_theka_prices_both_sides(fx):
    assert _save(fx, _body(fx)).status_code == 400
    e = _save(fx, _body(fx, work_id=fx["work"]["id"])).json()["entry"]
    assert e["charge_on"] == "both" and e["work_name"] == WORK and e["subcontract_id"] == fx["theka"]["id"]
    att, work = e["attendance"][0], e["work"][0]
    assert att["rate"] == 500 and att["amount"] == 500 and work["rate"] == 20 and work["amount"] == 60 and e["total_amount"] == 560
    assert att["sc_line_id"] and work["sc_line_id"]
    outside = _save(fx, _body(fx, outside_theka=True, charge_on="work")).json()["entry"]
    assert outside["total_amount"] == 3 and not outside.get("subcontract_id")


def test_record_only_and_deal_exclusive(fx):
    early = _save(fx, _body(fx, work_id=fx["work"]["id"], entry_date="2026-10-15")).json()["entry"]
    assert early["total_amount"] == 0 and early["sc_record"] is True and early["warnings"]
    unbilled = fx["s"].get(f"{LR}/entries", params={"billed": "false", "party_id": fx["party"]["id"]}, timeout=60).json()["entries"]
    assert all(x["id"] != early["id"] for x in unbilled)
    assert _save(fx, _body(fx, work_id=fx["work"]["id"], deal_part_id="any")).status_code == 400


def test_edit_moves_out_and_back(fx):
    e = _save(fx, _body(fx, work_id=fx["work"]["id"])).json()["entry"]
    out = _save(fx, _body(fx, outside_theka=True, charge_on="attendance", reason="TEST bahar"), e["id"]).json()["entry"]
    assert not out.get("subcontract_id") and not out.get("work_name") and out["charge_on"] == "attendance"
    back = _save(fx, _body(fx, work_id=fx["work"]["id"], reason="TEST wapas"), e["id"]).json()["entry"]
    assert back["subcontract_id"] == fx["theka"]["id"] and back["total_amount"] == 560


def test_over_plan_warn_then_block(fx):
    s, tid = fx["s"], fx["theka"]["id"]
    big = _body(fx, work_id=fx["work"]["id"], attendance=[], work=[{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 150, "rate": 0}])
    warned = _save(fx, big).json()["entry"]
    assert any("plan" in w for w in warned["warnings"])
    assert s.put(f"{SC}/{tid}", json={"over_plan": "block", "reason": "TEST rokna"}, timeout=60).status_code == 200
    try:
        assert _save(fx, big).status_code == 409
    finally:
        s.put(f"{SC}/{tid}", json={"over_plan": "work", "reason": "TEST wapas"}, timeout=60)


def test_used_theka_cannot_be_deleted(fx):
    assert fx["s"].post(f"{SC}/{fx['theka']['id']}/delete", json={"reason": "TEST try"}, timeout=60).status_code == 409


def _progress(fx):
    thekas = fx["s"].get(f"{SC}/site/{fx['site']['id']}", timeout=60).json()["thekas"]
    p = next(t for t in thekas if t["id"] == fx["theka"]["id"])["progress"]
    work = next((w for w in p["work"] if w["item_id"] == fx["w"]["item_id"]), {"quantity": 0, "plan_pct": 0})
    days = next((a for a in p["attendance"] if a["item_id"] == fx["a"]["item_id"]), {"days": 0})
    return p["entries"], work, days["days"]


def test_progress_counts_only_live_entries(fx):
    n0, w0, d0 = _progress(fx)
    e = _save(fx, _body(fx, work_id=fx["work"]["id"], work=[{"item_id": fx["w"]["item_id"], "unit": fx["w"]["units"][0], "quantity": 7, "rate": 0}])).json()["entry"]
    n1, w1, d1 = _progress(fx)
    assert n1 == n0 + 1 and round(w1["quantity"] - w0["quantity"], 4) == 7 and d1 - d0 == 1
    assert w1["plan_pct"] == round(w1["quantity"] * 100 / 100, 1) and w1["over"] == (w1["plan_pct"] > 100)
    assert fx["s"].post(f"{LR}/entries/{e['id']}/cancel", json={"reason": "TEST S4 progress"}, timeout=60).status_code == 200
    n2, w2, _ = _progress(fx)
    assert n2 == n0 and w2["quantity"] == w0["quantity"]

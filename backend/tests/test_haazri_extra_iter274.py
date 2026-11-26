"""Iter274 extra: Contractor report totals/filters/cancel-excluded/site scope + haazri alert OFF + non-owner 403. Writes only in ST7301; every entry ends billed or cancelled; summary ends OFF."""
import time
from datetime import datetime, timedelta, timezone

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

TAG = f"hx{int(time.time()) % 100000}"
LR = f"{BASE_URL}/api/labour-register"
IST = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
TODAY = IST.date().isoformat()
MONTH = TODAY[:7]


@pytest.fixture(scope="module")
def w():
    s = login_session("ST7301", "9111107301")
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
    cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"TEST_Kaam {TAG}", "kind": "service", "unit_ids": [unit["id"]]}).json()["category"]
    mistri = s.post(f"{BASE_URL}/api/items", json={"name": f"TEST_Mistri {TAG}", "category_id": cat["id"]}).json()["item"]
    party = s.post(f"{BASE_URL}/api/parties", json={"name": f"TEST_Kalu {TAG}", "party_type": "labour_contractor", "item_category_ids": [cat["id"]],
                                                    "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    site = next(x for x in s.get(f"{BASE_URL}/api/sites").json()["sites"] if x.get("status", "active") == "active")
    body = {"entry_date": TODAY, "site_id": site["id"], "party_id": party["id"], "charge_on": "attendance",
            "attendance": [{"item_id": mistri["id"], "day_type": "full", "count": 5, "rate": 700},
                           {"item_id": mistri["id"], "day_type": "half", "count": 2, "rate": 700}]}
    keep = s.post(f"{LR}/entries", json=body)
    assert keep.status_code == 200, keep.text
    gone = s.post(f"{LR}/entries", json={**body, "attendance": [{"item_id": mistri["id"], "day_type": "full", "count": 9, "rate": 700}]})
    assert gone.status_code == 200, gone.text
    c = s.post(f"{LR}/entries/{gone.json()['entry']['id']}/cancel", json={"reason": "TEST cancel"})
    assert c.status_code == 200, c.text
    yield {"s": s, "site": site, "party": party, "keep": keep.json()["entry"]}
    # end the journey: bill the active entry, summary OFF
    s.post(f"{LR}/bill", json={"site_id": site["id"], "party_id": party["id"], "entry_ids": [keep.json()["entry"]["id"]],
                               "bill_date": TODAY, "contractor_bill_no": f"HX-{TAG}"})


# Contractor report: validation
@pytest.mark.parametrize("m", ["2026-13", "abc", "2026-00", "2026-1"])
def test_bad_month_400(w, m):
    assert w["s"].get(f"{LR}/contractor-report", params={"month": m}).status_code == 400


# Contractor report: cancelled excluded, headcount/man-days, totals = sum rows, billed+unbilled = amount
def test_report_math_and_cancel_excluded(w):
    rep = w["s"].get(f"{LR}/contractor-report", params={"month": MONTH}).json()
    r = next(x for x in rep["rows"] if x["party_id"] == w["party"]["id"])
    assert r["entries"] == 1 and r["headcount"] == 7 and r["man_days"] == 6 and r["days"] == 1
    assert r["amount"] == 5 * 700 + 2 * 350 == w["keep"]["total_amount"] and r["unbilled"] == r["amount"]
    for x in rep["rows"]:
        assert round(x["billed"] + x["unbilled"], 2) == round(x["amount"], 2)
    t = rep["totals"]
    for k in ("amount", "billed", "unbilled", "headcount", "man_days"):
        assert round(sum(x[k] for x in rep["rows"]), 2) == round(t[k], 2), k
    assert t["rows"] == len(rep["rows"])


# Contractor report: filters narrow rows
def test_filters(w):
    s = w["s"]
    by_party = s.get(f"{LR}/contractor-report", params={"month": MONTH, "party_id": w["party"]["id"]}).json()
    assert {x["party_id"] for x in by_party["rows"]} == {w["party"]["id"]}
    by_site = s.get(f"{LR}/contractor-report", params={"month": MONTH, "site_ids": w["site"]["id"]}).json()
    assert {x["site_id"] for x in by_site["rows"]} == {w["site"]["id"]}
    empty = s.get(f"{LR}/contractor-report", params={"month": "2020-01"}).json()
    assert empty["rows"] == [] and empty["totals"]["amount"] == 0


# Site-scoped user sees only their sites; non-owner cannot change / send
def test_site_scoped_supervisor(w):
    sup = login_session("ST7301", "9111107302")
    r = sup.get(f"{LR}/contractor-report", params={"month": MONTH})
    if r.status_code == 403:
        pytest.skip("supervisor has no labour register right")
    my_sites = {x["id"] for x in sup.get(f"{BASE_URL}/api/sites").json()["sites"]}
    assert {x["site_id"] for x in r.json()["rows"]} <= my_sites
    c = sup.get(f"{LR}/haazri/contacts")
    if c.status_code == 200:
        assert c.json()["can_change"] is False and {x["site_id"] for x in c.json()["sites"]} <= my_sites
    body = {"site_id": w["site"]["id"], "employee_user_id": None, "contact_name": "", "contact_phone": "", "contact_email": "", "enabled": False}
    assert sup.put(f"{LR}/haazri/contacts", json=body).status_code == 403
    assert sup.post(f"{LR}/haazri/send-now", json={"site_id": w["site"]["id"]}).status_code == 403


# Alert: on + send-now -> alert; OFF -> alert null
def test_alert_on_then_off(w):
    s, sid = w["s"], w["site"]["id"]
    me = next(p["id"] for p in s.get(f"{LR}/haazri/contacts").json()["employees"] if p["phone"] == "9111107301")
    body = {"site_id": sid, "employee_user_id": me, "contact_name": "TEST_Munshi", "contact_phone": "", "contact_email": "", "enabled": True}
    assert s.put(f"{LR}/haazri/contacts", json=body).status_code == 200
    assert s.put(f"{LR}/haazri/contacts", json={**body, "contact_email": "a@b"}).status_code == 400
    sent = s.post(f"{LR}/haazri/send-now", json={"site_id": sid})
    assert sent.status_code == 200 and sent.json()["sent"][0]["emails"] == []
    alert = s.get(f"{LR}/haazri-alert").json()["alert"]
    site = next(x for x in alert["sites"] if x["site_id"] == sid)
    assert any(c["party_id"] == w["party"]["id"] for c in site["contractors"])
    off = s.put(f"{LR}/haazri/contacts", json={**body, "enabled": False})
    assert off.status_code == 200 and off.json()["contact"]["enabled"] is False
    a2 = s.get(f"{LR}/haazri-alert").json()["alert"]
    assert a2 is None or sid not in {x["site_id"] for x in a2["sites"]}
    assert s.post(f"{LR}/haazri/send-now", json={"site_id": sid}).status_code == 400  # nothing enabled for that site


# Cron guard
def test_cron_guard():
    assert requests.post(f"{BASE_URL}/api/cron/haazri-evening", json={}).status_code == 401
    assert requests.post(f"{BASE_URL}/api/cron/haazri-evening", json={}, headers={"Authorization": "Bearer x"}).status_code == 401

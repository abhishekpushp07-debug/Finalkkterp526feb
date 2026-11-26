"""Contractor Haazri Report + 8 PM haazri summary (owner 2026-11-26). Writes only in synthetic ST7301; every entry it makes ends billed."""
import time
from datetime import datetime, timedelta, timezone

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = f"hz{int(time.time()) % 100000}"
LR = f"{BASE_URL}/api/labour-register"
IST = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
TODAY = IST.date().isoformat()
EARLIER = (IST.date() - timedelta(days=2)).isoformat()
MONTH = TODAY[:7]


@pytest.fixture(scope="module")
def w():
    s = login_session("ST7301", "9111107301")
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
    cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Kaam {TAG}", "kind": "service", "unit_ids": [unit["id"]]}).json()["category"]
    mistri = s.post(f"{BASE_URL}/api/items", json={"name": f"Mistri {TAG}", "category_id": cat["id"]}).json()["item"]
    plaster = s.post(f"{BASE_URL}/api/items", json={"name": f"Plaster {TAG}", "category_id": cat["id"]}).json()["item"]
    party = lambda n: s.post(f"{BASE_URL}/api/parties", json={"name": f"{n} {TAG}", "party_type": "labour_contractor", "item_category_ids": [cat["id"]],
                                                            "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    a, b = party("Ramesh"), party("Suresh")
    site = next(x for x in s.get(f"{BASE_URL}/api/sites").json()["sites"] if x.get("status", "active") == "active")
    def entry(day, p, body):
        r = s.post(f"{LR}/entries", json={"entry_date": day, "site_id": site["id"], "party_id": p["id"], **body})
        assert r.status_code == 200, r.text
        return r.json()["entry"]
    att = lambda full, half, ot=0: {"charge_on": "attendance", "attendance": [{"item_id": mistri["id"], "day_type": "full", "count": full, "rate": 800},
                                                                          {"item_id": mistri["id"], "day_type": "half", "count": half, "rate": 800},
                                                                          {"item_id": mistri["id"], "day_type": "overtime", "count": ot, "rate": 100}]}
    e1 = entry(EARLIER, a, att(4, 2, 3))
    e2 = entry(TODAY, a, {"charge_on": "work", "attendance": [{"item_id": mistri["id"], "day_type": "full", "count": 3, "rate": 0}],
                          "work": [{"item_id": plaster["id"], "quantity": 120, "rate": 25}]})
    e3 = entry(EARLIER, b, att(2, 0))
    return {"s": s, "site": site, "a": a, "b": b, "e": [e1, e2, e3], "unit": unit["symbol"], "mistri": mistri, "plaster": plaster}


def row_of(rep, w, p):
    return next(r for r in rep["rows"] if r["party_id"] == w[p]["id"] and r["site_id"] == w["site"]["id"])


def test_month_report_days_heads_work_and_bill_split(w):
    s = w["s"]
    rep = s.get(f"{LR}/contractor-report", params={"month": MONTH, "site_ids": w["site"]["id"]}).json()
    r = row_of(rep, w, "a")
    e1, e2, _ = w["e"]
    same = EARLIER[:7] == MONTH
    assert r["days"] == (2 if same else 1) and r["entries"] == (2 if same else 1)
    if same:
        assert r["headcount"] == 4 + 2 + 3 and r["man_days"] == 4 + 1 + 3 and r["overtime"] == 3
        assert r["amount"] == e1["total_amount"] + e2["total_amount"] == 4 * 800 + 2 * 400 + 3 * 100 + 120 * 25
        assert r["unbilled"] == r["amount"] and r["billed"] == 0 and r["unbilled_entries"] == 2
    assert {x["service"]: x["quantity"] for x in r["work"]} == {f"Plaster {TAG}": 120}
    assert s.get(f"{LR}/contractor-report", params={"month": "2026-13"}).status_code == 400
    only_b = s.get(f"{LR}/contractor-report", params={"month": EARLIER[:7], "party_id": w["b"]["id"]}).json()
    assert {x["party_id"] for x in only_b["rows"]} == {w["b"]["id"]} and only_b["totals"]["headcount"] == 2


def test_today_shows_people_and_missing_contractor(w):
    day = next(x for x in w["s"].get(f"{LR}/haazri/today").json()["sites"] if x["site_id"] == w["site"]["id"])
    mine = {c["party_id"]: c for c in day["contractors"]}
    assert mine[w["a"]["id"]]["headcount"] == 3
    assert w["b"]["id"] in {m["party_id"] for m in day["missing"]} and w["a"]["id"] not in {m["party_id"] for m in day["missing"]}


def test_only_owner_sets_contacts_and_inputs_are_checked(w):
    s, sid = w["s"], w["site"]["id"]
    checker = login_session("ST7301", "9111107303")
    body = {"site_id": sid, "employee_user_id": None, "contact_name": "Munshi", "contact_phone": "98765 43210", "contact_email": "", "enabled": True}
    assert checker.put(f"{LR}/haazri/contacts", json=body).status_code == 403
    assert s.put(f"{LR}/haazri/contacts", json={**body, "contact_phone": "12345"}).status_code == 400
    assert s.put(f"{LR}/haazri/contacts", json={**body, "contact_email": "not-an-email"}).status_code == 400
    assert s.put(f"{LR}/haazri/contacts", json=body).status_code == 400  # on, but nobody to receive (phone alone cannot)
    people = s.get(f"{LR}/haazri/contacts").json()["employees"]
    checker_id = next(p["id"] for p in people if p["phone"] == "9111107303")
    no_right = s.put(f"{LR}/haazri/contacts", json={**body, "employee_user_id": checker_id})
    assert no_right.status_code == 400 and "Labour Register" in no_right.text  # would never see the alert
    w["incharge_id"] = next(p["id"] for p in people if p["phone"] == "9111107301")
    saved = s.put(f"{LR}/haazri/contacts", json={**body, "employee_user_id": w["incharge_id"]}).json()["contact"]
    assert saved["contact_phone"] == "9876543210" and saved["employee_user_id"] == w["incharge_id"] and saved["enabled"] is True
    listed = next(x for x in s.get(f"{LR}/haazri/contacts").json()["sites"] if x["site_id"] == sid)
    assert listed["contact"]["contact_name"] == "Munshi"


def test_send_now_gives_the_employee_a_live_alert(w):
    s, sid = w["s"], w["site"]["id"]
    checker = login_session("ST7301", "9111107303")
    assert checker.post(f"{LR}/haazri/send-now", json={"site_id": sid}).status_code == 403
    sent = s.post(f"{LR}/haazri/send-now", json={"site_id": sid}).json()["sent"]
    assert sent[0]["alert_user_ids"] == [w["incharge_id"]] and sent[0]["emails"] == []
    alert = s.get(f"{LR}/haazri-alert").json()["alert"]
    site = next(x for x in alert["sites"] if x["site_id"] == sid)
    assert alert["day"] == TODAY and w["b"]["id"] in {m["party_id"] for m in site["missing"]}


def test_cron_needs_the_secret():
    import requests
    assert requests.post(f"{BASE_URL}/api/cron/haazri-evening", json={}).status_code == 401
    assert requests.post(f"{BASE_URL}/api/cron/haazri-evening", json={}, headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_mail_has_no_rupees_and_escapes_names():
    import sys
    sys.path.insert(0, "/app/backend")
    from haazri_summary import mail_html
    s = {"contractors": [{"party_name": "<b>X</b>", "headcount": 3, "overtime": 1, "by_service": [{"service": "Mistri", "headcount": 3}],
                          "work": [{"service": "Plaster", "quantity": 120, "unit": "sqft"}]}],
         "missing": [{"party_name": "Suresh", "last_date": EARLIER}], "headcount": 3, "man_days": 3}
    html = mail_html("Co", "Site <A>", TODAY, s, None)
    assert "₹" not in html and "<b>X</b>" not in html and "&lt;b&gt;X&lt;/b&gt;" in html and "Suresh" in html and "Plaster 120 sqft" in html


def test_end_bill_everything_and_switch_summary_off(w):
    s = w["s"]
    for p, ids in (("a", [w["e"][0]["id"], w["e"][1]["id"]]), ("b", [w["e"][2]["id"]])):
        r = s.post(f"{LR}/bill", json={"site_id": w["site"]["id"], "party_id": w[p]["id"], "entry_ids": ids, "bill_date": TODAY, "contractor_bill_no": f"HZ-{TAG}-{p}"})
        assert r.status_code == 200, r.text
    r = row_of(s.get(f"{LR}/contractor-report", params={"month": MONTH, "site_ids": w["site"]["id"]}).json(), w, "a")
    assert r["unbilled"] == 0 and r["billed"] == r["amount"] and r["unbilled_entries"] == 0
    off = s.put(f"{LR}/haazri/contacts", json={"site_id": w["site"]["id"], "employee_user_id": w["incharge_id"], "contact_name": "Munshi",
                                               "contact_phone": "9876543210", "contact_email": "", "enabled": False}).json()["contact"]
    assert off["enabled"] is False

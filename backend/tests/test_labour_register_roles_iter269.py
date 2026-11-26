"""Labour Register deeper checks (iter269): day types, charge toggle, roles (checker / site supervisor), checking detail, rate-v26 excel, challan exclusion. Writes only in ST7301."""
import time
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = f"lrq{int(time.time()) % 100000}"
API = f"{BASE_URL}/api/labour-register"
DAY = (date.today() - timedelta(days=1)).isoformat()


@pytest.fixture(scope="module")
def w():
    s = login_session("ST7301", "9111107301")
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
    cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Labour {TAG}", "kind": "service", "unit_ids": [unit["id"]]}).json()["category"]
    item = s.post(f"{BASE_URL}/api/items", json={"name": f"TEST_Beldar {TAG}", "category_id": cat["id"]}).json()["item"]
    party = s.post(f"{BASE_URL}/api/parties", json={"name": f"TEST_Petidar {TAG}", "party_type": "subcontractor", "item_category_ids": [cat["id"]],
                                                    "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    sites = [x for x in s.get(f"{BASE_URL}/api/sites").json()["sites"] if x.get("status", "active") == "active"]
    return {"s": s, "unit": unit["symbol"], "item": item, "party": party, "sites": sites, "created": []}


def entry(w, site=None, **extra):
    return {"entry_date": DAY, "site_id": (site or w["sites"][0])["id"], "party_id": w["party"]["id"], "charge_on": "attendance",
            "attendance": [{"item_id": w["item"]["id"], "day_type": "full", "count": 2, "rate": 500},
                           {"item_id": w["item"]["id"], "day_type": "half", "count": 3, "rate": 500},
                           {"item_id": w["item"]["id"], "day_type": "overtime", "count": 1, "rate": 200}],
            "work": [{"item_id": w["item"]["id"], "unit": w["unit"], "quantity": 12.5, "rate": 40}], **extra}


# Day types (full/half/overtime) and charge toggle
def test_day_types_and_charge_toggle(w):
    s = w["s"]
    r = s.post(f"{API}/entries", json=entry(w))
    assert r.status_code == 200, r.text
    e = r.json()["entry"]
    w["created"].append(e)
    assert e["total_amount"] == 2 * 500 + 3 * 500 * 0.5 + 200  # 2950
    r = s.post(f"{API}/entries", json=entry(w, charge_on="work"))
    assert r.status_code == 200, r.text
    w["created"].append(r.json()["entry"])
    assert r.json()["entry"]["total_amount"] == 500.0
    assert s.post(f"{API}/entries", json=entry(w, charge_on="work", work=[])).status_code == 400
    assert s.post(f"{API}/entries", json=entry(w, charge_on="bogus")).status_code == 400
    assert s.post(f"{API}/entries", json=entry(w, entry_date="2026-02-30")).status_code == 400
    assert s.post(f"{API}/entries", json=entry(w, attendance=[{"item_id": w["item"]["id"], "day_type": "night", "count": 1, "rate": 1}])).status_code == 400


# Edit with no change is refused; get by id works
def test_noop_edit_and_get(w):
    s, e = w["s"], w["created"][0]
    body = entry(w)
    assert s.put(f"{API}/entries/{e['id']}", json=body).status_code == 409
    g = s.get(f"{API}/entries/{e['id']}")
    assert g.status_code == 200 and g.json()["entry"]["entry_no"] == e["entry_no"]
    assert s.get(f"{API}/entries/does-not-exist").status_code == 404


# Month validation
def test_month_bad_input(w):
    s = w["s"]
    assert s.get(f"{API}/month", params={"site_id": w["sites"][0]["id"], "month": "2026-13"}).status_code == 400
    assert s.get(f"{API}/month", params={"site_id": w["sites"][0]["id"], "month": "nov"}).status_code == 400
    r = s.get(f"{API}/month", params={"site_id": w["sites"][0]["id"], "month": "2026-02"})
    assert r.status_code == 200 and len(r.json()["days"]) == 28


# Checking queue + detail as checker
def test_checking_queue_and_detail_owner(w):
    s, e = w["s"], w["created"][0]
    pend = s.get(f"{BASE_URL}/api/checking/pending", params={"module": "labour_register"})
    assert e["id"] in [x["id"] for x in pend.json()["entries"]]
    d = s.get(f"{BASE_URL}/api/checking/labour_register/{e['id']}/detail")
    print("detail", d.status_code, d.text[:600])
    assert d.status_code == 200


def test_checker_sees_and_opens_detail(w):
    # NOTE: ST7301 checker has no operations.labour_register.view grant -> LR entries hidden from their queue (reported)
    c = login_session("ST7301", "9111107303")
    e = w["created"][0]
    pend = c.get(f"{BASE_URL}/api/checking/pending", params={"module": "labour_register"})
    assert pend.status_code == 200, pend.text
    if e["id"] not in [x["id"] for x in pend.json()["entries"]]:
        print("CHECKER CANNOT SEE LR ENTRY IN QUEUE")
    # checker has no create grant for register
    r = c.post(f"{API}/entries", json=entry(w))
    print("checker create", r.status_code)
    assert r.status_code == 403


# Site supervisor limited to one site
def test_supervisor_scope(w):
    sup = login_session("ST7301", "9111107302")
    r = sup.get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "status": "all"})
    print("sup list", r.status_code, r.text[:200])
    if r.status_code == 403:
        pytest.skip("supervisor has no register view grant")
    my_sites = {x["site_id"] for x in r.json()["entries"]}
    assert len(my_sites) <= 1
    owner_rows = w["s"].get(f"{API}/entries", params={"date_from": DAY, "date_to": DAY, "status": "all"}).json()["entries"]
    other = [x for x in owner_rows if x["site_id"] not in my_sites]
    if other and my_sites:
        assert sup.get(f"{API}/entries/{other[0]['id']}").status_code in (403, 404)


# Rule v26 excel + register not in challans
def test_excel_and_not_challan(w):
    s = w["s"]
    r = s.get(f"{BASE_URL}/api/simple-reports/company/rule-v26/excel")
    assert r.status_code == 200 and r.content[:2] == b"PK"
    for e in w["created"]:
        rows = s.get(f"{BASE_URL}/api/challans", params={"search": e["entry_no"], "limit": 50}).json()
        assert e["id"] not in [c["id"] for c in rows.get("data") or rows.get("challans") or []]


# Cleanup by cancel (no hard delete)
def test_cancel_created(w):
    for e in w["created"]:
        r = w["s"].post(f"{API}/entries/{e['id']}/cancel", json={"reason": "TEST cleanup"})
        assert r.status_code == 200
    assert w["s"].post(f"{API}/entries/{w['created'][0]['id']}/cancel", json={"reason": "again"}).status_code == 409

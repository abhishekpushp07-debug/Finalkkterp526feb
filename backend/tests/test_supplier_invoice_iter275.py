"""Ek supplier invoice, kai challan (owner 2026-11-28: same supplier, koi bhi site). Synthetic ST7301 only;
every challan it makes ends billed (complete journeys)."""
import time
from datetime import datetime, timedelta, timezone

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = f"si{int(time.time()) % 100000}"
IG = f"{BASE_URL}/api/bills/invoice-group"
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
YESTERDAY = (datetime.fromisoformat(TODAY) - timedelta(days=1)).date().isoformat()
SITE_A, SITE_B = "19d839b6-160b-4059-a39b-fbf5d0488528", "4784f552-7518-428b-9b16-f7ef423f3cf7"  # S1 Site, S1 Site 230741
CS = f"{BASE_URL}/api/dashboard/company-report/current_status_v1"


def ok(r, what):
    assert r.status_code == 200, f"{what}: {r.status_code} {r.text[:400]}"
    return r.json()


def site_figures(s):
    data = ok(s.get(CS, params={"from_date": "2026-04-01", "to_date": TODAY}, timeout=120), "status")
    rows = data.get("site_table") or data.get("sites") or []
    return {r["site_id"]: r["total_expense"] for r in rows if r.get("site_id") in (SITE_A, SITE_B)}


@pytest.fixture(scope="module")
def w():
    s = login_session("ST7301", "9111107301")
    unit = next(u for u in ok(s.get(f"{BASE_URL}/api/masters/units"), "units")["units"] if u.get("status", "active") == "active")
    cat = ok(s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Cement {TAG}", "unit_ids": [unit["id"]]}), "cat")["category"]
    item = ok(s.post(f"{BASE_URL}/api/items", json={"name": f"OPC {TAG}", "category_id": cat["id"]}), "item")
    item = item.get("item", item)
    party = ok(s.post(f"{BASE_URL}/api/parties", json={"name": f"Supplier {TAG}", "party_type": "supplier", "item_category_ids": [cat["id"]],
                                                       "opening_balance": 0, "opening_balance_type": "cr"}), "party")["party"]
    before = site_figures(s)

    def challan(site, no, qty, rate, approve=True):
        body = {"challan_date": TODAY, "site_id": site, "party_id": party["id"], "party_type": "supplier", "company_challan_no": f"{no}-{TAG}",
                "vehicle_no": "GJ01 AB 1234", "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"],
                                                              "quantity": qty, "rate": rate, "amount": qty * rate}], "grand_total": qty * rate}
        c = ok(s.post(f"{BASE_URL}/api/challans", json=body), "challan")["challan"]
        if approve:
            ok(s.post(f"{BASE_URL}/api/challans/{c['id']}/approve"), "approve")
        return c
    cs = [challan(SITE_A, "A1", 10, 300), challan(SITE_A, "A2", 5, 310), challan(SITE_B, "B1", 4, 305)]
    return {"s": s, "party": party, "c": cs, "before": before, "challan": challan}


def test_open_challans_lists_supplier_across_sites(w):
    s, pid = w["s"], w["party"]["id"]
    sup = next(x for x in ok(s.get(f"{IG}/open-challans"), "suppliers")["suppliers"] if x["party_id"] == pid)
    assert sup["challans"] == 3 and sup["sites"] == 2 and sup["amount"] == 3000 + 1550 + 1220 and "site_ids" not in sup
    rows = ok(s.get(f"{IG}/open-challans", params={"party_id": pid}), "rows")["challans"]
    assert {r["id"] for r in rows} == {c["id"] for c in w["c"]}
    assert all(r["remaining_amount"] == r["grand_total"] and r["site_name"] for r in rows)


def test_rules_refuse_bad_groups(w):
    s, pid, ids = w["s"], w["party"]["id"], [c["id"] for c in w["c"]]
    body = {"party_id": pid, "challan_ids": ids, "bill_date": TODAY, "supplier_invoice_no": f"INV-{TAG}"}
    assert s.post(f"{IG}/create", json={**body, "supplier_invoice_no": "  "}).status_code == 400
    assert s.post(f"{IG}/create", json={**body, "bill_date": YESTERDAY}).status_code == 409  # challan after the bill date
    assert s.post(f"{IG}/create", json={**body, "due_date": YESTERDAY}).status_code == 400
    unapproved = w["challan"](SITE_B, "U1", 1, 100, approve=False)
    assert s.post(f"{IG}/create", json={**body, "challan_ids": ids + [unapproved["id"]]}).status_code == 409
    ok(s.post(f"{BASE_URL}/api/challans/{unapproved['id']}/approve"), "approve later")
    w["late"] = unapproved
    checker = login_session("ST7301", "9111107303")
    assert checker.get(f"{IG}/open-challans").status_code == 403
    assert checker.post(f"{IG}/create", json=body).status_code == 403
    assert s.get(f"{IG}/open-challans", params={"party_id": pid}).json()["challans"].__len__() == 4  # nothing was billed


def test_one_invoice_makes_one_bill_per_challan_any_site(w):
    s, pid, ids = w["s"], w["party"]["id"], [c["id"] for c in w["c"]]
    d = ok(s.post(f"{IG}/create", json={"party_id": pid, "challan_ids": ids, "bill_date": TODAY, "supplier_invoice_no": f"INV-{TAG}",
                                        "remarks": "TEST group"}), "create")
    g, bills = d["group"], d["bills"]
    assert g["bills"] == 3 and g["sites"] == 2 and g["grand_total"] == 5770
    assert sorted(b["source_challan_id"] for b in bills) == sorted(ids)
    assert {b["invoice_group_id"] for b in bills} == {g["invoice_group_id"]} and [b["invoice_group_index"] for b in bills] == [1, 2, 3]
    for b in bills:
        full = ok(s.get(f"{BASE_URL}/api/bills/{b['id']}"), "bill")["bill"]
        assert full["supplier_invoice_no"] == f"INV-{TAG}" and full["invoice_group_size"] == 3 and full["bill_date"] == TODAY
        assert full["challan_refs"] and full["challan_refs"][0]["company_challan_no"].endswith(TAG)
    for c in w["c"]:
        assert ok(s.get(f"{BASE_URL}/api/challans/{c['id']}"), "challan")["challan"]["status"] == "converted"
    view = ok(s.get(f"{IG}/{g['invoice_group_id']}"), "view")
    assert len(view["parts"]) == 3 and view["group"]["grand_total"] == 5770 and view["group"]["hidden_bills"] == 0
    w["group"] = g


def test_same_invoice_or_challan_never_twice(w):
    s, pid = w["s"], w["party"]["id"]
    again = s.post(f"{IG}/create", json={"party_id": pid, "challan_ids": [w["late"]["id"]], "bill_date": TODAY, "supplier_invoice_no": f"inv-{TAG}"})
    assert again.status_code == 409 and "pehle se" in again.text
    twice = s.post(f"{IG}/create", json={"party_id": pid, "challan_ids": [w["c"][0]["id"]], "bill_date": TODAY, "supplier_invoice_no": f"X-{TAG}"})
    assert twice.status_code == 409
    single = ok(s.post(f"{IG}/create", json={"party_id": pid, "challan_ids": [w["late"]["id"]], "bill_date": TODAY,
                                             "supplier_invoice_no": f"INV2-{TAG}"}), "single")
    assert single["group"]["bills"] == 1
    assert ok(s.get(f"{IG}/open-challans", params={"party_id": pid}), "rows")["challans"] == []


def test_kharcha_counts_challans_once(w):
    """Challan = kharcha on its date; same-amount bill adds 0: each site moves by exactly its own challans."""
    after = site_figures(w["s"])
    b = w["before"]
    assert round(after[SITE_A] - b.get(SITE_A, 0), 2) == 3000 + 1550
    assert round(after[SITE_B] - b.get(SITE_B, 0), 2) == 1220 + 100


def test_site_scoped_user_sees_only_own_site_part(w):
    sup = login_session("ST7301", "9111107302")  # S1 Site Supervisor (one site)
    r = sup.get(f"{IG}/{w['group']['invoice_group_id']}")
    if r.status_code == 403:
        return  # no bill-view right: nothing leaks
    d = ok(r, "scoped view")
    assert {p["site_id"] for p in d["parts"]} <= {SITE_B} and d["group"]["hidden_bills"] >= 1

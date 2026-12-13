"""Pocket 5 (guideline 2026-11-26): Labour Register entries -> one bill, and the owner's direct New Bill switch. Writes only in ST7301."""
import time
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = f"rb{int(time.time()) % 100000}"
LR = f"{BASE_URL}/api/labour-register"
D1, D2 = (date.today() - timedelta(days=3)).isoformat(), (date.today() - timedelta(days=2)).isoformat()


@pytest.fixture(scope="module")
def w():
    s = login_session("ST7301", "9111107301")
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
    cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Kaam {TAG}", "kind": "service", "unit_ids": [unit["id"]]}).json()["category"]
    item = s.post(f"{BASE_URL}/api/items", json={"name": f"Beldar {TAG}", "category_id": cat["id"]}).json()["item"]
    party = s.post(f"{BASE_URL}/api/parties", json={"name": f"Thekedar {TAG}", "party_type": "labour_contractor", "item_category_ids": [cat["id"]],
                                                    "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    site = next(x for x in s.get(f"{BASE_URL}/api/sites").json()["sites"] if x.get("status", "active") == "active")
    def entry(day, full, half, rate=600):
        r = s.post(f"{LR}/entries", json={"entry_date": day, "site_id": site["id"], "party_id": party["id"], "charge_on": "attendance",
                                          "attendance": [{"item_id": item["id"], "day_type": "full", "count": full, "rate": rate},
                                                         {"item_id": item["id"], "day_type": "half", "count": half, "rate": rate}]})
        assert r.status_code == 200, r.text
        return r.json()["entry"]
    e1, e2, late = entry(D1, 4, 2), entry(D2, 3, 0), entry(date.today().isoformat(), 1, 0)
    return {"s": s, "site": site, "party": party, "item": item, "e": [e1, e2], "late": late, "unit": unit["symbol"]}


def bill_body(w, ids, **extra):
    return {"site_id": w["site"]["id"], "party_id": w["party"]["id"], "entry_ids": ids, "bill_date": D2, "contractor_bill_no": f"TK-{TAG}", **extra}


def test_direct_new_bill_is_off_and_only_owner_switches(w):
    s = w["s"]
    state = s.get(f"{LR}/direct-bill").json()
    if state["direct_bill"]:
        s.put(f"{LR}/direct-bill", json={"on": False})
    r = s.post(f"{BASE_URL}/api/bills", json={"bill_date": D2, "bill_type": "labour_bill", "site_id": w["site"]["id"], "party_id": w["party"]["id"],
                                            "party_type": "labour_contractor", "line_items": [{"item_name": "x", "quantity": 1, "rate": 1, "amount": 1}],
                                            "subtotal": 1, "total_amount": 1, "grand_total": 1})
    assert r.status_code == 409 and "New Bill band" in r.text
    checker = login_session("ST7301", "9111107303")
    assert checker.put(f"{LR}/direct-bill", json={"on": True}).status_code == 403
    on = s.put(f"{LR}/direct-bill", json={"on": True}).json()
    assert on["direct_bill"] is True and on["can_change"] is True
    assert s.put(f"{LR}/direct-bill", json={"on": False}).json()["direct_bill"] is False


def test_entries_become_one_bill(w):
    s, (e1, e2) = w["s"], w["e"]
    r = s.post(f"{LR}/bill", json=bill_body(w, [e1["id"], e2["id"]], gst_percent=5))
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    w["bill"] = bill
    assert bill["total_amount"] == e1["total_amount"] + e2["total_amount"] == 3000 + 1800
    assert bill["gst_amount"] == 240.0 and bill["grand_total"] == 5040.0 and bill["bill_type"] == "labour_bill"
    assert [r_["entry_no"] for r_ in bill["register_refs"]] == [e1["entry_no"], e2["entry_no"]]
    lines = {(l["item_name"], l["rate"]): l for l in bill["line_items"]}
    full = lines[(f"Beldar {TAG} · Poora din", 600.0)]
    half = lines[(f"Beldar {TAG} · Aadha din", 600.0)]
    assert full["quantity"] == 7 and full["amount"] == 4200 and half["quantity"] == 1 and half["amount"] == 600
    got = s.get(f"{BASE_URL}/api/bills/{bill['id']}").json()["bill"]
    assert got["register_entry_ids"] == [e1["id"], e2["id"]] and got["supplier_invoice_no"] == f"TK-{TAG}"
    listed = s.get(f"{LR}/entries", params={"party_id": w["party"]["id"], "billed": "true"}).json()
    assert {x["id"]: x["bill_no"] for x in listed["entries"]} == {e1["id"]: bill["bill_no"], e2["id"]: bill["bill_no"]}
    assert listed["totals"]["billed"] == 4800


def test_billed_entries_are_locked_and_never_billed_twice(w):
    s, (e1, _) = w["s"], w["e"]
    assert s.post(f"{LR}/entries/{e1['id']}/cancel", json={"reason": "galti"}).status_code == 409
    body = {"entry_date": D1, "site_id": w["site"]["id"], "party_id": w["party"]["id"], "charge_on": "attendance",
            "attendance": [{"item_id": w["item"]["id"], "day_type": "full", "count": 9, "rate": 600}]}
    assert s.put(f"{LR}/entries/{e1['id']}", json=body).status_code == 409
    before = s.get(f"{BASE_URL}/api/bills", params={"party_id": w["party"]["id"]}).json()["bills"]
    again = s.post(f"{LR}/bill", json=bill_body(w, [e1["id"]]))
    assert again.status_code == 409
    assert len(s.get(f"{BASE_URL}/api/bills", params={"party_id": w["party"]["id"]}).json()["bills"]) == len(before) == 1


def test_entry_after_bill_date_cannot_be_billed_and_claim_is_released(w):
    s = w["s"]
    r = s.post(f"{LR}/bill", json=bill_body(w, [w["late"]["id"]]))
    assert r.status_code == 409
    fresh = s.get(f"{LR}/entries/{w['late']['id']}").json()["entry"]
    assert not fresh.get("bill_id") and not fresh.get("bill_no")
    done = s.post(f"{LR}/bill", json=bill_body(w, [w["late"]["id"]], bill_date=date.today().isoformat(), contractor_bill_no=f"TK-{TAG}-late"))
    assert done.status_code == 200, done.text  # the journey ends billed: no unbilled test entry is left behind


def test_register_bill_amount_cannot_be_rewritten(w):
    s, bill = w["s"], w["bill"]
    payload = {k: bill[k] for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "line_items", "subtotal", "total_amount",
                                    "gst_percent", "gst_amount", "tax_amount", "discount_amount", "transport_charge", "labour_charge", "other_charge")}
    payload["line_items"] = [{**l, "rate": l["rate"] + 100, "amount": round(l["quantity"] * (l["rate"] + 100), 2),
                              "total_amount": round(l["quantity"] * (l["rate"] + 100), 2)} for l in payload["line_items"]]
    total = round(sum(l["amount"] for l in payload["line_items"]), 2)
    payload.update(subtotal=total, total_amount=total, grand_total=total, gst_percent=0, gst_amount=0, tax_amount=0)
    r = s.put(f"{BASE_URL}/api/bills/{bill['id']}", json=payload)
    assert r.status_code == 409 and "Labour Register se bana bill" in r.text, r.text
    assert s.get(f"{BASE_URL}/api/bills/{bill['id']}").json()["bill"]["grand_total"] == 5040.0


def test_register_bill_reaches_bill_checking(w):
    pending = w["s"].get(f"{BASE_URL}/api/checking/pending", params={"module": "bills", "newest": "true"}).json()   # ST7301 has 500+ waiting bills: newest first
    assert w["bill"]["id"] in [x["id"] for x in pending["entries"]]


def test_register_bill_has_no_linked_adjustment(w):
    bill = w["bill"]
    line = {**bill["line_items"][0], "quantity": 1, "amount": bill["line_items"][0]["rate"], "total_amount": bill["line_items"][0]["rate"]}
    r = w["s"].post(f"{BASE_URL}/api/bills", json={"bill_date": D2, "bill_type": bill["bill_type"], "site_id": bill["site_id"], "party_id": bill["party_id"],
                                                  "party_type": bill["party_type"], "adjustment_of_bill_id": bill["id"], "correction_reason": "test adj",
                                                  "line_items": [line], "subtotal": line["amount"], "total_amount": line["amount"], "grand_total": line["amount"]})
    assert r.status_code == 409 and "adjustment nahi banta" in r.text, r.text

"""Pocket 10 follow-up, public URL, throwaway company ST7301 only.
The Audit switch of a challan stays on the bill made from it, and a bill edit keeps / changes the switch only as asked.
Leaves two TEST challans and two TEST bills waiting for the checker: pass them with tests/tools/st7301_checker_pass.py (ids are printed)."""
import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
KEEP = ("bill_date", "bill_type", "site_id", "party_id", "party_type", "source_challan_id", "line_items", "subtotal", "discount_type", "discount_value", "discount_amount",
        "transport_charge", "labour_charge", "other_charge", "gst_percent", "gst_amount", "tax_amount", "total_amount", "grand_total", "due_date", "remarks", "supplier_invoice_no",
        "withholding_amount", "retention_amount")


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def made(reply, what):
    assert reply.status_code == 200, f"{what}: {reply.status_code} {reply.text[:300]}"
    return reply.json()


@pytest.fixture(scope="module")
def masters(owner):
    party = next(p for p in get(owner, "/api/parties", search="TEST P10 TDS Supplier", limit=20)["data"] if p["name"] == "TEST P10 TDS Supplier")
    items = get(owner, "/api/items", search="TEST P10 Cement", limit=20)
    item = next(i for i in (items if isinstance(items, list) else items.get("items") or items.get("data") or []) if i["name"] == "TEST P10 Cement")
    return {"party": party["id"], "item": item}


def bill_from_challan(owner, masters, label, switch):
    """A challan of 1,000 without GST; `switch` is its Audit switch (None = not sent). Returns the bill made from it."""
    body = {"challan_date": TODAY, "site_id": SITE, "party_id": masters["party"], "party_type": "supplier", "company_challan_no": f"P10S-{label}-{TAG}", "vehicle_no": "UP32 TS 1010",
            "remarks": f"TEST P10 switch {label} {TAG}", "grand_total": 1000,
            "line_items": [{"item_id": masters["item"]["id"], "item_name": masters["item"]["name"], "unit": "bag", "quantity": 10, "rate": 100, "amount": 1000}]}
    if switch is not None:
        body["is_audit"] = switch
    challan = made(owner.post(f"{BASE_URL}/api/challans", json=body, timeout=110), "challan")["challan"]
    made(owner.post(f"{BASE_URL}/api/challans/{challan['id']}/approve", timeout=110), "approve")
    bill = made(owner.post(f"{BASE_URL}/api/bills/invoice-group/create", json={"party_id": masters["party"], "challan_ids": [challan["id"]], "bill_date": TODAY,
                           "supplier_invoice_no": f"P10SINV-{label}-{TAG}", "remarks": f"TEST P10 switch {label} {TAG}"}, timeout=110), "invoice")["bills"][0]
    print(f"left for the checker: challans:{challan['id']} bills:{bill['id']}")
    return get(owner, f"/api/bills/{bill['id']}")["bill"]


def edit(owner, bill, **change):
    full = get(owner, f"/api/bills/{bill['id']}")["bill"]
    r = owner.put(f"{BASE_URL}/api/bills/{bill['id']}", json={**{k: full[k] for k in KEEP if full.get(k) is not None}, **change}, timeout=110)
    assert r.status_code == 200, f"bill edit: {r.status_code} {r.text[:300]}"
    return get(owner, f"/api/bills/{bill['id']}")["bill"]


def test_challan_audit_switch_stays_on_its_bill(owner, masters):
    on = bill_from_challan(owner, masters, "ON", True)
    assert on.get("is_audit") is True, on.get("is_audit")
    assert (on["grand_total"], on.get("gst_amount") or 0) == (1000, 0)


def test_bill_edit_keeps_the_switch_unless_it_is_sent(owner, masters):
    off = bill_from_challan(owner, masters, "OFF", None)
    assert not off.get("is_audit"), off.get("is_audit")          # no GST, no switch: not In Audit
    kept = edit(owner, off, remarks=f"TEST P10 switch OFF {TAG} edited")
    assert not kept.get("is_audit") and kept["grand_total"] == 1000, kept.get("is_audit")
    turned_on = edit(owner, off, is_audit=True)
    assert turned_on.get("is_audit") is True
    still_on = edit(owner, off, remarks=f"TEST P10 switch OFF {TAG} edited twice")   # a save without the switch keeps it ON
    assert still_on.get("is_audit") is True
    turned_off = edit(owner, off, is_audit=False)
    assert turned_off.get("is_audit") is False
    assert (turned_off["grand_total"], turned_off["checked_status"]) == (1000, "unchecked")


def test_tds_deposit_refusals_say_it_in_plain_words_and_write_nothing(owner, masters):
    bill = edit(owner, bill_from_challan(owner, masters, "WORDS", None), withholding_amount=30, is_audit=True)
    assert (bill["withholding_amount"], bill["party_liability_amount"], bill["checked_status"]) == (30, 970, "unchecked")
    bank = get(owner, "/api/bank-accounts", limit=200)["accounts"][0]["id"]
    yesterday = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=1)).isoformat()

    def deposit(amount, day=TODAY):
        return owner.post(f"{BASE_URL}/api/supplier-settlements/bills/{bill['id']}/withholding-remittances", timeout=110,
                          json={"effective_date": day, "amount": amount, "reason": "TEST p10 words", "bank_account_id": bank, "reference": f"P10W-{TAG}"})

    for reply, code, said in ((deposit(10, yesterday), 400, "Individual TDS deposit date cannot be before the bill date"),
                              (deposit(31), 409, "Individual TDS deposit is more than the Individual TDS still to deposit on this bill"),
                              (deposit(10), 409, "This bill is waiting in Checking. Get it checked, then deposit its Individual TDS")):
        assert reply.status_code == code and reply.json()["detail"] == said, f"{reply.status_code} {reply.text[:200]}"
    position = get(owner, f"/api/supplier-settlements/bills/{bill['id']}/position")
    assert (position["position"]["withholding_remitted"], position["position"]["withholding_due"], len(position.get("remittances") or [])) == (0, 30, 0)

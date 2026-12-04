"""Iter 370: Checking golden rule, Phase 2, pocket 2.5 Stock (writes TEST challans in ST7301; ~70 s, two 31 s reviews).

A final Rejected challan's material leaves site stock (balance and the stock ledger) but its receipt stays visible, named Rejected.
Correcting it (Edit) brings the material back and sends it to Checking again. If the material already has later use at the site
(from the receipt's date on, site stock would no longer hold it), the final Reject waits (409) and the entry stays in 2nd Opinion.
Challan A carries the shared S1 cement; challan B a TEST item whose site stock is consumed down to 1 before the Reject.
A Stock entry of its own leaves stock the same way: a final Rejected issue (consumption C) gives its bag back, a final Rejected
plus adjustment (D) takes its bag out again."""
import asyncio
import os
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

from auth_session_helper import BASE_URL, login_session
from rejected_rule import RULE_ON

API = f"{BASE_URL}/api"
SITE, PARTY = "4784f552-7518-428b-9b16-f7ef423f3cf7", "101cb9b7-5fcb-400c-b10c-8235692b0de5"
ITEM = {"item_id": "7d4d4673-4456-48fe-b346-6f8f71e133a4", "item_name": "S1 Cement 53 230741", "unit": "bag230741"}
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
load_dotenv("/app/backend/.env")


def _db(call):
    async def run():
        return await call(AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]])
    return asyncio.run(run())


def qty(item=ITEM):
    async def read(db):
        row = await db.inventory_stock.find_one({"site_id": SITE, "item_id": item["item_id"], "wp_stage_id": None}, {"_id": 0, "quantity": 1})
        return row["quantity"] if row else 0
    return _db(read)


def kept_item(owner):
    """One kept TEST item in the cement's category (so the supplier may carry it)."""
    async def find(db):
        cement = await db.items.find_one({"id": ITEM["item_id"]}, {"_id": 0})
        made = await db.items.find_one({"company_id": cement["company_id"], "name": "TEST RJ stock item"}, {"_id": 0, "id": 1})
        return cement, made
    cement, made = _db(find)
    if not made:
        r = owner.post(f"{API}/items", json={"name": "TEST RJ stock item", "unit": ITEM["unit"], "category_id": cement.get("category_id")})
        assert r.status_code == 200, r.text
        cement, made = _db(find)
    return {"item_id": made["id"], "item_name": "TEST RJ stock item", "unit": ITEM["unit"]}


def receipt(challan_id):
    return _db(lambda db: db.stock_transactions.find_one({"source_challan_id": challan_id}, {"_id": 0}))


def body(quantity, words, item=ITEM):
    return {"challan_date": TODAY, "site_id": SITE, "party_id": PARTY, "party_type": "supplier",
            "company_challan_no": f"TEST RJ STOCK {words} {uuid.uuid4().hex[:6]}",
            "line_items": [{**item, "quantity": quantity, "rate": 1, "amount": quantity}], "grand_total": quantity}


def decide(person, picks, status="rejected"):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        assert person.post(f"{API}/checking/{module}/{eid}/open", json={"page_session_id": sid}).status_code == 200
    time.sleep(31)
    return [person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": status, "checkbox_confirmed": True,
            "comment": "TEST RJ stock pocket 2.5"}) for module, eid in picks]


@pytest.fixture(scope="module")
def flow():
    owner, first, second = (login_session("ST7301", p) for p in ("9111107301", "9111107303", "9111107304"))
    other = kept_item(owner)
    made = []
    for quantity, words, item in ((2, "A", ITEM), (3, "B", other)):
        r = owner.post(f"{API}/challans", json=body(quantity, words, item))
        assert r.status_code == 200, r.text
        made.append(r.json()["challan"]["id"])
    a, b = made
    used = owner.post(f"{API}/inventory/consumption", json={"consumption_date": TODAY, "site_id": SITE,
                      "items": [{**other, "quantity": qty(other) - 1, "wp_stage_id": None}], "remarks": "TEST RJ stock: later use of challan B"})
    assert used.status_code == 200, used.text
    c = owner.post(f"{API}/inventory/consumption", json={"consumption_date": TODAY, "site_id": SITE,
                   "items": [{**ITEM, "quantity": 1, "wp_stage_id": None}], "remarks": "TEST RJ stock: issue C to reject"})
    d = owner.post(f"{API}/inventory/adjustment", json={"adjustment_date": TODAY, "site_id": SITE, "adjustment_type": "increase",
                   "items": [{**ITEM, "quantity": 1, "rate": 1, "wp_stage_id": None}], "remarks": "TEST RJ stock: plus D to reject"})
    assert c.status_code == 200 and d.status_code == 200, (c.text, d.text)
    c, d = (r.json().get("consumption") or r.json().get("adjustment") or r.json() for r in (c, d))
    picks = [("challans", a), ("challans", b), ("stock_transactions", c["id"]), ("stock_transactions", d["id"])]
    start = qty()
    firsts = decide(first, picks)
    finals = decide(second, picks)
    return dict(owner=owner, second=second, a=a, b=b, c=c, d=d, start=start, firsts=firsts, finals=finals, after_reject=qty())


def test_stock_switched_on():
    assert "stock_transactions" in RULE_ON


def test_first_reject_goes_to_second_opinion(flow):
    assert [r.json().get("checked_status") for r in flow["firsts"]] == ["flagged"] * 4


def test_final_reject_takes_material_out_of_stock(flow):
    final_a, final_b, final_c, final_d = flow["finals"]
    assert final_c.status_code == 200 and final_c.json()["checked_status"] == "rejected", final_c.text
    assert final_d.status_code == 200 and final_d.json()["checked_status"] == "rejected", final_d.text
    assert final_a.status_code == 200 and final_a.json()["checked_status"] == "rejected", final_a.text
    assert final_b.status_code == 409 and "Final Reject tab tak ruka hai" in final_b.json()["detail"], final_b.text
    # challan A's 2 bags and plus D's 1 bag leave, issue C's 1 bag comes back; B (used) still counts
    assert round(flow["start"] - flow["after_reject"], 4) == 2
    row = receipt(flow["a"])
    assert row["checked_status"] == "rejected" and row["source_rejected"] is True and row["items"]   # kept visible, not deleted


def test_used_material_keeps_entry_in_second_opinion(flow):
    doc = flow["owner"].get(f"{API}/challans/{flow['b']}").json()["challan"]
    assert doc["checked_status"] == "flagged"
    assert not receipt(flow["b"]).get("source_rejected")


def test_rejected_receipt_out_of_ledger_but_listed(flow):
    ledger = flow["owner"].get(f"{API}/inventory/stock-ledger/{ITEM['item_id']}", params={"site_id": SITE})
    assert ledger.status_code == 200, ledger.text
    assert receipt(flow["a"])["id"] not in str(ledger.json())
    listed = flow["owner"].get(f"{API}/inventory/transactions", params={"site_id": SITE, "checked_status": "rejected", "limit": 100})
    assert listed.status_code == 200 and receipt(flow["a"])["id"] in str(listed.json())


def test_correction_brings_material_back(flow):
    owner = flow["owner"]
    r = owner.put(f"{API}/challans/{flow['a']}", json={**body(2, "A fixed"), "correction_reason": "TEST correction after reject"})
    assert r.status_code == 200, r.text
    assert round(qty() - flow["after_reject"], 4) == 2
    row = receipt(flow["a"])
    assert row["checked_status"] == "unchecked" and "source_rejected" not in row
    doc = owner.get(f"{API}/challans/{flow['a']}").json()["challan"]
    assert doc["checked_status"] == "unchecked"


def test_second_opinion_can_still_approve_used_entry(flow):
    r = flow["second"].post(f"{API}/checking/challans/{flow['b']}/verify",
                            json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST RJ stock approve"})
    assert r.status_code == 200 and r.json()["checked_status"] == "checked", r.text


def test_rejected_stock_entries_leave_the_ledger(flow):
    ledger = str(flow["owner"].get(f"{API}/inventory/stock-ledger/{ITEM['item_id']}", params={"site_id": SITE}).json())
    assert flow["c"]["id"] not in ledger and flow["d"]["id"] not in ledger

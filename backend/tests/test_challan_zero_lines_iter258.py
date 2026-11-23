"""Challan -> Bill with empty (0 quantity) challan lines (owner examples 2026-11-24).

A 0-quantity line never blocks the lines that do have material; a challan with nothing to bill stays blocked;
one challan can become several small bills that add up exactly; the material that came in on the challan is never received a second time.

In-process against the preview database, test company WA2606. Entries made here stay in that fictional company (no deletes)."""
import os
import sys
import uuid

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER = "WA2606", "9111102606"


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def world(loop):
    async def build():
        company = await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1})
        cid = company["id"]
        user = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        head = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
        site = await raw_db.sites.find_one({"company_id": cid, "name": "WK Site A"}, {"_id": 0, "id": 1})
        party = await raw_db.parties.find_one({"company_id": cid, "name": "WK Supplier"}, {"_id": 0, "id": 1})
        item = await raw_db.items.find_one({"company_id": cid, "name": "OPC WK"}, {"_id": 0, "id": 1})
        return {"cid": cid, "head": head, "site": site["id"], "party": party["id"], "item": item["id"]}
    data = loop.run_until_complete(build())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    data["call"] = lambda method, path, **kw: loop.run_until_complete(client.request(method, "/api" + path, headers=data["head"], **kw))
    data["count"] = lambda coll, query: loop.run_until_complete(raw_db[coll].count_documents({"company_id": data["cid"], **query}))
    yield data
    loop.run_until_complete(client.aclose())


def challan(world, lines, **charges):
    """An approved challan; lines = [(quantity, rate), ...] of the same test item."""
    body = {"challan_date": "2026-11-20", "site_id": world["site"], "party_id": world["party"], "party_type": "supplier",
            "company_challan_no": f"ZL-{uuid.uuid4().hex[:8]}", "confirm_duplicate": True,
            "line_items": [{"item_id": world["item"], "item_name": "OPC WK", "unit": "bgwk", "quantity": q, "rate": r, "amount": q * r} for q, r in lines], **charges}
    r = world["call"]("POST", "/challans", json=body)
    assert r.status_code == 200, r.text
    cid_ = r.json()["challan"]["id"]
    assert world["call"]("POST", f"/challans/{cid_}/approve").status_code == 200
    return cid_


def convert(world, challan_id, quantities=None):
    body = {"bill_date": "2026-11-21", **({"quantities": [{"line_index": i, "quantity": q} for i, q in quantities]} if quantities is not None else {})}
    return world["call"]("POST", f"/challans/{challan_id}/convert-to-bill", json=body)


def test_one_challan_two_small_bills_with_an_empty_line(world):
    """0 piece on one line, 2 piece x Rs 10 on the next, Rs 2 freight: one piece now = Rs 11, the other later = Rs 11."""
    cid_ = challan(world, [(0, 10), (2, 10)], transport_charge=2)
    stock_before = world["count"]("stock_transactions", {})
    first = convert(world, cid_, [(1, 1)])
    assert first.status_code == 200, first.text
    assert first.json()["bill"]["grand_total"] == 11 and first.json()["bill"]["transport_charge"] == 1
    assert first.json()["remaining_quantities"] == [0, 1]
    assert world["call"]("GET", f"/challans/{cid_}").json()["challan"]["status"] == "partially_invoiced"
    second = convert(world, cid_)                       # "all remaining": the empty line is simply skipped
    assert second.status_code == 200, second.text
    bill = second.json()["bill"]
    assert bill["grand_total"] == 11 and bill["transport_charge"] == 1 and [l["quantity"] for l in bill["line_items"]] == [1]
    assert second.json()["remaining_quantities"] == [0, 0]
    assert world["call"]("GET", f"/challans/{cid_}").json()["challan"]["status"] == "converted"
    assert first.json()["bill"]["source_challan_id"] == bill["source_challan_id"] == cid_      # both stay tied to the challan
    assert world["count"]("stock_transactions", {}) == stock_before                             # no second receipt of the same material
    assert convert(world, cid_).status_code == 400                                              # nothing left to bill


def test_empty_line_between_two_good_lines(world):
    """2 x Rs 150, then 0, then 1 x Rs 200, Rs 50 freight, no tax or discount: Rs 500 material + Rs 50 freight = Rs 550."""
    cid_ = challan(world, [(2, 150), (0, 0), (1, 200)], transport_charge=50)
    r = convert(world, cid_)
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    assert (bill["total_amount"], bill["transport_charge"], bill["grand_total"]) == (500, 50, 550)
    assert [(l["quantity"], l["amount"]) for l in bill["line_items"]] == [(2, 300), (1, 200)]
    assert r.json()["remaining_quantities"] == [0, 0, 0]


def test_challan_with_nothing_to_bill_stays_blocked(world):
    cid_ = challan(world, [(0, 10), (0, 0)])
    bills_before = world["count"]("bills", {"source_challan_id": cid_})
    for quantities in (None, [], [(0, 0)], [(0, 1)]):
        r = convert(world, cid_, quantities)
        assert r.status_code in (400, 409, 422), r.text
    assert world["count"]("bills", {"source_challan_id": cid_}) == bills_before == 0
    assert world["call"]("GET", f"/challans/{cid_}").json()["challan"]["status"] == "approved"


def test_tax_and_remaining_quantity_follow_earlier_bills(world):
    """3 x Rs 100 with 18% GST (Rs 54) and one empty line: bills of 1 and 2 pieces carry Rs 18 and Rs 36 tax; nothing can be billed twice."""
    cid_ = challan(world, [(3, 100), (0, 100)], gst_percent=18, gst_amount=54)
    first = convert(world, cid_, [(0, 1)])
    assert first.status_code == 200, first.text
    assert (first.json()["bill"]["gst_amount"], first.json()["bill"]["grand_total"]) == (18, 118)
    assert first.json()["remaining_quantities"] == [2, 0]
    assert convert(world, cid_, [(0, 3)]).status_code == 409          # more than what is left
    assert convert(world, cid_, [(1, 1)]).status_code == 409          # the empty line has nothing to bill
    second = convert(world, cid_, [(0, 2)])
    assert second.status_code == 200, second.text
    assert (second.json()["bill"]["gst_amount"], second.json()["bill"]["grand_total"]) == (36, 236)
    assert second.json()["remaining_quantities"] == [0, 0]

"""Kai challan, ek invoice: a challan failing in the MIDDLE of a group undoes the bills already made for the
earlier challans (one save). In-process against the preview database, test company WA2606 (fictional).
The good challan ends billed; the empty challan (nothing to bill) stays approved, as in test_challan_zero_lines_iter258."""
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
TAG = uuid.uuid4().hex[:8]


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def world(loop):
    async def build():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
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
    data["one"] = lambda coll, query: loop.run_until_complete(raw_db[coll].find_one(query, {"_id": 1}))
    yield data
    loop.run_until_complete(client.aclose())


def challan(world, quantity, rate):
    body = {"challan_date": "2026-11-20", "site_id": world["site"], "party_id": world["party"], "party_type": "supplier",
            "company_challan_no": f"RB-{TAG}-{uuid.uuid4().hex[:4]}", "confirm_duplicate": True,
            "line_items": [{"item_id": world["item"], "item_name": "OPC WK", "unit": "bgwk", "quantity": quantity, "rate": rate, "amount": quantity * rate}]}
    r = world["call"]("POST", "/challans", json=body)
    assert r.status_code == 200, r.text
    made = r.json()["challan"]
    assert world["call"]("POST", f"/challans/{made['id']}/approve").status_code == 200
    return made["id"]


def snapshot(world, good):
    return {"bills": world["count"]("bills", {"source_challan_id": good}),
            "invoice": world["count"]("bills", {"supplier_invoice_no": f"RB-INV-{TAG}"}),
            "stock": world["count"]("stock_transactions", {}),
            "party_bills": world["count"]("bills", {"party_id": world["party"]}),
            "audit": world["count"]("audit_logs", {"entity_type": "bill_invoice_group"}),
            "status": world["call"]("GET", f"/challans/{good}").json()["challan"]["status"]}


def test_failure_on_second_challan_undoes_the_first_bill(world):
    good = challan(world, 2, 150)
    empty = challan(world, 0, 10)                      # passes the group checks, fails inside the conversion
    before = snapshot(world, good)
    body = {"party_id": world["party"], "challan_ids": [good, empty], "bill_date": "2026-11-21", "supplier_invoice_no": f"RB-INV-{TAG}"}
    r = world["call"]("POST", "/bills/invoice-group/create", json=body)
    assert r.status_code == 400 and "0 quantity" in r.text, r.text
    assert snapshot(world, good) == before == {**before, "bills": 0, "invoice": 0, "status": "approved"}
    assert loop_free(world)

    # the same invoice number is free again and the good challan bills normally (journey ends billed)
    ok = world["call"]("POST", "/bills/invoice-group/create", json={**body, "challan_ids": [good]})
    assert ok.status_code == 200, ok.text
    assert ok.json()["group"]["bills"] == 1 and ok.json()["group"]["grand_total"] == 300
    assert world["call"]("GET", f"/challans/{good}").json()["challan"]["status"] == "converted"
    assert world["count"]("stock_transactions", {}) == before["stock"]   # material was received with the challan, never again
    assert world["call"]("GET", f"/challans/{empty}").json()["challan"]["status"] == "approved"
    assert loop_free(world)


def loop_free(world):
    lock = world["one"]("business_locks", {"_id": world["cid"]})
    fence = world["one"]("bank_write_fences", {"scope": f"bank-book:{world['cid']}"})
    return lock is None and fence is None

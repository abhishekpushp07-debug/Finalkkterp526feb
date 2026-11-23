"""Party-wise purchased material (Real Stock Status + Work Programme): totals first, then every challan / bill.

The figures come from the same stock receipts Real Stock Status calls "bought", so the two can never disagree and a challan
that is billed later is counted once. In-process against the preview database, test company WA2606 (read-only: nothing is created)."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER = "WA2606", "9111102606"
RECEIPTS = {"grn_receive": "challan", "bill_receive": "bill"}


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def world(loop):
    async def build():
        company = await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1})
        user = await raw_db.users.find_one({"company_id": company["id"], "phone": OWNER}, {"_id": 0})
        head = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": company["id"], "pv": user.get("pin_version", 0)})}
        rows = await raw_db.stock_transactions.find({"company_id": company["id"], "txn_type": {"$in": list(RECEIPTS)}}, {"_id": 0}).to_list(None)
        return {"cid": company["id"], "head": head, "rows": rows}
    data = loop.run_until_complete(build())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    data["get"] = lambda path, head=None, **params: loop.run_until_complete(client.get("/api/wp-reports" + path, headers=data["head"] if head is None else head, params=params))
    yield data
    loop.run_until_complete(client.aclose())


def value_of(rows, keep=lambda row, line: True):
    return round(sum(abs(line.get("quantity") or 0) * (line.get("rate") or 0) for row in rows for line in row.get("items") or [] if keep(row, line)), 2)


def test_totals_equal_the_stock_receipts(world):
    r = world["get"]("/party-purchases")
    assert r.status_code == 200, r.text
    body = r.json()
    assert world["rows"], "WA2606 has purchase receipts"
    assert body["total_value"] == value_of(world["rows"])
    assert body["party_count"] == len(body["parties"]) == len({row.get("party_id") or "" for row in world["rows"] if any(line.get("quantity") for line in row.get("items") or [])})
    assert round(sum(p["total_value"] for p in body["parties"]), 2) == body["total_value"]
    for party in body["parties"]:
        assert party["party_name"] and party["sites"], party
        assert round(sum(i["value"] for i in party["items"]), 2) == party["total_value"]
        for item in party["items"]:
            assert all(site["site"] for site in item["sites"])
            assert round(sum(site["value"] for site in item["sites"]), 2) == item["value"]
            assert round(sum(site["qty"] for site in item["sites"]), 3) == item["qty"]


def test_matches_real_stock_bought_per_item(world):
    """Sum over parties of one material = the "bought" figure Real Stock Status works out from the same receipts."""
    body = world["get"]("/party-purchases").json()
    bought = {}
    for party in body["parties"]:
        for item in party["items"]:
            bought[(item["item"], item["unit"])] = round(bought.get((item["item"], item["unit"]), 0) + item["value"], 2)
    for (name, unit), value in bought.items():
        assert value == value_of(world["rows"], lambda row, line: (line.get("item_name") or line.get("item_id") or "") == name and (line.get("unit") or "nos") == unit)


def test_documents_add_up_to_the_material_line(world):
    body = world["get"]("/party-purchases").json()
    party = body["parties"][0]
    item = party["items"][0]
    r = world["get"]("/party-purchases/documents", party_id=party["party_id"], item=item["item"], unit=item["unit"])
    assert r.status_code == 200, r.text
    docs = r.json()
    assert docs["doc_count"] == len(docs["documents"]) == item["doc_count"]
    assert docs["total_value"] == item["value"] and docs["total_qty"] == item["qty"]
    assert round(sum(d["value"] for d in docs["documents"]), 2) == item["value"]
    by_id = {row.get("source_challan_id") or row.get("source_bill_id"): row for row in world["rows"]}
    for doc in docs["documents"]:
        row = by_id[doc["source_id"]]
        assert doc["source"] == RECEIPTS[row["txn_type"]] and doc["doc_no"] == row["txn_no"] and doc["date"] == row["txn_date"] and doc["site"]


def test_site_and_date_filters_narrow_the_same_receipts(world):
    site = world["rows"][0]["site_id"]
    day = sorted(row["txn_date"] for row in world["rows"])[0]
    one_site = world["get"]("/party-purchases", site_ids=site).json()
    assert one_site["total_value"] == value_of(world["rows"], lambda row, line: row["site_id"] == site)
    assert all(s["site_id"] == site for p in one_site["parties"] for i in p["items"] for s in i["sites"])
    one_day = world["get"]("/party-purchases", date_from=day, date_to=day).json()
    assert one_day["total_value"] == value_of(world["rows"], lambda row, line: row["txn_date"] == day)


def test_other_company_site_is_refused_or_empty(world):
    r = world["get"]("/party-purchases", site_ids="not-a-site-of-this-company")
    assert r.status_code in (200, 403)
    if r.status_code == 200:
        assert r.json()["parties"] == [] and r.json()["total_value"] == 0


def test_needs_sign_in(world):
    assert world["get"]("/party-purchases", head={}).status_code in (401, 403)

"""Audit A06: a bill / challan / payment detail reads its site, party and source challan only inside the same company.
A reference that points into another company shows as missing (None), never the other company's name.
In-process; two fictional preview companies (WA2606, FU1750). The two broken rows are temporary, marked deleted,
and removed by id at the end."""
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

TAG = f"TEST279-A06-{uuid.uuid4().hex[:6]}"


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def w(loop):
    async def setup():
        mine = (await raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1}))["id"]
        other = (await raw_db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": mine, "phone": "9111102606"}, {"_id": 0})
        site = await raw_db.sites.find_one({"company_id": mine}, {"_id": 0, "id": 1, "name": 1})
        far_site = await raw_db.sites.find_one({"company_id": other}, {"_id": 0, "id": 1, "name": 1})
        far_party = await raw_db.parties.find_one({"company_id": other}, {"_id": 0, "id": 1, "name": 1})
        far_challan = await raw_db.challans.find_one({"company_id": other}, {"_id": 0, "id": 1, "challan_no": 1})
        bill = {"id": f"{TAG}-bill", "company_id": mine, "site_id": site["id"], "party_id": far_party["id"], "source_challan_id": far_challan["id"],
                "bill_no": TAG, "bill_date": "2026-11-27", "grand_total": 0, "is_deleted": True, "remarks": TAG}
        challan = {"id": f"{TAG}-challan", "company_id": mine, "site_id": site["id"], "party_id": far_party["id"], "challan_no": TAG,
                   "challan_date": "2026-11-27", "is_deleted": True, "remarks": TAG}
        await raw_db.bills.insert_one(dict(bill))
        await raw_db.challans.insert_one(dict(challan))
        token = create_access_token({"user_id": owner["id"], "company_id": mine, "pv": owner.get("pin_version", 0)})
        return {"h": {"Authorization": f"Bearer {token}"}, "site": site, "far_site": far_site, "far_party": far_party, "far_challan": far_challan}
    data = loop.run_until_complete(setup())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    data["get"] = lambda path: loop.run_until_complete(client.get("/api" + path, headers=data["h"]))
    try:
        yield data
    finally:
        loop.run_until_complete(raw_db.bills.delete_one({"id": f"{TAG}-bill"}))
        loop.run_until_complete(raw_db.challans.delete_one({"id": f"{TAG}-challan"}))
        loop.run_until_complete(client.aclose())


def test_bill_detail_never_shows_another_companys_names(w):
    r = w["get"](f"/bills/{TAG}-bill")
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    assert bill["site_name"] == w["site"]["name"]                # own site still named
    assert bill["party_name"] is None and bill["source_challan_no"] is None
    assert w["far_party"]["name"] not in r.text and w["far_challan"]["challan_no"] not in r.text


def test_challan_detail_never_shows_another_companys_party(w):
    r = w["get"](f"/challans/{TAG}-challan")
    assert r.status_code == 200, r.text
    challan = r.json()["challan"]
    assert challan["site_name"] == w["site"]["name"] and challan["party_name"] is None
    assert w["far_party"]["name"] not in r.text


def test_valid_rows_keep_their_labels(w):
    r = w["get"]("/bills?limit=5")
    assert r.status_code == 200, r.text
    rows = r.json()["bills"]
    assert rows and all(b.get("site_name") for b in rows if b.get("site_id"))

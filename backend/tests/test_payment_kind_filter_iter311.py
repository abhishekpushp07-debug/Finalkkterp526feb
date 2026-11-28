"""Pocket 20 (2026-11-28): Payments list kind filter. Read only, in-process, ST7301."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        kinds = {k: await raw_db.payments.count_documents({"company_id": cid, "payment_kind": k}) for k in ("payment_tds", "tds_only")}
        total = await raw_db.payments.count_documents({"company_id": cid})
        return {"cid": cid, "kinds": kinds, "total": total,
                "h": {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["get"] = lambda **params: LOOP.run_until_complete(client.get("/api/payments", headers=data["h"], params={"limit": 500, **params}))
    yield data
    LOOP.run_until_complete(client.aclose())


def rows(st, **params):
    r = st["get"](**params)
    assert r.status_code == 200, r.text
    return r.json()


def test_each_kind_lists_only_its_entries_and_the_three_add_up(st):
    every = rows(st)
    assert every["total"] == st["total"]
    got = {k: rows(st, payment_kind=k) for k in ("payment", "payment_tds", "tds_only")}
    assert {k: got[k]["total"] for k in ("payment_tds", "tds_only")} == st["kinds"]
    assert sum(g["total"] for g in got.values()) == every["total"]
    assert all((p.get("payment_kind") or "payment") == k for k, g in got.items() for p in g["payments"])
    assert any(p["amount"] < 0 for p in got["payment_tds"]["payments"])   # a cancel shows with its own kind


def test_kind_filter_works_with_the_other_filters_and_refuses_a_wrong_kind(st):
    party = rows(st, payment_kind="tds_only")["payments"][0]["party_id"]
    both = rows(st, payment_kind="tds_only", party_id=party, checked_status="unchecked")
    assert all(p["party_id"] == party and p["checked_status"] == "unchecked" and p["payment_kind"] == "tds_only" for p in both["payments"])
    r = st["get"](payment_kind="govt")
    assert r.status_code == 400 and "payment_kind" in r.text

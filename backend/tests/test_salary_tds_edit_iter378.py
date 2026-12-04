"""Iter 378: Phase 6 — Edit of a Salary TDS deposit (ST7301; edits one kept TEST deposit and puts its values back; ~10 s).

Date / bank / challan reference / remarks change; lines stay; back to Checking; no future date, not before the salary month end;
a reference used by another live deposit from the same bank -> 409; a cancelled deposit or a cancel entry is not edited."""
import asyncio
import os

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
load_dotenv("/app/backend/.env")


def rows():
    async def read():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        co = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
        return await db.salary_tds_deposits.find({"company_id": co["id"], "is_deleted": {"$ne": True}}, {"_id": 0}).sort("created_at", 1).to_list(500)
    return asyncio.run(read())


@pytest.fixture(scope="module")
def env():
    found = rows()
    live = [d for d in found if d.get("event_type") == "deposit" and d.get("active") and d.get("checked_status") != "checked"]
    assert len(live) >= 2, "need two live deposits"
    return {"owner": login_session("ST7301", "9111107301"), "a": live[0], "b": next(d for d in live[1:] if d["id"] != live[0]["id"]), "all": found}


def body_of(d, **change):
    return {"deposit_date": d["deposit_date"], "bank_account_id": d["bank_account_id"], "reference": d["reference"], "remarks": d.get("remarks") or "", **change}


def test_edit_and_put_back(env):
    owner, a = env["owner"], env["a"]
    r = owner.put(f"{API}/salary-tds/deposits/{a['id']}", json=body_of(a, remarks="TEST edited remark"))
    assert r.status_code == 200, r.text
    got = r.json()["deposit"]
    assert got["remarks"] == "TEST edited remark" and got["checked_status"] == "unchecked" and got["amount"] == a["amount"] and got["lines"] == a["lines"]
    back = owner.put(f"{API}/salary-tds/deposits/{a['id']}", json=body_of(a))
    assert back.status_code == 200, back.text


def test_bad_dates_and_reused_reference(env):
    owner, a, b = env["owner"], env["a"], env["b"]
    assert owner.put(f"{API}/salary-tds/deposits/{a['id']}", json=body_of(a, deposit_date="2099-01-01")).status_code == 400
    assert owner.put(f"{API}/salary-tds/deposits/{a['id']}", json=body_of(a, deposit_date="2020-01-01")).status_code == 400
    if b["bank_account_id"] == a["bank_account_id"]:
        assert owner.put(f"{API}/salary-tds/deposits/{a['id']}", json=body_of(a, reference=b["reference"])).status_code == 409


def test_cancelled_or_cancel_entry_not_edited(env):
    owner = env["owner"]
    dead = next((d for d in env["all"] if d.get("event_type") == "cancel" or not d.get("active")), None)
    if not dead:
        pytest.skip("no cancelled deposit here")
    assert owner.put(f"{API}/salary-tds/deposits/{dead['id']}", json=body_of(dead)).status_code == 409

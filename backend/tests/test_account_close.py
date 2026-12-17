"""Owner 2026-12-17 (Play Store): Sign out everywhere, a staff account closed only after the Owner's approval, the company closed 30 days
after the Owner asks. Runs only on the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018)."""
import os
import sys
import uuid
from datetime import UTC, datetime, timedelta

import pytest

SCRATCH = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018")
assert SCRATCH.endswith(":27018"), "runs only on the throwaway database"
os.environ["MONGO_URL"], os.environ["DB_NAME"] = SCRATCH, "scratch_account_close"
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import httpx  # noqa: E402

import server  # noqa: E402
from auth import create_access_token, hash_password  # noqa: E402
from deps import raw_db  # noqa: E402
from routers.auth import login_person  # noqa: E402

PIN, NOW = "4321", "2026-11-01T00:00:00+00:00"


async def person(cid: str, owner: bool) -> tuple[str, str]:
    uid, phone = str(uuid.uuid4()), f"9{uuid.uuid4().int % 10**9:09d}"
    await raw_db.users.insert_one({"id": uid, "company_id": cid, "phone": phone, "name": "TEST " + ("owner" if owner else "staff"), "status": "approved",
                                   "assigned_site_ids": [], "created_at": NOW, "rbac_version": 2, "is_owner": owner})
    await raw_db.user_pins.insert_one({"id": f"{cid}:{uid}", "company_id": cid, "user_id": uid, "pin_hash": hash_password(PIN), "failures": 0, "locked_until": None})
    return uid, phone


def head(cid: str, uid: str, pv: int = 0) -> dict:
    return {"Authorization": f"Bearer {create_access_token({'user_id': uid, 'company_id': cid, 'pv': pv})}"}


async def company() -> tuple[str, str, str, str, str]:
    cid, code = str(uuid.uuid4()), f"TA{uuid.uuid4().hex[:4].upper()}"
    await raw_db.companies.insert_one({"id": cid, "name": "TEST Account Close Co", "code": code, "created_at": NOW})
    (owner, _), (staff, phone) = await person(cid, True), await person(cid, False)
    return cid, code, owner, staff, phone


@pytest.mark.asyncio(loop_scope="module")
async def test_sign_out_everywhere() -> None:
    cid, _, owner, _, _ = await company()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        web, other = head(cid, owner), head(cid, owner)
        assert (await c.get("/api/auth/me", headers=other)).status_code == 200
        assert (await c.post("/api/auth/sign-out-all", headers=web)).json() == {"signed_out": True}
        for h in (web, other):
            r = await c.get("/api/auth/me", headers=h)
            assert r.status_code == 401 and "sign out" in r.json()["detail"], r.text
        r = await c.post("/api/owner-app/v1/sign-out", headers=head(cid, owner, 1))
        assert r.json()["signed_out"] and r.json()["pipeline"] == "owner-app/v1"
        assert (await c.get("/api/auth/me", headers=head(cid, owner, 1))).status_code == 401
        ceo = {"Authorization": f"Bearer {create_access_token({'user_id': 'ceo-sitepe-system', 'company_id': 'sitepe-platform', 'is_ceo': True, 'cv': 0})}"}
        await raw_db.ceo_sessions.delete_many({})   # the throwaway database only
        assert (await c.post("/api/auth/sign-out-all", headers=ceo)).json() == {"signed_out": True}
        assert (await c.post("/api/auth/sign-out-all", headers=ceo)).status_code == 401   # R-BUG-554: the CEO's older sessions stop too


@pytest.mark.asyncio(loop_scope="module")
async def test_staff_closed_only_after_owner_approves() -> None:
    cid, code, owner, staff, phone = await company()
    o, s = head(cid, owner), head(cid, staff)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        assert (await c.get("/api/account/close", headers=s)).json()["ask"] is None
        assert (await c.post("/api/account/close", headers=s, json={"pin": "1111", "reason": "x"})).status_code == 403   # wrong PIN
        first = (await c.post("/api/account/close", headers=s, json={"pin": PIN, "reason": "  Naukri  chhod di "})).json()["ask"]
        assert first["status"] == "waiting" and first["reason"] == "Naukri chhod di" and first["kind"] == "staff"
        again = (await c.post("/api/owner-app/v1/account/close", headers=s, json={"pin": PIN})).json()["ask"]
        assert again["id"] == first["id"]   # one open ask, from the website or the app
        assert (await c.get("/api/account/close/requests", headers=s)).status_code == 403   # only the Owner
        waiting = (await c.get("/api/owner-app/v1/account/close/requests", headers=o)).json()["asks"]
        assert [a["id"] for a in waiting] == [first["id"]]
        assert (await c.post(f"/api/account/close/requests/{first['id']}/maybe", headers=o, json={"pin": PIN})).status_code == 404
        assert (await c.post(f"/api/account/close/requests/{first['id']}/approve", headers=o, json={"pin": "0000"})).status_code == 403
        assert (await c.post(f"/api/account/close/requests/{first['id']}/decline", headers=o, json={"pin": PIN})).json()["asks"] == []
        assert (await c.get("/api/auth/me", headers=s)).status_code == 200   # declined: nothing changed
        second = (await c.post("/api/account/close", headers=s, json={"pin": PIN})).json()["ask"]
        assert second["id"] != first["id"]
        await raw_db.account_closures.update_one({"id": second["id"]}, {"$set": {"status": "approving", "decided_by": owner}})   # R-BUG-558: stopped half way
        await raw_db.owner_app_links.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "user_id": staff, "status": "linked"})
        r = await c.post("/api/account/close/cancel", headers=s)   # R-BUG-587: the approval started first, so it wins
        assert r.status_code == 409 and "manzoor" in r.json()["detail"]
        assert (await c.post(f"/api/account/close/requests/{second['id']}/decline", headers=o, json={"pin": PIN})).status_code == 404
        assert (await c.get("/api/account/close/requests", headers=o)).json()["asks"] == []   # the Owner's next look finishes it
        assert (await raw_db.user_pins.find_one({"user_id": staff}))["pin_hash"] is None
        assert (await raw_db.owner_app_links.find_one({"user_id": staff}))["status"] == "unlinked"
        assert (await c.post(f"/api/account/close/requests/{second['id']}/approve", headers=o, json={"pin": PIN})).status_code == 404   # decided once
        log = await raw_db.audit_logs.find_one({"entity_id": second["id"], "action": "approve"}, {"_id": 0})
        assert log["before_data"]["account"] == "approved" and log["after_data"]["account"] == "closed"   # R-BUG-571
        assert (await c.get("/api/auth/me", headers=s)).status_code in (401, 403)
        assert (await raw_db.users.find_one({"id": staff}))["status"] == "closed"
        with pytest.raises(Exception) as refused:
            await login_person(code, phone)
        assert refused.value.status_code == 403 and "band" in refused.value.detail
        assert (await c.get("/api/auth/me", headers=o)).status_code == 200   # the Owner and the company go on


@pytest.mark.asyncio(loop_scope="module")
async def test_company_closes_30_days_after_the_owner_asks() -> None:
    cid, code, owner, staff, phone = await company()
    o, s = head(cid, owner), head(cid, staff)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        assert (await c.get("/api/owner-app/v1/version", headers=s)).json()["company"] == {"name": "TEST Account Close Co", "code": code, "closes_at": None}
        assert (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": "XX0000"})).status_code == 400   # R-BUG-546
        got = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "reason": "Kaam band", "company_code": code.lower()})).json()
        day = datetime.fromisoformat(got["ask"]["closes_at"])
        assert got["ask"]["status"] == "closing" and timedelta(days=29, hours=23) < day - datetime.now(UTC) <= timedelta(days=30)
        assert (await c.get("/api/owner-app/v1/version", headers=s)).json()["company"]["closes_at"] == got["ask"]["closes_at"]
        assert (await c.get("/api/auth/me", headers=s)).status_code == 200   # the 30 days: everything works
        assert (await c.post("/api/account/close/cancel", headers=o)).json()["company"]["closes_at"] is None
        again = await c.post("/api/account/close/cancel", headers=o)   # R-BUG-550: taking back twice gives the same answer
        assert again.status_code == 200 and again.json()["ask"] is None
        await c.post("/api/owner-app/v1/account/close", headers=o, json={"pin": PIN, "company_code": code})
        await raw_db.company_emergency.update_one({"_id": cid}, {"$unset": {"closes_at": ""}})   # R-BUG-559: the lock-row write was lost
        assert (await c.get("/api/account/close", headers=o)).json()["company"]["closes_at"]   # the next look puts it back
        past = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
        await raw_db.company_emergency.update_one({"_id": cid}, {"$set": {"closes_at": past}})   # the 30th day has come (row and ask agree)
        await raw_db.account_closures.update_one({"company_id": cid, "kind": "company", "open": True}, {"$set": {"closes_at": past}})
        for h in (o, s):
            r = await c.get("/api/auth/me", headers=h)
            assert r.status_code == 403 and "band ho chuki" in r.json()["detail"], r.text
        assert (await c.get("/api/auth/alive", headers=o)).status_code == 403
        with pytest.raises(Exception) as refused:
            await login_person(code, phone)
        assert refused.value.status_code == 403 and "band ho chuki" in refused.value.detail
        assert await raw_db.users.count_documents({"company_id": cid, "status": "approved"}) == 2   # nothing deleted
        import emergency_lock
        with pytest.raises(Exception) as phone:   # phone link / open and the CA link use this gate (R-BUG-552 / 570)
            await emergency_lock.refuse_if_locked(cid)
        assert phone.value.status_code == 403


@pytest.mark.asyncio(loop_scope="module")
async def test_one_winner_and_no_stale_closing_day() -> None:
    import company_closing
    import emergency_lock
    from account_staff import NOT_CLOSED, stays_closed
    cid, code, owner, staff, _ = await company()
    o, s = head(cid, owner), head(cid, staff)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        ask = (await c.post("/api/account/close", headers=s, json={"pin": PIN})).json()["ask"]
        assert (await c.post("/api/account/close/cancel", headers=s)).json()["ask"] is None   # waiting: the staff takes it back
        assert (await c.post(f"/api/account/close/requests/{ask['id']}/approve", headers=o, json={"pin": PIN})).status_code == 404
        assert (await c.get("/api/auth/me", headers=s)).status_code == 200
        got = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": code})).json()["ask"]
        assert (await raw_db.company_emergency.find_one({"_id": cid}))["close_ask"] == got["id"]   # the day carries its ask
        assert (await c.post("/api/account/close/cancel", headers=o)).json()["company"]["closes_at"] is None
        await company_closing.set_day(cid, {**got, "closes_at": got["closes_at"]})   # R-BUG-575: a stale recovery wrote the withdrawn day back
        await emergency_lock.refuse_if_locked(cid)   # the next sign-in puts it right
        assert not (await raw_db.company_emergency.find_one({"_id": cid}) or {}).get("closes_at")
        again = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": code})).json()["ask"]
        await raw_db.company_emergency.update_one({"_id": cid}, {"$unset": {"closes_at": ""}})   # R-BUG-559: the lock-row write was lost
        await emergency_lock.refuse_if_locked(cid)   # any sign-in / phone open of the company puts it back
        assert (await raw_db.company_emergency.find_one({"_id": cid}))["closes_at"] == again["closes_at"]
        await c.post("/api/account/close/cancel", headers=o)
    await raw_db.users.update_one({"id": staff}, {"$set": {"status": "closed"}})   # R-BUG-560: closed after the Users screen read it
    with pytest.raises(Exception) as kept:
        stays_closed(await raw_db.users.update_one({"id": staff, "company_id": cid, **NOT_CLOSED}, {"$set": {"status": "approved"}}))
    assert kept.value.status_code == 409 and (await raw_db.users.find_one({"id": staff}))["status"] == "closed"


@pytest.mark.asyncio(loop_scope="module")
async def test_a_take_back_that_stopped_half_way_never_locks_anyone_out() -> None:
    import company_closing
    cid, code, owner, staff, _ = await company()
    o, s = head(cid, owner), head(cid, staff)
    past = "2020-01-01T00:00:00+00:00"
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        a = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": code})).json()["ask"]
        await raw_db.account_closures.update_one({"id": a["id"]}, {"$set": {"status": "cancelling", "closes_at": past}})   # R-BUG-591: stopped before the day was cleared
        await raw_db.company_emergency.update_one({"_id": cid}, {"$set": {"closes_at": past}})   # ... and the day has come
        assert (await c.get("/api/auth/me", headers=s)).status_code == 200   # the session meets the day, the ask says taken back: open
        assert not (await raw_db.company_emergency.find_one({"_id": cid})).get("closes_at")
        b = (await c.post("/api/account/close", headers=o, json={"pin": PIN, "company_code": code})).json()["ask"]
        await company_closing.clear_day(cid, a["id"])   # R-BUG-595: a late clear for the old ask leaves the new day alone
        assert (await raw_db.company_emergency.find_one({"_id": cid}))["close_ask"] == b["id"]
        await raw_db.account_closures.update_one({"id": b["id"]}, {"$set": {"closes_at": past}})
        await raw_db.company_emergency.update_one({"_id": cid}, {"$set": {"closes_at": past}})
        assert (await c.get("/api/auth/me", headers=s)).status_code == 403   # a real closing day: every session stops
        await raw_db.account_closures.update_one({"id": b["id"]}, {"$set": {"status": "cancelling"}})   # clean up: taken back
        await company_closing.reconcile(cid)
        assert (await raw_db.account_closures.find_one({"id": b["id"]}))["status"] == "cancelled"

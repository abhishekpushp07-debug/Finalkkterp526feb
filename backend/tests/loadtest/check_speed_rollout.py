"""Plan 10 Dec, speed rollout pocket (reads only, except the speed switch's own state row and ST7301 nothing).
1 default SHADOW = old way for every company (no double work); CANARY = only ST7301 / WA2606 new; a forged check header is ignored;
2 the real quiet check: for each of the 9 companies and the 3 watched reads, the answer one way vs the other way, same paise;
3 one difference = bundle DISABLED at once, and the reason kept; SHADOW again starts a fresh count;
4 ENABLED is refused (409) before 3 days / 200 checks / 0 difference; a normal owner gets 403 on the switch;
5 another server's save is seen by the revision poll; a changed switch row is picked up without a restart;
6 the shared store gets numbers only: names / phones / notes stay on this server."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402
import prewarm  # noqa: E402
import speed_rollout as sr  # noqa: E402
from cache import figures_only  # noqa: E402
from deps import raw_db  # noqa: E402
from feature_flags import flag_mode  # noqa: E402


def token(u):
    return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": u["company_id"], "pv": u.get("pin_version", 0)})}


async def main():
    out = {}
    st = db.companies.find_one({"code": "ST7301"})["id"]
    lo = db.companies.find_one({"code": "JO2026"})["id"]   # any non-test company (read-only)
    await sr.set_state(raw_db, "SHADOW", "pocket test")
    out["1 shadow old for all"] = (flag_mode("POSITIONS_FAST_V1", st), flag_mode("PREWARM_V1", lo)) == ("old", "old")
    await sr.set_state(raw_db, "CANARY", "pocket test")
    from feature_flags import load_canary_sets
    await load_canary_sets(raw_db)
    out["1 canary test companies only"] = (flag_mode("SHOWCASE_SHARE_V1", st), flag_mode("SHOWCASE_SHARE_V1", lo)) == ("new", "old")
    forged = {"headers": [(sr.CHECK_HEADER, b"0" * 32 + b":new")]}
    real = {"headers": [(sr.CHECK_HEADER, f"{sr.TOKEN}:old".encode())]}
    out["1 forged header ignored, own token honoured"] = (sr.forced_from(forged, False), sr.forced_from(real, False)) == (None, "DISABLED")

    # 2: the real check on every company (GET only): served the old way, checked the new way at the same revision
    await sr.set_state(raw_db, "SHADOW", "pocket test")
    same0 = sr.stats["same"]
    tried = 0
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        for c in db.companies.find({"is_deleted": {"$ne": True}}, {"id": 1, "code": 1}):
            u = db.users.find_one({"company_id": c["id"], "is_owner": True, "is_active": {"$ne": False}})
            if not u:
                continue
            h = token(u)
            for path in sorted(sr.PATHS):
                rev = {}
                await sr.note_revision(raw_db, c["id"], rev)
                served = await cl.get(path, headers={**h, sr.CHECK_HEADER.decode(): f"{sr.TOKEN}:old", "x-sitepe-prewarm": "1"})
                if served.status_code != 200:
                    continue
                tried += 1
                await sr._check(raw_db, c["id"], path, "", h["Authorization"], served.content, "new", rev)
    out["2 checked reads / same / different"] = (tried, sr.stats["same"] - same0, sr.stats["different"])
    doc = db.speed_switches.find_one({"_id": sr.DOC})
    out["2 counted in the switch row"] = (doc["state"], doc["same"] >= sr.stats["same"] - same0, doc.get("different"))

    # 3: a one-paisa difference switches the bundle off at once (fake served copy; nothing real changes)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        u = db.users.find_one({"company_id": st, "is_owner": True})
        h = token(u)
        rev = {}
        await sr.note_revision(raw_db, st, rev)
        served = (await cl.get("/api/home/showcase", headers=h)).json()
        served["__paisa_test__"] = 0.01
        import json
        await sr._check(raw_db, st, "/api/home/showcase", "", h["Authorization"], json.dumps(served).encode(), "old", rev)
    doc = db.speed_switches.find_one({"_id": sr.DOC})
    out["3 difference -> DISABLED, reason kept"] = (sr.state["value"], doc["state"], doc["different"], doc["last_difference"]["path"])
    out["3 disabled = old way everywhere"] = (flag_mode("SHOWCASE_SHARE_V1", st), sr.sample({"path": "/api/home/showcase", "headers": []}, st)) == ("old", False)
    await sr.set_state(raw_db, "SHADOW", "pocket test")
    doc = db.speed_switches.find_one({"_id": sr.DOC})
    out["3 shadow again = fresh count"] = (doc["same"], doc["different"], doc["first_same_at"])

    # 4: ENABLED refused before the gate; owner cannot touch the switch
    ceo = {"Authorization": "Bearer " + create_access_token({"user_id": "ceo-sitepe-system", "is_ceo": True, "name": "SitePe CEO"})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as cl:
        r1 = await cl.post("/api/ceo/speed-switch", json={"state": "ENABLED"}, headers=ceo)
        r2 = await cl.post("/api/ceo/speed-switch", json={"state": "CANARY"}, headers=token(db.users.find_one({"company_id": st, "is_owner": True})))
        r3 = await cl.post("/api/ceo/speed-switch", json={"state": "CANARY"}, headers=ceo)
        r4 = await cl.get("/api/ceo/speed-switch", headers=ceo)
    out["4 enabled refused / owner refused / canary ok / read"] = (r1.status_code, r2.status_code, r3.status_code, r4.status_code, r4.json().get("state"))

    # 5: a save on another server copy is seen; a switch row changed elsewhere is picked up
    prewarm._seen[st] = {("/api/home/showcase", "", "Bearer x"): __import__("time").time()}
    cur = (db.business_read_versions.find_one({"_id": st}) or {}).get("revision", 0)
    prewarm._known[st] = cur - 1
    before = prewarm.stats.get("seen_elsewhere", 0)
    await prewarm.poll_revisions()
    t = prewarm._timers.pop(st, None)
    if t:
        t.cancel()
    prewarm._seen.pop(st, None)
    out["5 other server's save seen"] = (prewarm.stats.get("seen_elsewhere", 0) - before, prewarm._known[st] == cur)
    db.speed_switches.update_one({"_id": sr.DOC}, {"$set": {"state": "DISABLED", "by": "other server test"}})
    await sr.refresh(raw_db)
    picked = sr.state["value"]
    db.speed_switches.update_one({"_id": sr.DOC}, {"$set": {"state": "CANARY", "by": "pocket test"}})
    await sr.refresh(raw_db)
    out["5 switch row picked up, no restart"] = (picked, sr.state["value"])

    # 6: figures only in the shared store
    out["6 figures only"] = (figures_only({"total": 10.5, "rows": [{"date": "2026-12-10", "amount": 3}]}),
                             figures_only({"party_name": "Ramesh Kumar", "amount": 3}), figures_only({"phone": "9876543210"}),
                             figures_only({"Ramesh Kumar": 3}))
    import shared_state
    await shared_state.ensure_ready()
    out["6 store probe"] = shared_state.status()["note"]
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)

"""Bench: the per-request access checks as today (5 round trips) vs one combined round trip. Reads only, LOADTEST company."""
import asyncio
import json
import os
import resource
import sys
import time

import psutil

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

fixture.mongo()
from deps import raw_db  # noqa: E402
from access_control.service import fetch_user_access  # noqa: E402


def cpu():
    r = resource.getrusage(resource.RUSAGE_SELF)
    return r.ru_utime + r.ru_stime


def one_trip(cid, uid):
    return raw_db.users.aggregate([
        {"$match": {"id": uid, "company_id": cid}}, {"$limit": 1}, {"$project": {"_id": 0, "password_hash": 0}},
        {"$lookup": {"from": "designations", "let": {"d": "$designation_id"}, "pipeline": [
            {"$match": {"company_id": cid, "$expr": {"$eq": ["$id", "$$d"]}}}, {"$limit": 1}, {"$project": {"_id": 0}}], "as": "_designation"}},
        {"$lookup": {"from": "user_has_roles", "pipeline": [
            {"$match": {"company_id": cid, "user_id": uid}}, {"$limit": 1},
            {"$lookup": {"from": "roles", "let": {"ids": {"$ifNull": ["$role_ids", []]}}, "pipeline": [
                {"$match": {"company_id": cid, "active": True, "$expr": {"$in": ["$id", "$$ids"]}}}, {"$limit": 101},
                {"$lookup": {"from": "role_has_permissions", "localField": "id", "foreignField": "role_id", "as": "_grants"}},
                {"$project": {"_id": 0}}], "as": "_roles"}}], "as": "_assigned"}},
        {"$lookup": {"from": "user_has_direct_permissions", "pipeline": [{"$match": {"company_id": cid, "user_id": uid}}, {"$limit": 1},
                                                                       {"$project": {"_id": 0}}], "as": "_direct"}},
        {"$unionWith": {"coll": "company_emergency", "pipeline": [{"$match": {"_id": cid}}, {"$project": {"_id": 0, "locked": 1, "epoch": 1, "_k": {"$literal": "e"}}}]}},
        {"$unionWith": {"coll": "business_read_versions", "pipeline": [{"$match": {"_id": cid}}, {"$project": {"_id": 0, "revision": 1, "_k": {"$literal": "v"}}}]}},
        {"$unionWith": {"coll": "business_locks", "pipeline": [{"$match": {"_id": cid}}, {"$project": {"_id": 0, "command_id": 1, "lease_until": 1, "acquired_at": 1,
                                                                                                    "_k": {"$literal": "l"}}}]}},
    ]).to_list(4)


def today(cid, uid):
    return asyncio.gather(
        fetch_user_access(raw_db, cid, uid),
        raw_db.business_read_versions.aggregate([
            {"$match": {"_id": cid}}, {"$project": {"_id": 0, "revision": 1}},
            {"$unionWith": {"coll": "business_locks", "pipeline": [
                {"$match": {"_id": cid}}, {"$project": {"_id": 0, "command_id": 1, "lease_until": 1, "acquired_at": 1, "locked": {"$literal": True}}}]}}]).to_list(3),
        raw_db.company_emergency.find_one({"_id": cid}, {"_id": 0, "locked": 1, "epoch": 1}))


async def bench(label, fn, people, n=2000, conc=20):
    mongod = next(p for p in psutil.process_iter(["cmdline"]) if " ".join(p.info["cmdline"] or []).startswith("/usr/bin/mongod"))
    sem = asyncio.Semaphore(conc)

    async def go(k):
        async with sem:
            await fn(*people[k % len(people)])
    await asyncio.gather(*(go(k) for k in range(100)))
    m0, c0, t0 = sum(mongod.cpu_times()[:2]), cpu(), time.perf_counter()
    await asyncio.gather(*(go(k) for k in range(n)))
    print(f"{label:10s} app CPU {1000 * (cpu() - c0) / n:.3f} ms | mongod CPU {1000 * (sum(mongod.cpu_times()[:2]) - m0) / n:.3f} ms | "
          f"wall {1e3 * (time.perf_counter() - t0) / n:.3f} ms per request")


async def main():
    m = json.loads(open("/app/test_reports/loadtest/manifest.json").read())
    people = [(c["id"], uid) for c in m["companies"][:20] for uid in [c["owner_id"], *c["staff_ids"][:3]]]
    a, b = await today(*people[1]), await one_trip(*people[1])
    print("one trip rows:", [sorted(r.keys())[:6] for r in b])
    print("same user:", a[0][0] == {k: v for k, v in b[0].items() if not k.startswith("_")})
    for _ in range(2):
        await bench("today", today, people)
        await bench("one trip", one_trip, people)


asyncio.run(main())

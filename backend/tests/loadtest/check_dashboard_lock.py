"""Plan pocket 2: Dashboard figure hamesha sahi. A read never takes away the lock of a save that is still writing its dashboard
figures; it waits a moment or asks to retry; a failed / stopped repair is finished by the next read. ST7301 only: a test lock +
test command row (the lock is released by the test itself, as a saver would)."""
import asyncio
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
from auth import create_access_token  # noqa: E402

API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].strip()
c = db.companies.find_one({"code": "ST7301"})
u = db.users.find_one({"company_id": c["id"], "is_owner": True})
H = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
CID = c["id"]


def fake(projections, lease_seconds=120):
    cmd = f"p2-test-{uuid.uuid4().hex}"
    now = datetime.now(timezone.utc)
    db.business_commands.insert_one({"_id": cmd, "company_id": CID, "creator_id": u["id"], "operation": "/api/p2-test", "method": "POST",
                                     "payload_hash": "p2", "state": "succeeded", "created_at": now.isoformat(), "preimages": [],
                                     "projections": projections, "projection_keys": [], "actor_is_owner": True})
    db.business_locks.insert_one({"_id": CID, "command_id": cmd, "creator_id": u["id"], "acquired_at": now.isoformat(),
                                  "lease_until": now + timedelta(seconds=lease_seconds), "holder": "p2-test"})
    return cmd


def get():
    t = time.time()
    r = requests.get(f"{API}/api/dashboard/stats", headers=H, timeout=60)
    return r.status_code, round(time.time() - t, 2)


def lock_of(cmd):
    return db.business_locks.find_one({"_id": CID, "command_id": cmd}) is not None


def free(cmd):
    db.business_locks.delete_one({"_id": CID, "command_id": cmd})


async def main():
    out = {}
    assert not db.business_locks.find_one({"_id": CID}), "ST7301 is busy"
    cmd = fake("pending")
    try:
        status, took = get()
        out["1 saver still writing: read waits then 423, lock kept"] = (status, took >= 1.4, lock_of(cmd))
    finally:
        free(cmd)

    cmd = fake("pending")
    async def saver_finishes():
        await asyncio.sleep(0.5)
        db.business_commands.update_one({"_id": cmd}, {"$set": {"projections": "done"}})
        free(cmd)
    task = asyncio.ensure_future(saver_finishes())
    status, took = await asyncio.get_running_loop().run_in_executor(None, get)
    await task
    out["2 saver finishes in 0.5 s: read waits and gets 200"] = (status, took >= 0.4)

    cmd = fake("failed")
    try:
        status, _ = get()
        state = db.business_commands.find_one({"_id": cmd})["projections"]
        out["3 failed repair: next read repairs, lock gone"] = (status, state, lock_of(cmd))
    finally:
        free(cmd)

    cmd = fake("pending", lease_seconds=-5)
    try:
        status, _ = get()
        state = db.business_commands.find_one({"_id": cmd})["projections"]
        out["4 saver stopped (lease lapsed): next read repairs"] = (status, state, lock_of(cmd))
    finally:
        free(cmd)
    out["5 no lock left, normal read fast"] = (db.business_locks.find_one({"_id": CID}) is None, get())
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)

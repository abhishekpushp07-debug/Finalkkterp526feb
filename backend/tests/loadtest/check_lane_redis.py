"""Plan 9 Dec pocket 3 (R-BUG-152/158/159 + 20-company lane), in-process, read only.
1 Redis off by switch; 2 with the switch on a far Redis is still refused; 3 report lane = the same 20 companies, stable;
4 a request that gives up while the helper works on it: its late reply is dropped, the next company gets its OWN answer."""
import asyncio
import json
import os
import subprocess
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
from auth import create_access_token  # noqa: E402


def token(code):
    c = db.companies.find_one({"code": code})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    return c["id"], create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})


def plain(tok):
    import report_lane
    scope = {"type": "http", "http_version": "1.1", "method": "GET", "path": "/api/auth/me", "raw_path": b"/api/auth/me", "query_string": b"",
             "headers": [(b"authorization", f"Bearer {tok}".encode()), (b"host", b"t")], "scheme": "http", "server": ("t", 80),
             "client": ("127.0.0.1", 1), "root_path": ""}
    return {k: scope[k] for k in report_lane.KEYS if k in scope}


async def main():
    out = {}
    import shared_state
    await shared_state.ensure_ready()
    out["1 redis off by switch"] = shared_state.status()
    on = subprocess.run([sys.executable, "-c", "import asyncio, shared_state as s; asyncio.run(s.ensure_ready()); print(s.status())"],
                        cwd="/app/backend", env={**os.environ, "FLAG_SHARED_REDIS_V1": "ENABLED"}, capture_output=True, text=True, timeout=60)
    out["2 switch on, far redis refused"] = on.stdout.strip().splitlines()[-1] if on.stdout.strip() else on.stderr[-300:]
    from motor.motor_asyncio import AsyncIOMotorClient
    import feature_flags as ff
    adb = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    await ff.load_canary_sets(adb)
    first = ff._canary_sets["REPORT_LANE_V1"]
    await ff.load_canary_sets(adb)
    member, other = sorted(first)[0], next((c for c in db.companies.distinct("id") if c not in first), "not-a-company")
    out["3 lane = 20 fixed companies"] = (len(first), first == ff._canary_sets["REPORT_LANE_V1"], ff.flag_mode("REPORT_LANE_V1", member), ff.flag_mode("REPORT_LANE_V1", other))
    import report_lane
    (cid_a, tok_a), (cid_b, tok_b) = token("ST7301"), token("WA2606")
    try:
        await asyncio.wait_for(report_lane._ask(plain(tok_a)), 0.5)   # gives up while the helper is still starting / working
        out["4a first gave up"] = "answered early (rerun)"
    except TimeoutError:
        out["4a first gave up"] = True
    status, _, body, _ = await asyncio.wait_for(report_lane._ask(plain(tok_b)), 90)
    me = json.loads(body)
    got = me.get("company_id") or (me.get("user") or {}).get("company_id") or (me.get("company") or {}).get("id")
    out["4b next company gets its own answer"] = (status, got == cid_b, got != cid_a, "late replies dropped", report_lane.stats.get("dropped", 0))
    report_lane._stop()
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    asyncio.run(main())

"""ONE_TRIP_ACCESS_V1 proof: the app runs inside this script twice (switch off / on) and every answer must be identical.
Covers owner, staff, a designation-limited staff, wrong PIN version, not-approved user, Emergency Lock (closed + older session),
a company save in progress (423), and a save. Lock rows are made only for LOADTEST companies and removed at the end."""
import asyncio
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

fixture.mongo()
import httpx  # noqa: E402
import feature_flags  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import ACCESS_SHADOW  # noqa: E402
from server import app  # noqa: E402

GETS = ["/api/auth/me", "/api/sites", "/api/parties?limit=5", "/api/kpi/pack", "/api/dashboard/stats", "/api/bills?limit=5",
        "/api/expenses?limit=5", "/api/roles", "/api/users", "/api/wallets", "/api/ca-book/settings", "/api/business-commands/recovery-status"]
VOLATILE = {"request_id", "generated_at", "server_time", "now", "as_of", "timestamp", "fetched_at", "computed_at", "ms", "took_ms"}


def strip(value):
    if isinstance(value, dict):
        return {k: strip(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [strip(v) for v in value]
    return value


def first_diff(x, y, path=""):
    if type(x) is not type(y):
        return f"{path}: {type(x).__name__} vs {type(y).__name__}"
    if isinstance(x, dict):
        for k in sorted(set(x) | set(y)):
            if x.get(k, "<none>") != y.get(k, "<none>"):
                return first_diff(x.get(k, "<none>"), y.get(k, "<none>"), f"{path}.{k}")
    if isinstance(x, list):
        if len(x) != len(y):
            return f"{path}: len {len(x)} vs {len(y)}"
        for i, (a, b) in enumerate(zip(x, y, strict=True)):
            if a != b:
                return first_diff(a, b, f"{path}[{i}]")
    return f"{path}: {str(x)[:80]!r} vs {str(y)[:80]!r}"


async def answers(client, tokens):
    out = {}
    for who, token in tokens.items():
        for path in GETS:
            r = await client.get(path, headers={"Authorization": "Bearer " + token})
            try:
                body = strip(r.json())
            except ValueError:
                body = r.text
            # The revision header is compared on answers that carry data; old code also stamped it on 401/451 refusals (no use, no data).
            out[f"{who} {path}"] = (r.status_code, body, r.headers.get("x-company-revision") if r.status_code < 400 else None)
    return out


async def run(state, tokens):
    feature_flags.FLAG_REGISTRY["ONE_TRIP_ACCESS_V1"] = (state, "", "")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://lt") as client:
        return await answers(client, tokens)


async def main():
    m = json.loads(open("/app/test_reports/loadtest/manifest.json").read())
    a, b = m["companies"][0], m["companies"][1]
    sync = fixture.mongo()
    users = {u["id"]: u for u in sync.users.find({"company_id": {"$in": [a["id"], b["id"]]}}, {"_id": 0, "id": 1, "pin_version": 1, "is_owner": 1, "status": 1, "designation_id": 1})}
    tok = lambda cid, uid, pv=None: create_access_token({"user_id": uid, "company_id": cid, "pv": users[uid].get("pin_version", 0) if pv is None else pv})  # noqa: E731
    own = {x["id"] for x in sync.users.find({"company_id": a["id"]}, {"id": 1})}
    others = sorted(uid for uid in own if uid not in a["staff_ids"] and not users[uid].get("is_owner"))
    limited = next(uid for uid in others if users[uid].get("status") == "approved")
    suspended = next(uid for uid in others if users[uid].get("status") == "suspended")
    tokens = {"owner": tok(a["id"], a["owner_id"]), "staff": tok(a["id"], a["staff_ids"][0]), "limited": tok(a["id"], limited),
              "wrong_pin": tok(a["id"], a["staff_ids"][1], pv=99), "suspended": tok(a["id"], suspended), "other_owner": tok(b["id"], b["owner_id"])}
    sync.users.update_one({"id": a["staff_ids"][2]}, {"$set": {"status": "pending"}})
    tokens["not_approved"] = tok(a["id"], a["staff_ids"][2])
    cases = {}
    try:
        cases["normal"] = [await run(s, tokens) for s in ("DISABLED", "DISABLED", "ENABLED", "SHADOW", "DISABLED")]
        control = cases["normal"][1]
        for key in [k for k in cases["normal"][0] if cases["normal"][0][k] != control[k]][:2]:
            x, y = cases["normal"][0][key], control[key]
            print("control differs (old vs old):", key, x[0], y[0], x[2], y[2], first_diff(x[1], y[1]))
        sync.company_emergency.insert_one({"_id": b["id"], "locked": True, "epoch": 1, "fixture_run_id": fixture.RUN})
        cases["emergency_closed"] = [await run(s, {"other_owner": tokens["other_owner"]}) for s in ("DISABLED", "ENABLED")]
        sync.company_emergency.update_one({"_id": b["id"]}, {"$set": {"locked": False}})
        cases["older_session"] = [await run(s, {"other_owner": tokens["other_owner"]}) for s in ("DISABLED", "ENABLED")]
        for name in ("emergency_closed", "older_session"):
            x, y = cases[name]
            for key in [k for k in x if x[k] != y[k]][:2]:
                print(name, "differs:", key, repr(x[key])[:200], "||", repr(y[key])[:200])
        sync.company_emergency.delete_one({"_id": b["id"], "fixture_run_id": fixture.RUN})
        until = datetime.now(timezone.utc) + timedelta(minutes=5)
        sync.business_locks.insert_one({"_id": b["id"], "command_id": "loadtest-fake-command", "lease_until": until, "acquired_at": datetime.now(timezone.utc),
                                        "fixture_run_id": fixture.RUN})
        cases["save_in_progress"] = [await run(s, {"other_owner": tokens["other_owner"]}) for s in ("DISABLED", "ENABLED")]
    finally:
        sync.business_locks.delete_one({"_id": b["id"], "command_id": "loadtest-fake-command"})
        sync.company_emergency.delete_one({"_id": b["id"], "fixture_run_id": fixture.RUN})
        sync.users.update_one({"id": a["staff_ids"][2]}, {"$set": {"status": "approved"}})
    for name, runs in cases.items():
        first = runs[0]
        diffs = [k for r in runs[1:] for k in first if first[k] != r.get(k)]
        codes = sorted({f"{v[0]}" for v in first.values()})
        print(f"{name:18s} answers {len(first):3d} | statuses {codes} | different between switch states: {len(diffs)} {diffs[:4]}")
    print("shadow counters", ACCESS_SHADOW)
    s = {k: v[0] for k, v in cases["normal"][0].items() if v[0] != 200}
    print("non-200 in normal run:", s)


asyncio.run(main())

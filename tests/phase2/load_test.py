"""Step 21 load test: real app routes, many distinct approved users, think time, ramp stages.
Fixture = temporary load users inside the throwaway company NI0901 (tag is_load_fixture), cloned from its accountant;
tokens minted with the app's own create_access_token (same claims as login; login throughput is not what is measured).
python3 tests/phase2/load_test.py run 100,250,500,750,1000 60    -> stages (VUs) and hold seconds per stage
python3 tests/phase2/load_test.py cleanup                        -> removes every load user and their tracking rows
Output: /app/test_reports/phase2/step21_load.json"""
import asyncio
import json
import os
import random
import statistics
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import aiohttp
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
from auth import create_access_token  # noqa: E402

DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
TARGET = os.environ.get("LOAD_TARGET", "http://127.0.0.1:8002")
COMPANY = DB.companies.find_one({"code": "NI0901"})["id"]
TAG = {"is_load_fixture": True}
TODAY = datetime.now(timezone.utc).date()
WINDOW = {"from_date": str(TODAY - timedelta(days=365)), "to_date": str(TODAY)}
MIX = [  # (weight, name, method, path, params)
    (14, "auth_me", "GET", "/api/auth/me", None),
    (8, "dashboard_kpi_pack", "GET", "/api/kpi/pack", WINDOW),
    (12, "bills_list", "GET", "/api/bills", {"limit": 50}),
    (10, "challans_list", "GET", "/api/challans", {"limit": 50}),
    (8, "payments_list", "GET", "/api/payments", {"limit": 50}),
    (6, "expenses_list", "GET", "/api/expenses", {"limit": 50}),
    (6, "checking_pending", "GET", "/api/checking/pending", None),
    (6, "parties_list", "GET", "/api/parties", {"limit": 50}),
    (5, "items_list", "GET", "/api/items", {"limit": 50}),
    (5, "sites_list", "GET", "/api/sites", None),
    (4, "low_stock", "GET", "/api/inventory-reports/low-stock", None),
    (4, "report_site_profit", "GET", "/api/reports/site-profit", None),
    (6, "bill_detail", "GET", "/api/bills/{bill}", None),
    (3, "photos_status", "GET", "/api/documents/status", None),
    (3, "widget_settings", "GET", "/api/user/widget-settings", None),
]
WEIGHTS = [m[0] for m in MIX]


def cleanup():
    ids = [u["id"] for u in DB.users.find({"company_id": COMPANY, **TAG}, {"_id": 0, "id": 1})]
    removed = {"users": DB.users.delete_many({"company_id": COMPANY, **TAG}).deleted_count,
               "user_has_roles": DB.user_has_roles.delete_many({"company_id": COMPANY, "user_id": {"$in": ids}}).deleted_count,
               "direct_grants": DB.user_has_direct_permissions.delete_many({"company_id": COMPANY, "user_id": {"$in": ids}}).deleted_count}
    for name in DB.list_collection_names():
        if any(w in name for w in ("employee", "tracking", "screen_time", "audit", "login")) and ids:
            n = DB[name].delete_many({"$or": [{"user_id": {"$in": ids}}, {"employee_id": {"$in": ids}}]}).deleted_count
            if n:
                removed[name] = n
    print("cleanup", removed)
    return removed


def provision(n):
    template = DB.users.find_one({"company_id": COMPANY, "phone": "9111100907"}, {"_id": 0})
    staff = [u["id"] for u in DB.users.find({"company_id": COMPANY, "is_owner": False, "is_load_fixture": {"$ne": True}}, {"_id": 0, "id": 1})]
    # A realistic non-admin "manager": every right the company's real employees hold between them.
    keys = sorted({"workflow.checking.view"} | {k for g in DB.user_has_direct_permissions.find({"company_id": COMPANY, "user_id": {"$in": staff}}) for k in g.get("permission_keys", [])})
    role_ids = sorted({r for g in DB.user_has_roles.find({"company_id": COMPANY, "user_id": {"$in": staff}}) for r in g.get("role_ids", [])})
    have = list(DB.users.find({"company_id": COMPANY, **TAG}, {"_id": 0, "id": 1}))
    new = []
    for i in range(len(have), n):
        uid = str(uuid.uuid4())
        new.append({**template, "id": uid, "phone": f"98{i:08d}", "name": f"LOAD VU {i:04d}", **TAG})
        DB.user_has_roles.insert_one({"company_id": COMPANY, "user_id": uid, "id": f"{COMPANY}:{uid}:roles", "role_ids": role_ids, **TAG})
        DB.user_has_direct_permissions.insert_one({"company_id": COMPANY, "user_id": uid, "id": f"{COMPANY}:{uid}:grants", "permission_keys": keys, **TAG})
    if new:
        DB.users.insert_many(new)
    users = [u["id"] for u in DB.users.find({"company_id": COMPANY, **TAG}, {"_id": 0, "id": 1})][:n]
    return [create_access_token({"user_id": uid, "company_id": COMPANY}) for uid in users]


def proc_sample(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            parts = f.read().split(")")[1].split()
        ticks = int(parts[11]) + int(parts[12])
        with open(f"/proc/{pid}/status") as f:
            rss = next(int(line.split()[1]) for line in f if line.startswith("VmRSS"))
        return ticks, rss
    except (FileNotFoundError, StopIteration, ProcessLookupError):
        return None, None


def server_pid():
    port = TARGET.rsplit(":", 1)[1]
    pids = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            cmd = open(f"/proc/{pid}/cmdline").read().replace("\0", " ")
        except OSError:
            continue
        if "uvicorn server:app" in cmd and f"--port {port}" in cmd:
            pids.append(int(pid))
    children = [int(c) for p in pids for c in os.popen(f"pgrep -P {p}").read().split()]
    # With --reload the worker is the child; otherwise the process itself serves.
    return (children or pids or [None])[-1]


async def stage(tokens, vus, hold, bills):
    stats, inflight, peak, statuses, beats, timeline = {}, [0], [0], {}, [0], {}
    ramp = min(20, hold / 3)
    start = time.monotonic()
    stop = start + ramp + hold
    connector = aiohttp.TCPConnector(limit=0)
    timeout = aiohttp.ClientTimeout(total=60)

    async def call(session, name, method, path, params=None, body=None):
        inflight[0] += 1
        peak[0] = max(peak[0], inflight[0])
        t = time.monotonic()
        status = "error"
        try:
            async with session.request(method, TARGET + path, params=params, json=body) as r:
                await r.read()
                status = r.status
        except Exception as e:
            status = type(e).__name__
        finally:
            inflight[0] -= 1
        bucket = timeline.setdefault(int((t - start) // 5) * 5, [0, 0])
        bucket[0 if status == 200 else 1] += 1
        if t - start >= ramp:  # only the hold window counts
            stats.setdefault(name, []).append((time.monotonic() - t) * 1000)
            statuses[(name, status)] = statuses.get((name, status), 0) + 1

    async def vu(token):
        await asyncio.sleep(random.uniform(0, ramp))
        headers = {"Authorization": f"Bearer {token}"}
        async with aiohttp.ClientSession(connector=connector, connector_owner=False, timeout=timeout, headers=headers) as s:
            beat = time.monotonic() + random.uniform(0, 60)
            while time.monotonic() < stop:
                _, name, method, path, params = random.choices(MIX, WEIGHTS)[0]
                await call(s, name, method, path.replace("{bill}", random.choice(bills)), params)
                if time.monotonic() >= beat:
                    beats[0] += 1
                    await call(s, "heartbeat_write", "POST", "/api/employee-tracking/heartbeat",
                               body={"screens": [{"screen": "/dashboard", "seconds": 60}]})
                    beat += 60
                await asyncio.sleep(random.uniform(1, 3))

    pid = server_pid()
    t0, _ = proc_sample(pid)
    rss_peak = [0]

    async def restarter():
        at = os.environ.get("RESTART_AT")
        if at:
            await asyncio.sleep(ramp + float(at))
            proc = await asyncio.create_subprocess_shell("sudo supervisorctl restart app-api")
            await proc.wait()

    async def sampler():
        nonlocal pid
        while time.monotonic() < stop:
            if proc_sample(pid)[0] is None:
                pid = server_pid()
            _, rss = proc_sample(pid)
            rss_peak[0] = max(rss_peak[0], rss or 0)
            await asyncio.sleep(2)
    await asyncio.gather(sampler(), restarter(), *(vu(tokens[i % len(tokens)]) for i in range(vus)))
    await connector.close()
    t1, _ = proc_sample(pid)
    total = sum(len(v) for v in stats.values())
    ok = sum(n for (name, st), n in statuses.items() if st == 200)
    unexpected = {f"{name}:{st}": n for (name, st), n in statuses.items() if st != 200}
    all_ms = sorted(ms for v in stats.values() for ms in v)

    def pct(values, p):
        return round(values[min(len(values) - 1, int(len(values) * p))], 1) if values else None
    routes = {name: {"n": len(v), "p50": pct(sorted(v), .5), "p95": pct(sorted(v), .95), "p99": pct(sorted(v), .99),
                     "mean": round(statistics.mean(v), 1)} for name, v in sorted(stats.items())}
    return {"vus": vus, "distinct_users": min(vus, len(tokens)), "hold_s": hold, "requests": total, "rps": round(total / hold, 1),
            "ok_pct": round(100 * ok / total, 3) if total else 0, "unexpected": unexpected, "peak_inflight": peak[0],
            "p50": pct(all_ms, .5), "p95": pct(all_ms, .95), "p99": pct(all_ms, .99), "heartbeats": beats[0],
            "server_cpu_pct": round(((t1 or 0) - (t0 or 0)) / os.sysconf("SC_CLK_TCK") / (ramp + hold) * 100, 1) if t0 is not None else None,
            "server_rss_mb": round(rss_peak[0] / 1024, 1), "routes": routes,
            "restart_at_s": float(os.environ["RESTART_AT"]) + ramp if os.environ.get("RESTART_AT") else None,
            "timeline_5s": {k: v for k, v in sorted(timeline.items())}}


async def run(stages, hold):
    tokens = provision(max(stages))
    bills = [b["id"] for b in DB.bills.find({"company_id": COMPANY}, {"_id": 0, "id": 1}).limit(50)]
    out_path = "/app/test_reports/phase2/step21_load.json"
    report = json.load(open(out_path)) if os.path.exists(out_path) else {"stages": []}
    report.update({"target": TARGET, "company": "NI0901", "generator": "same 2-CPU pod as the server", "at": time.strftime("%Y-%m-%d %H:%M")})
    for vus in stages:
        result = await stage(tokens, vus, hold, bills)
        report["stages"] = [s for s in report["stages"] if not (s["vus"] == vus and s.get("target") == TARGET)] + [{**result, "target": TARGET}]
        json.dump(report, open(out_path, "w"), indent=1)
        print(json.dumps({k: result[k] for k in ("vus", "requests", "rps", "ok_pct", "p50", "p95", "p99", "peak_inflight", "server_cpu_pct", "server_rss_mb", "unexpected")}), flush=True)
        await asyncio.sleep(10)


if __name__ == "__main__":
    if sys.argv[1] == "cleanup":
        cleanup()
    else:
        asyncio.run(run([int(x) for x in sys.argv[2].split(",")], int(sys.argv[3])))

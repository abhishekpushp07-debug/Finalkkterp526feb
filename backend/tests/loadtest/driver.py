"""LOADTEST driver (plan 11 Dec 2026, Phase 1 D). Preview only, straight to this machine's backend (never the public gateway).
Open loop, like real people: each company sends `rate` requests a second (Poisson), 90% routine screens + 10% saves (₹1 Daily Kharch).
Busy answers are retried exactly as the app does (reads: Retry-After or 400/900 ms, twice; saves: same Idempotency-Key, 300…2000 ms).
After each stage every save is counted back from the database to the paisa and every list row is checked to belong to its own company.

  python3 driver.py <companies> <rate_per_company> <seconds> <label> [save_share]
"""
import asyncio
import json
import random
import re
import sys
import time
import uuid
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import aiohttp
import psutil

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
import fixture  # noqa: E402

BASE = "http://localhost:8001"
OUT = Path("/app/test_reports/loadtest")
READS = [("/api/auth/me", 5), ("/api/kpi/pack", 12), ("/api/dashboard/stats", 12), ("/api/sites", 10), ("/api/parties?limit=50", 10),
         ("/api/bills?limit=50", 12), ("/api/expenses?limit=50", 12), ("/api/payments?limit=50", 9), ("/api/challans?limit=50", 8)]
PATHS, WEIGHTS = zip(*READS, strict=True)
READ_RETRY_MS, SAVE_RETRY_MS = [400, 900], [300, 600, 900, 1200, 1500, 2000]
MAX_IN_FLIGHT = 1500
TIMING = re.compile(r"total;dur=(\d+)")


def pct(values, p):
    values = sorted(values)
    return round(values[min(len(values) - 1, int(round(p / 100 * (len(values) - 1))))]) if values else None


def foreign_rows(body, cid):
    rows = body if isinstance(body, list) else next((v for v in body.values() if isinstance(v, list)), []) if isinstance(body, dict) else []
    return sum(1 for r in rows if isinstance(r, dict) and r.get("company_id") not in (None, cid))


def processes():
    out = {}
    for p in psutil.process_iter(["cmdline"]):
        line = " ".join(p.info["cmdline"] or [])
        if line.startswith("/usr/bin/mongod"):
            out["mongod"] = p
        elif "uvicorn server:app" in line and "--port 8001" in line:
            for child in p.children():   # the server worker (its own helper, if any, is counted separately)
                out["api"] = child
                for helper in child.children():
                    out["lane"] = helper
    out["driver"] = psutil.Process()
    return out


class Stage:
    def __init__(self, label):
        self.label = label
        self.first = defaultdict(list)      # one try, as the server answered it
        self.server = defaultdict(list)     # Server-Timing inside the app
        self.user = defaultdict(list)       # what the person waits, retries included
        self.per_path = defaultdict(list)
        self.busy = defaultdict(int)        # 423 answers that the app retried
        self.errors = defaultdict(int)
        self.saved = defaultdict(int)
        self.foreign = self.dropped = 0
        self.unsure = []                    # saves whose answer never came: the person presses Save again later (same key)
        self.in_flight = 0

    async def call(self, http, company, token, rng):
        save = bool(company["kharch"]) and rng.random() < SAVE_SHARE
        kind, path = ("save", "/api/expenses") if save else ("read", rng.choices(PATHS, WEIGHTS)[0])
        head = {"Authorization": "Bearer " + token}
        body = None
        if save:
            head["Idempotency-Key"] = str(uuid.uuid4())
            body = {**company["kharch"], "expense_date": "2026-12-11", "amount": 1.0, "paid_to": "LT chai", "remarks": f"LOADTEST {self.label}"}
        delays, begun = (SAVE_RETRY_MS if save else READ_RETRY_MS), time.perf_counter()
        for attempt in range(len(delays) + 1):
            t0 = time.perf_counter()
            try:
                async with http.request("POST" if save else "GET", BASE + path, json=body, headers=head) as r:
                    data = await r.read()
                    status, after, timing = r.status, r.headers.get("retry-after"), r.headers.get("server-timing", "")
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                if save and attempt < len(delays):   # unknown outcome: the app sends the same key again, the server saves once or replays
                    self.busy["save_resend"] += 1
                    await asyncio.sleep(delays[attempt] / 1000)
                    continue
                self.errors[f"{kind} {type(exc).__name__}"] += 1
                if save:
                    self.unsure.append((company, token, head["Idempotency-Key"], body))
                return
            ms = (time.perf_counter() - t0) * 1000
            if attempt == 0:
                self.first[kind].append(ms)
            found = TIMING.search(timing)
            self.server[kind].append(int(found.group(1)) if found else ms)
            if status == 423 and attempt < len(delays):
                self.busy[kind] += 1
                wait = min(8000, float(after) * 1000) if (after and not save) else delays[attempt]
                await asyncio.sleep((wait + rng.random() * 250) / 1000)
                continue
            break
        self.user[kind].append((time.perf_counter() - begun) * 1000)
        if status != 200:
            self.errors[f"{kind} {status} {data[:60].decode(errors='replace')}"] += 1
            if save and status in (423, 500, 502, 503, 504):
                self.unsure.append((company, token, head["Idempotency-Key"], body))
        elif save:
            self.saved[company["id"]] += 1
        else:
            self.per_path[path].append(ms)
            self.foreign += foreign_rows(json.loads(data), company["id"])

    async def company(self, http, company, tokens, rate, stop, rng, tasks):
        while True:
            await asyncio.sleep(rng.expovariate(rate))
            if time.monotonic() >= stop:
                return
            if self.in_flight >= MAX_IN_FLIGHT:
                self.dropped += 1
                continue
            self.in_flight += 1
            task = asyncio.create_task(self.call(http, company, rng.choice(tokens), rng))
            task.add_done_callback(lambda _t: setattr(self, "in_flight", self.in_flight - 1))
            tasks.append(task)


async def settle(http, st):
    """After the rush: every unanswered save is pressed again with its own key; the server saves it once or replays the first answer."""
    answers = defaultdict(int)
    for company, token, key, body in st.unsure:
        status = None
        for _ in range(20):
            try:
                async with http.post(BASE + "/api/expenses", json=body, headers={"Authorization": "Bearer " + token, "Idempotency-Key": key}) as r:
                    await r.read()
                    status = r.status
            except (aiohttp.ClientError, asyncio.TimeoutError):
                status = None
            if status not in (None, 423, 500, 502, 503, 504):
                break
            await asyncio.sleep(0.5)
        answers[status] += 1
        if status == 200:
            st.saved[company["id"]] += 1
    return dict(answers)


async def sample(stop, procs, out):
    for p in procs.values():
        p.cpu_percent(None)
    while time.monotonic() < stop:
        await asyncio.sleep(2)
        for name, p in procs.items():
            try:
                out[name].append(p.cpu_percent(None))
                out[name + "_mb"].append(p.memory_info().rss / 1e6)
            except psutil.Error:
                pass


def db_check(db, ids, label):
    match = {"company_id": {"$in": ids}, "remarks": f"LOADTEST {label}"}
    rows = db.expenses.aggregate([{"$match": match}, {"$group": {"_id": "$company_id", "n": {"$sum": 1}, "amount": {"$sum": {"$toDecimal": "$amount"}}}}])
    per = {r["_id"]: (r["n"], r["amount"].to_decimal()) for r in rows}
    exp_ids = [e["id"] for e in db.expenses.find(match, {"id": 1})]
    legs = list(db.roznamcha_entries.aggregate([{"$match": {"company_id": {"$in": ids}, "source_expense_id": {"$in": exp_ids}}},
                                                {"$group": {"_id": None, "n": {"$sum": 1}, "amount": {"$sum": {"$toDecimal": "$amount"}}}}]))
    leg = (legs[0]["n"], legs[0]["amount"].to_decimal()) if legs else (0, Decimal(0))
    return per, len(exp_ids), leg


async def run(n, rate, seconds, label):
    manifest = json.loads((OUT / "manifest.json").read_text())
    companies = manifest["companies"][:n]
    tokens = fixture.tokens({"companies": companies})
    db = fixture.mongo()
    rng = random.Random(f"{label}:{n}:{rate}")
    st, cpu, tasks = Stage(label), defaultdict(list), []
    conn = aiohttp.TCPConnector(limit=MAX_IN_FLIGHT, limit_per_host=MAX_IN_FLIGHT)
    async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=30)) as http:
        warm = Stage(label)
        await asyncio.gather(*(warm.call(http, c, tokens[c["id"]][0], rng) for c in companies for _ in range(2)))
        st.saved.update(warm.saved)
        t0 = time.monotonic()
        stop = t0 + seconds
        await asyncio.gather(sample(stop, processes(), cpu),
                             *(st.company(http, c, tokens[c["id"]], rate, stop, random.Random(f"{label}:{c['id']}"), tasks) for c in companies))
        await asyncio.gather(*tasks)
        wall = time.monotonic() - t0
        replayed = await settle(http, st)
    per, found, leg = db_check(db, [c["id"] for c in companies], label)
    sent = sum(st.saved.values())
    paisa = found == sent and leg == (sent, Decimal(sent)) and all(per.get(cid, (0, 0)) == (k, Decimal(k)) for cid, k in st.saved.items())
    total = sum(len(v) for v in st.user.values()) + sum(st.errors.values())
    res = {"label": label, "companies": n, "rate_per_company": rate, "seconds": round(wall, 1), "requests": total, "rps": round(total / wall, 1),
           "target_rps": round(n * rate, 1), "dropped": st.dropped,
           "read_p50": pct(st.first["read"], 50), "read_p95": pct(st.first["read"], 95), "read_p99": pct(st.first["read"], 99),
           "read_server_p95": pct(st.server["read"], 95), "read_user_p95": pct(st.user["read"], 95), "read_user_p99": pct(st.user["read"], 99),
           "save_p50": pct(st.first["save"], 50), "save_p95": pct(st.first["save"], 95), "save_server_p95": pct(st.server["save"], 95),
           "save_user_p95": pct(st.user["save"], 95), "busy_retries": dict(st.busy),
           "busy_read_pct": round(100 * st.busy["read"] / max(len(st.user["read"]), 1), 2),
           "saves_ok": sent, "saves_in_db": found, "unanswered_saves_pressed_again": len(st.unsure), "their_answers": replayed, "wallet_legs": leg[0], "paisa_exact": paisa,
           "error_pct": round(100 * sum(st.errors.values()) / max(total, 1), 3), "errors": dict(st.errors), "foreign_rows": st.foreign,
           "cpu_avg": {k: round(sum(v) / len(v)) for k, v in cpu.items() if v and not k.endswith("_mb")},
           "cpu_max": {k: round(max(v)) for k, v in cpu.items() if v and not k.endswith("_mb")},
           "rss_mb": {k[:-3]: round(max(v)) for k, v in cpu.items() if v and k.endswith("_mb")},
           "per_path_p95": {p: pct(v, 95) for p, v in sorted(st.per_path.items())}}
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "stages.jsonl", "a") as fh:
        fh.write(json.dumps(res) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "per_path_p95"}))
    print(" per screen p95:", res["per_path_p95"])


if __name__ == "__main__":
    SAVE_SHARE = float(sys.argv[5]) if len(sys.argv) > 5 else 0.10
    asyncio.run(run(int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), f"{sys.argv[4]}-{int(time.time()) % 100000}"))

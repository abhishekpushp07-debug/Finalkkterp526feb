"""Speed plan pocket 7: synthetic load on ONE server worker (preview), read-only.
Many people at once, each asking for an everyday screen's data with no pause (a closed loop: the hardest steady load);
a small share of heavy reports mixed in. Prints answers/second and wait times per kind.
usage: speed_load.py CODE PHONE SECONDS PEOPLE HEAVY_SHARE OUT.json   (e.g. ST7301 9111107301 30 50 0.02 out.json)"""
import asyncio
import json
import os
import random
import sys
import time

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

load_dotenv("/app/backend/.env")
TODAY = time.strftime("%Y-%m-%d")
QUERY = {"date_from": "2026-04-01", "date_to": TODAY}
LIGHT = [  # weight, path, params: the dashboard's own calls and the everyday lists
    (10, "/api/auth/me", {}), (6, "/api/owner-alerts/summary", {}), (6, "/api/user/widget-settings", {}), (6, "/api/kpi/pack", {}),
    (8, "/api/sites", {}), (6, "/api/projects", {}), (4, "/api/labour-register/haazri-alert", {}), (4, "/api/labour-register/direct-bill", {}),
    (4, "/api/inventory-reports/low-stock", {"card": "true", "date_to": TODAY}), (4, "/api/employee-tracking/summary", {"date_from": TODAY, "date_to": TODAY}),
    (10, "/api/bills", {}), (10, "/api/payments", {}), (8, "/api/challans", {}), (8, "/api/parties", {}), (6, "/api/ledgers/{party}", {}),
    (3, "/api/checking/pending", {"light": "true"}), (2, "/api/dashboard/stats", {}),
]
HEAVY = [(1, "/api/dues-advance-book", {}), (1, "/api/simple-reports/company/site-trace", QUERY), (1, "/api/home/showcase", {})]


def pct(values, p):
    values = sorted(values)
    return round(values[min(len(values) - 1, int(len(values) * p))], 1) if values else None


async def person(client, until, heavy_share, party, log):
    while time.time() < until:
        heavy = random.random() < heavy_share
        _, path, params = random.choices(HEAVY if heavy else LIGHT, weights=[w for w, _, _ in (HEAVY if heavy else LIGHT)])[0]
        t = time.time()
        try:
            r = await client.get(path.replace("{party}", party), params=params)
            status = r.status_code
        except httpx.HTTPError as error:
            status = type(error).__name__
        log.append(("heavy" if heavy else "light", path, status, (time.time() - t) * 1000, t))


async def run(code, phone, seconds, people, heavy_share):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    cid = db.companies.find_one({"code": code}, {"_id": 0, "id": 1})["id"]
    party = db.parties.find_one({"company_id": cid, "party_type": "supplier"}, {"_id": 0, "id": 1})["id"]
    token = login_session(code, phone).headers["Authorization"]
    log = []
    limits = httpx.Limits(max_connections=people + 5, max_keepalive_connections=people + 5)
    async with httpx.AsyncClient(base_url="http://localhost:8001", timeout=120, headers={"Authorization": token}, limits=limits) as client:
        await client.get("/api/auth/me")
        start = time.time()
        await asyncio.gather(*(person(client, start + seconds, heavy_share, party, log) for _ in range(people)))
        took = time.time() - start
    out = {"company": code, "people": people, "seconds": round(took, 1), "heavy_share": heavy_share, "answers": len(log),
           "per_second": round(len(log) / took, 1), "not_ok": {}}
    for kind in ("light", "heavy"):
        ms = [x[3] for x in log if x[0] == kind and x[2] == 200]
        out[kind] = {"n": len(ms), "p50": pct(ms, .5), "p95": pct(ms, .95), "p99": pct(ms, .99), "max": pct(ms, 1)}
    for x in log:
        if x[2] != 200:
            key = f"{x[1]} {x[2]}"
            out["not_ok"][key] = out["not_ok"].get(key, 0) + 1
    return out


if __name__ == "__main__":
    code, phone, seconds, people, share, path = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
    result = asyncio.run(run(code, phone, seconds, people, share))
    print(json.dumps(result))
    with open(path, "a") as f:
        f.write(json.dumps({**result, "at": time.strftime("%Y-%m-%d %H:%M")}) + "\n")

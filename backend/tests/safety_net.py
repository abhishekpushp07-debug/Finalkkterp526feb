"""Safety net (plan 11 Dec 2026, Phase 1): golden numbers, speed baseline and a company-isolation sweep for ST7301 / WA2606.
Read-only: only GET requests, sent straight to the local backend (server time, no internet in between).

  python3 safety_net.py capture <label>          golden numbers + speed -> /app/test_reports/safety_net/<label>.json
  python3 safety_net.py compare <base> <new>     money / status / leak / speed differences between two captures

Golden number of a request = every number in its JSON answer (time-like keys left out), as a count, a sum and an
order-free hash. Two passes back to back mark the answers that move by themselves (volatile) so they never fail a compare."""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend")
from auth_session_helper import login_session  # noqa: E402

LOCAL = "http://localhost:8001"
OUT = Path("/app/test_reports/safety_net")
SKIP = re.compile(r"cron|export|download|/file|pdf|excel|xlsx|csv|backup|mail|notify|warm|rebuild|sync|refresh|portal|public|health|/auth|ping|docs|openapi"
                  r"|stream|events|sse|zip|print|/run|job|/admin|/ci/|global-audit|selftest|self-test|debug", re.I)
VOLATILE = re.compile(r"(^|_)(ms|elapsed|duration|took|latency|ttl|epoch|ts|timestamp|uptime|pid|rss|cpu|memory|revision|version|generated|cached?|server"
                      r"|now|seconds|age_seconds|queue|inflight|hits|misses)($|_)|_at$|_ms$", re.I)
FIXED = {"date_from": "2026-04-01", "date_to": "2026-12-31", "from_date": "2026-04-01", "to_date": "2026-12-31", "start_date": "2026-04-01",
         "end_date": "2026-12-31", "month": "2026-11", "day": "2026-11-16", "fy": "2026-27", "as_of": "2026-12-31"}
COLL = {"site_id": "sites", "party_id": "parties", "partyId": "parties", "bill_id": "bills", "item_id": "items", "payment_id": "payments",
        "receipt_id": "govt_receipts", "loan_id": "loans_v2", "challan_id": "challans", "staff_id": "salary_staff", "fd_id": "fd_master",
        "bg_id": "bg_master", "transfer_id": "site_transfers_v2", "wallet_id": "roznamcha_wallets", "agreement_id": "agreements",
        "slip_id": "salary_slips", "advance_id": "staff_advances", "deal_id": "p2_deals", "supplier_id": "parties", "bank_account_id": "bank_accounts",
        "user_id": "users", "project_id": "projects"}
COMPANIES = (("ST7301", "9111107301"), ("WA2606", None))


def mongo():
    load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def owner_phone(code):
    found = re.search(r"WK Owner (\d{10})", Path("/app/memory/test_credentials.md").read_text()) if code == "WA2606" else None
    return found.group(1) if found else None


def routes():
    from server import app
    out = []
    for r in app.routes:
        if not getattr(r, "methods", None) or "GET" not in r.methods or not r.path.startswith("/api") or SKIP.search(r.path):
            continue
        out.append((r.path, [p.name for p in r.dependant.path_params], [(q.name, q.required) for q in r.dependant.query_params]))
    return sorted(out)


def ids(db, coll, cid, limit):
    return [d["id"] for d in db[coll].find({"company_id": cid, "id": {"$exists": True}}, {"id": 1}).sort("id", 1).limit(limit)]


def plan(db, cid, owner_id):
    """Every request of one company: each GET route with fixed dates, its id-routes with real ids of this company."""
    jobs = []
    for path, pparams, qparams in routes():
        query, ok = {}, True
        for name, required in qparams:
            if name in FIXED:
                query[name] = FIXED[name]
            elif name in COLL and required:
                pick = ids(db, COLL[name], cid, 1)
                query[name] = pick[0] if pick else ""
            elif required:
                ok = False
        if not ok or len(pparams) > 1:
            continue
        if not pparams:
            jobs.append({"key": path + "?" + "&".join(f"{k}={v}" for k, v in sorted(query.items())), "path": path, "query": query})
            continue
        name = pparams[0]
        if name == "company_id":
            values = [cid]
        elif name in COLL:
            many = 2000 if path in ("/api/ledgers/{party_id}", "/api/ledgers/{partyId}") else 30 if name == "site_id" else 3
            values = [owner_id] if name == "user_id" else ids(db, COLL[name], cid, many)
        elif name in FIXED:
            values = [FIXED[name]]
        else:
            continue
        for value in values:
            jobs.append({"key": path.replace("{" + name + "}", f"<{name}:{value}>") + "?" + "&".join(f"{k}={v}" for k, v in sorted(query.items())),
                         "path": path.replace("{" + name + "}", value), "query": query, "ledger": path.startswith("/api/ledgers/")})
    return jobs


def numbers(node, path, out):
    if isinstance(node, bool) or node is None:
        return
    if isinstance(node, (int, float)):
        out.append(f"{path}={round(float(node), 2)}")
    elif isinstance(node, dict):
        for key, value in node.items():
            if not VOLATILE.search(str(key)):
                numbers(value, f"{path}.{key}", out)
    elif isinstance(node, list):
        for value in node:
            numbers(value, path + "[]", out)


def fingerprint(body):
    found = []
    try:
        numbers(json.loads(body), "", found)
    except ValueError:
        return {"n": 0, "sum": 0, "hash": hashlib.sha256(body).hexdigest()[:16], "json": False}
    total = round(sum(float(x.rsplit("=", 1)[1]) for x in found), 2)
    return {"n": len(found), "sum": total, "hash": hashlib.sha256("\n".join(sorted(found)).encode()).hexdigest()[:16], "json": True}


def hit(session, job, foreign):
    t0 = time.perf_counter()
    try:
        r = session.get(LOCAL + job["path"], params=job["query"], timeout=90)
    except requests.RequestException as exc:
        return {"status": 0, "error": type(exc).__name__, "client_ms": round((time.perf_counter() - t0) * 1000)}
    server = re.search(r"dur=([\d.]+)", r.headers.get("Server-Timing", ""))
    body = r.content
    leak = sorted(c for c in foreign if c.encode() in body)
    return {"status": r.status_code, "bytes": len(body), "server_ms": float(server.group(1)) if server else None,
            "client_ms": round((time.perf_counter() - t0) * 1000), "fp": fingerprint(body), "leak": leak}


def capture(label):
    db = mongo()
    companies = {c.get("company_code") or c.get("code"): c["id"] for c in db.companies.find({}, {"id": 1, "company_code": 1, "code": 1})}
    report = {"label": label, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "companies": {}}
    for code, phone in COMPANIES:
        cid = companies[code]
        s = login_session(code, phone or owner_phone(code))
        local = requests.Session()
        local.headers.update({"Authorization": s.headers["Authorization"]})
        me = local.get(LOCAL + "/api/auth/me", timeout=30).json()
        owner_id = me.get("id") or (me.get("user") or {}).get("id") or ""
        foreign = [other for other in companies.values() if other != cid]
        jobs = plan(db, cid, owner_id)
        rows = {}
        for job in jobs:
            first = hit(local, job, foreign)
            rows[job["key"]] = first
        screens = [j for j in jobs if not j.get("ledger")] + [j for j in jobs if j.get("ledger")][:20]
        for _ in range(2):   # speed passes; the first repeat also tells which answers move by themselves
            for job in screens:
                again = hit(local, job, foreign)
                row = rows[job["key"]]
                row.setdefault("more_ms", []).append(again.get("server_ms"))
                if again.get("fp", {}).get("hash") != row.get("fp", {}).get("hash") or again["status"] != row["status"]:
                    row["volatile"] = True
        report["companies"][code] = {"company_id": cid, "requests": len(jobs), "rows": rows}
        print(code, "requests", len(jobs), "non-200", sum(r["status"] != 200 for r in rows.values()), "leaks", sum(bool(r.get("leak")) for r in rows.values()), flush=True)
    report["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{label}.json").write_text(json.dumps(report, indent=0))
    print("saved", OUT / f"{label}.json")


def p50(row):
    times = sorted(t for t in [row.get("server_ms"), *(row.get("more_ms") or [])] if t is not None)
    return times[len(times) // 2] if times else None


def times(row):
    return [t for t in [row.get("server_ms"), *(row.get("more_ms") or [])] if t is not None]


def worst(row):
    return max(times(row), default=None)


def best(row):
    return min(times(row), default=None)


def compare(base_label, new_label):
    base, new = (json.loads((OUT / f"{x}.json").read_text()) for x in (base_label, new_label))
    verdict = {}
    for code, block in new["companies"].items():
        old_rows, rows = base["companies"][code]["rows"], block["rows"]
        money, status, leaks, slow, missing = [], [], [], [], []
        for key, row in rows.items():
            old = old_rows.get(key)
            if row.get("leak"):
                leaks.append(key)
            if not old:
                continue
            if row["status"] != old["status"]:
                status.append(f"{key} {old['status']}->{row['status']}")
            elif row["status"] == 200 and row.get("fp", {}).get("json") and not (row.get("volatile") or old.get("volatile")) \
                    and row.get("fp", {}).get("hash") != old.get("fp", {}).get("hash"):   # a file (non-JSON) answer is not a money number
                money.append(f"{key} n {old['fp']['n']}->{row['fp']['n']} sum {old['fp']['sum']}->{row['fp']['sum']}")
            a, b = worst(old), best(row)   # slower only when even the fastest new time is well past the slowest old one (cache noise)
            if a is not None and b is not None and b > a * 1.5 and b - a > 50:
                slow.append(f"{key} {a:.0f}->{b:.0f}ms")
        missing = [k for k in old_rows if k not in rows]
        verdict[code] = {"money_changed": money, "status_changed": status, "leaks": leaks, "slower": slow, "missing": missing[:20]}
        print(code, "| money changed", len(money), "| status changed", len(status), "| leaks", len(leaks), "| slower", len(slow), "| missing", len(missing))
        for line in (money + status + leaks + slow)[:15]:
            print("   ", line[:220])
    (OUT / f"compare_{base_label}_vs_{new_label}.json").write_text(json.dumps(verdict, indent=1))
    return verdict


def isolation(label):
    """Company A's owner asks for company B's own ids on every id-route (path or query). A 200 that carries B's company id or B's record name = leak."""
    db = mongo()
    companies = {c.get("company_code") or c.get("code"): c["id"] for c in db.companies.find({}, {"id": 1, "company_code": 1, "code": 1})}
    sessions = {}
    for code, phone in COMPANIES:
        s = requests.Session()
        s.headers.update({"Authorization": login_session(code, phone or owner_phone(code)).headers["Authorization"]})
        sessions[code] = s
    result = {}
    for me, them in (("ST7301", "WA2606"), ("WA2606", "ST7301")):
        theirs, asked, leaks, ok = companies[them], 0, [], 0
        for path, pparams, qparams in routes():
            names = pparams + [n for n, _ in qparams if n in COLL]
            for name in names:
                if name not in COLL and name != "company_id":
                    continue
                docs = [{"id": theirs, "name": ""}] if name == "company_id" else list(db[COLL[name]].find({"company_id": theirs, "id": {"$exists": True}}, {"id": 1, "name": 1}).limit(1))
                for doc in docs:
                    query = {k: FIXED[k] for k, _ in qparams if k in FIXED}
                    url = path
                    if name in pparams:
                        url = path.replace("{" + name + "}", doc["id"])
                        if "{" in url:
                            continue
                    else:
                        if "{" in path:
                            continue
                        query[name] = doc["id"]
                    asked += 1
                    try:
                        r = sessions[me].get(LOCAL + url, params=query, timeout=90)
                    except requests.RequestException:
                        continue
                    body = r.content
                    named = len(doc.get("name") or "") >= 6 and doc["name"].encode() in body
                    if r.status_code == 200 and (theirs.encode() in body or named):
                        leaks.append(f"{url}?{name} -> 200 ({'company id' if theirs.encode() in body else 'record name'})")
                    else:
                        ok += 1
        result[f"{me}->{them}"] = {"asked": asked, "refused_or_empty": ok, "leaks": leaks}
        print(me, "->", them, "| asked", asked, "| leaks", len(leaks))
        for line in leaks[:20]:
            print("   ", line[:200])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"isolation_{label}.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "capture":
        capture(sys.argv[2])
    elif sys.argv[1] == "isolation":
        isolation(sys.argv[2])
    else:
        compare(sys.argv[2], sys.argv[3])

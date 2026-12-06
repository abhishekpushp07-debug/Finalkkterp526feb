"""Lean schedules audit (no job is started).
1. .emergent/crons.yml keeps the platform contract (allowed fields, <= 5 enabled, name, cron/timezone shape, {{BASE_URL}} POST/PUT)
   and every endpoint is a POST route of the app.
2. Each cron route checks the bearer secret before any work (first statement) and hands the work off (start()).
3. Missing / wrong / malformed secret -> 401 on every cron route; the secret is set on the server.
4. Night runs of the last 14 days: no failed run; runs left 'running' (cut by a restart) are listed.
usage: python3 schedule_audit.py"""
import ast
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

import requests
import yaml

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database  # noqa: E402

ALLOWED = {"name", "description", "cron", "at", "end_date", "method", "endpoint", "enabled", "timezone"}
POLICIES = json.load(open("/app/backend/access_control/route_policies.json"))


def yaml_checks(problems, counts):
    doc = yaml.safe_load(open("/app/.emergent/crons.yml"))
    rows = doc["crons"]
    enabled = [r for r in rows if r.get("enabled", True)]
    counts["crons"], counts["crons_enabled"] = len(rows), len(enabled)
    if len(enabled) > 5:
        problems.append(f"{len(enabled)} enabled crons; only the first 5 run")
    names = set()
    for r in rows:
        n = r.get("name", "")
        extra = set(r) - ALLOWED
        if extra:
            problems.append(f"{n}: fields not allowed {sorted(extra)}")
        if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?", n) or len(n) > 21 or n in names:
            problems.append(f"{n}: bad or repeated name")
        names.add(n)
        if ("cron" in r) == ("at" in r):
            problems.append(f"{n}: needs exactly one of cron / at")
        if "cron" in r:
            f = str(r["cron"]).split()
            if len(f) != 5:
                problems.append(f"{n}: cron must have 5 fields")
            elif r.get("timezone") not in (None, "UTC") and not (f[0].isdigit() and f[1].isdigit() and f[2] == "*" and f[3] == "*"):
                problems.append(f"{n}: a non-UTC timezone needs a single minute and hour, day and month '*'")
        if r.get("method") not in ("POST", "PUT") or not str(r.get("endpoint", "")).startswith("{{BASE_URL}}/api/"):
            problems.append(f"{n}: method / endpoint shape")
        if len(str(r.get("description") or "")) > 200:
            problems.append(f"{n}: description over 200 characters")
        path = str(r.get("endpoint", "")).replace("{{BASE_URL}}", "")
        if f"{r.get('method')} {path}" not in POLICIES:
            problems.append(f"{n}: {r.get('method')} {path} is not a route of the app")
    return [str(r["endpoint"]).replace("{{BASE_URL}}", "") for r in rows]


def handler_checks(problems, counts):
    tree = ast.parse(open("/app/backend/routers/cron_jobs.py").read())
    paths = []
    for fn in [n for n in tree.body if isinstance(n, ast.AsyncFunctionDef)]:
        route = next((d for d in fn.decorator_list if isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "post"), None)
        if not route:
            continue
        paths.append("/api/cron" + route.args[0].value)
        first = fn.body[0]
        call = first.value.value if isinstance(first, ast.Assign) and isinstance(first.value, ast.Await) else None
        if not (call and getattr(call.func, "id", "") == "accept"):
            problems.append(f"{fn.name}: the secret is not checked first")
        if "start(" not in ast.unparse(fn):
            problems.append(f"{fn.name}: work is not handed off with start()")
        counts["cron_routes"] += 1
    return paths


def auth_checks(paths, problems, counts):
    if not os.environ.get("WEBHOOK_CRON_SECRET"):
        problems.append("WEBHOOK_CRON_SECRET is not set on the server")
    for path in paths:
        for label, head in (("missing", {}), ("wrong", {"Authorization": "Bearer not-the-secret"}), ("malformed", {"Authorization": "Basic abc"})):
            st = requests.post(API[:-4] + path, json={}, headers=head, timeout=30).status_code
            counts[f"auth_{label}_{st}"] += 1
            if st != 401:
                problems.append(f"{path} with a {label} secret: HTTP {st}")


def run_checks(problems, notes, counts):
    db, since = database(), (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30) - timedelta(days=13)).strftime("%Y-%m-%d")
    by_job, stale = defaultdict(Counter), datetime.now(timezone.utc) - timedelta(hours=6)
    for r in db.cron_runs.find({"day": {"$gte": since}}, {"_id": 0}):
        by_job[r["job"]][r.get("status")] += 1
        if r.get("status") == "failed":
            problems.append(f"{r['job']} failed on {r['day']}: {str(r.get('error'))[:120]}")
        if r.get("status") == "running" and datetime.fromisoformat(r["started_at"]) < stale:
            counts["runs_left_running"] += 1
            notes.append(f"{r['job']} {r['day']}: left 'running' (cut by a server restart)")
    for job, c in sorted(by_job.items()):
        notes.append(f"{job}: {dict(c)}")


def main():
    counts, problems, notes = Counter(), [], []
    sys.path.insert(0, "/app/backend")
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    endpoints = yaml_checks(problems, counts)
    routes = handler_checks(problems, counts)
    for e in endpoints:
        if e not in routes:
            problems.append(f"crons.yml endpoint {e} has no cron route")
    auth_checks(routes, problems, counts)
    run_checks(problems, notes, counts)
    print(json.dumps(dict(sorted(counts.items()))))
    print(f"problems {len(problems)} notes {len(notes)}")
    for line in problems[:20] + notes[:25]:
        print(" ", line[:200])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

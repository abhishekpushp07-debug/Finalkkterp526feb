"""Lean permission audit (read-only, GET only): every non-owner person who can sign in calls every business GET route whose
right he does NOT hold. Each such call must be refused (403) before any data is read. A 200 there = a right leak.
usage: python3 perm_rights.py [CODE ...]"""
import asyncio
import json
import re
import sys
from collections import Counter

import httpx

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402

sys.path.insert(0, "/app/backend")
from access_control.rules import OVERRIDES  # noqa: E402

def merged(key, baseline):
    """Same merge as access_control/rules.route_policy: baseline + reviewed override, leaf parts from the permission."""
    row = {**baseline, **OVERRIDES.get(key, {})}
    if row["kind"] == "business":
        row["module"], row["feature"], row["action"] = row["permission"].split(".")
    return row


POLICIES = {k: merged(k, v) for k, v in json.load(open("/app/backend/access_control/route_policies.json")).items()}
ROUTES = [(k.split(" ", 1)[1], v["permission"]) for k, v in POLICIES.items() if k.startswith("GET ") and v["kind"] == "business"]


async def sweep(company, user, problems, counts):
    s = session(company, user)
    me = s.get(f"{API}/auth/me", timeout=60).json()["user"]
    if me.get("is_super_admin"):
        counts["super_admin_skipped"] += 1
        return
    held = set(me.get("permission_keys") or [])
    todo = [(p, key) for p, key in ROUTES if key not in held]
    counts["people"] += 1
    counts["held_rights"] += len(held)
    sem = asyncio.Semaphore(8)

    async def call(client, path, key):
        url = API[:-4] + re.sub(r"\{[^}]+\}", "probe", path)
        async with sem:
            r = await client.get(url, headers={"Authorization": s.headers["Authorization"]})
        counts[f"http_{r.status_code}"] += 1
        if r.status_code != 403:
            problems.append(f"{tag(company, user)} {path} without {key}: HTTP {r.status_code}")

    async with httpx.AsyncClient(timeout=120) as client:
        await asyncio.gather(*(call(client, p, k) for p, k in todo))
    counts["refusal_checks"] += len(todo)


def main(codes):
    db = database()
    problems, counts = [], Counter()
    for company, user in people(db, codes or None):
        asyncio.run(sweep(company, user, problems, counts))
    print("routes", len(ROUTES), "counts", dict(counts), "problems", len(problems))
    for line in problems[:15]:
        print(" ", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

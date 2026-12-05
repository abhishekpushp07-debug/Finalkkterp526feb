"""Phase 12 probe: every non-public /api route, called with no sign-in, must refuse (401/403) before any handler work."""
import asyncio
import json
import re
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001"
POLICIES = json.load(open("/root/sal/p12/live_policies.json"))


async def probe(client, sem, key, bad_token):
    method, path = key.split(" ", 1)
    url = BASE + re.sub(r"\{[^}]+\}", "probe-x", path)
    headers = {"Authorization": "Bearer not-a-real-token"} if bad_token else {}
    async with sem:
        r = await client.request(method, url, headers=headers, json={} if method in ("POST", "PUT", "PATCH") else None)
    return key, r.status_code, r.text[:160]


async def main():
    keys = [k for k, v in POLICIES.items() if v["kind"] != "public"]
    sem = asyncio.Semaphore(12)
    out = {"checked": 0, "bad": []}
    async with httpx.AsyncClient(timeout=30) as client:
        for bad_token in (False, True):
            results = await asyncio.gather(*(probe(client, sem, k, bad_token) for k in keys))
            for key, code, text in results:
                out["checked"] += 1
                if code not in (401, 403):
                    out["bad"].append({"route": key, "bad_token": bad_token, "status": code, "body": text})
    print(json.dumps({"routes": len(keys), "checked": out["checked"], "bad": len(out["bad"])}))
    for row in out["bad"][:60]:
        print(row)


asyncio.run(main())

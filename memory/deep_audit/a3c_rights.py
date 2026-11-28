"""Deep Audit A3c (read-only): limited ST7301 users call every GET route; any 2xx on a route whose permission they lack
is a rights leak. Expected = public/self policy, or the policy permission is in their permission_keys (from /api/auth/me).
Usage: cd /app/backend && python /app/memory/deep_audit/a3c_rights.py"""
import asyncio
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/memory/deep_audit")
os.chdir("/app/backend")
from a2_get_sweep import FIXED, ID_FROM, SKIP  # noqa: E402


async def main():
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db, get_current_user
    from fastapi.security import HTTPAuthorizationCredentials
    inv = json.load(open("/app/memory/deep_audit/a1_inventory.json"))
    st = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    people = await raw_db.users.find({"company_id": st, "is_owner": {"$ne": True}, "status": {"$ne": "rejected"}},
                                     {"_id": 0, "id": 1, "name": 1, "pin_version": 1}).to_list(20)
    ids = {"company_id": st}
    for name, coll in ID_FROM.items():
        a = await raw_db[coll].find_one({"company_id": st}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids[name] = (a or {}).get("id") or "TEST-AUDIT-none"
    report = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        for p in people:
            tok = create_access_token({"user_id": p["id"], "company_id": st, "pv": p.get("pin_version", 0)})
            try:
                me = await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=tok))
            except Exception as e:
                report.append({"user": p["name"], "error": str(e)[:120]})
                continue
            if me.get("is_super_admin"):
                continue
            keys = set(me.get("permission_keys", []))
            h = {"Authorization": "Bearer " + tok}
            leaks, counts = [], Counter()
            for r in inv["routes"]:
                if r["method"] != "GET" or r["path"].startswith(SKIP):
                    continue
                pol = r["policy"]
                expected = pol["kind"] in ("public", "self") or (pol["kind"] == "business" and pol.get("permission") in keys and not pol.get("review_required"))
                url = r["path"]
                for q in r["path_params"]:
                    url = re.sub(r"\{" + q + r"(:path)?\}", str(ids.get(q) or FIXED.get(q) or "TEST-AUDIT-none"), url)
                params = {x["name"]: ids.get(x["name"]) or FIXED.get(x["name"]) or "TEST-AUDIT" for x in r["query"] if x["required"]}
                resp = await c.get(url, headers=h, params=params)
                counts[(expected, resp.status_code)] += 1
                if not expected and resp.status_code < 300:
                    leaks.append({"key": r["key"], "permission": pol.get("permission"), "status": resp.status_code, "body": resp.text[:160]})
            report.append({"user": p["name"], "keys": len(keys), "counts": {f"{k[0]}:{k[1]}": v for k, v in counts.items()}, "leaks": leaks})
    json.dump(report, open("/app/memory/deep_audit/a3c_rights.json", "w"), indent=1)
    for x in report:
        print(x.get("user"), x.get("keys"), x.get("counts"), "LEAKS:", len(x.get("leaks", [])), x.get("error", ""))
        for l in x.get("leaks", [])[:15]:
            print("   ", l["key"], l["permission"], l["status"], l["body"][:90])


if __name__ == "__main__":
    asyncio.run(main())

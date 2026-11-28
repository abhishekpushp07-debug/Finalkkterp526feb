"""Deep Audit A3 (safe probes, nothing can be saved): for every route
  P1 no token, P2 broken token, P6 a method the path does not have (skipped when another route would catch it),
  P3 ST7301 owner asking GET routes with another company's (FU1750) ids, P4 GET with wrong query values.
Usage: cd /app/backend && python /app/memory/deep_audit/a3_probes.py"""
import asyncio
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/memory/deep_audit")
os.chdir("/app/backend")
from a2_get_sweep import FIXED, ID_FROM, LEAK, SKIP  # noqa: E402

INV = "/app/memory/deep_audit/a1_inventory.json"
OUT = "/app/memory/deep_audit/a3_probes.json"
METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
NUMERIC = re.compile(r"^(int|float|Optional\[int\]|Optional\[float\]|int \| None|float \| None|Optional\[(int|float)\])$")


def fill(path, params, ids):
    for p in params:
        path = re.sub(r"\{" + p + r"(:path)?\}", str(ids.get(p) or FIXED.get(p) or "TEST-AUDIT-none"), path)
    return path


def rx(path):
    return re.compile("^" + re.sub(r"\{[^}]+:path\}", ".+", re.sub(r"\{[^}:]+\}", "[^/]+", path)) + "$")


def leak(text):
    return bool(LEAK.search(text[:3000]))


async def main():
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db
    inv = json.load(open(INV))
    routes = inv["routes"]
    st = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    fu = (await raw_db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    owner = await raw_db.users.find_one({"company_id": st, "is_owner": True}, {"_id": 0})
    tok = create_access_token({"user_id": owner["id"], "company_id": st, "pv": owner.get("pin_version", 0)})
    good = {"Authorization": "Bearer " + tok}
    ids_st, ids_fu = {"company_id": st, "user_id": owner["id"]}, {"company_id": fu}
    for name, coll in ID_FROM.items():
        a = await raw_db[coll].find_one({"company_id": st}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        b = await raw_db[coll].find_one({"company_id": fu}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids_st[name] = (a or {}).get("id") or "TEST-AUDIT-none"
        ids_fu[name] = (b or {}).get("id")
    fu_owner = await raw_db.users.find_one({"company_id": fu, "is_owner": True}, {"_id": 0, "id": 1})
    ids_fu["user_id"] = fu_owner and fu_owner["id"]
    out = {"p1": [], "p2": [], "p6": [], "p3": [], "p4": []}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        for r in routes:
            url = fill(r["path"], r["path_params"], {k: "TEST-AUDIT-none" for k in r["path_params"]})
            body = {} if r["method"] in ("POST", "PUT", "PATCH") else None
            for probe, hdr in (("p1", {}), ("p2", {"Authorization": "Bearer TEST-AUDIT.broken.token"})):
                resp = await c.request(r["method"], url, headers=hdr, json=body)
                out[probe].append({"key": r["key"], "kind": r["policy"]["kind"], "status": resp.status_code,
                                   "body": resp.text[:160], "leak": leak(resp.text)})
        paths = {}
        for r in routes:
            paths.setdefault(r["path"], set()).add(r["method"])
        for path, have in paths.items():
            url = fill(path, re.findall(r"\{([^}:]+)", path), {})
            for m in METHODS:
                if m in have:
                    continue
                if any(o["method"] == m and rx(o["path"]).match(url) for o in routes):
                    continue   # another route would take this call: never send it
                resp = await c.request(m, url, headers=good, json={} if m in ("POST", "PUT", "PATCH") else None)
                out["p6"].append({"path": path, "method": m, "status": resp.status_code, "body": resp.text[:120]})
                break
        for r in routes:
            if r["method"] != "GET" or r["path"].startswith(SKIP):
                continue
            q = {x["name"]: ids_st.get(x["name"]) or FIXED.get(x["name"]) or "TEST-AUDIT" for x in r["query"] if x["required"]}
            foreign = [p for p in r["path_params"] if ids_fu.get(p)]
            if foreign:
                url = fill(r["path"], r["path_params"], {**ids_st, **{p: ids_fu[p] for p in foreign}})
                resp = await c.get(url, headers=good, params=q)
                hit = resp.status_code == 200 and any(str(ids_fu[p]) in resp.text for p in foreign)
                out["p3"].append({"key": r["key"], "foreign": foreign, "status": resp.status_code, "echoes_foreign_id": hit,
                                  "mentions_fu1750": fu in resp.text, "bytes": len(resp.content), "body": resp.text[:200]})
            url = fill(r["path"], r["path_params"], ids_st)
            for x in r["query"]:
                n, t = x["name"], x["type"]
                bad = []
                if NUMERIC.match(t) or n in ("limit", "page", "skip", "offset", "page_size", "per_page"):
                    bad = ["TEST-AUDIT-abc", "-1"]
                elif "bool" in t:
                    bad = ["TEST-AUDIT-abc"]
                elif re.search(r"date|day|month|^fy$|from|to$", n):
                    bad = ["TEST-AUDIT-abc", "2026-13-45"]
                for v in bad:
                    resp = await c.get(url, headers=good, params={**q, n: v})
                    out["p4"].append({"key": r["key"], "param": n, "type": t, "value": v, "status": resp.status_code,
                                      "leak": leak(resp.text), "body": resp.text[:200]})
    json.dump(out, open(OUT, "w"), indent=1)
    for k in ("p1", "p2"):
        print(k, Counter((x["kind"], x["status"]) for x in out[k]).most_common())
    print("p6", Counter(x["status"] for x in out["p6"]).most_common())
    print("p3", Counter((x["status"], x["echoes_foreign_id"]) for x in out["p3"]).most_common())
    print("p4", Counter(x["status"] for x in out["p4"]).most_common(), "| leaks", sum(x["leak"] for x in out["p4"]))


if __name__ == "__main__":
    asyncio.run(main())

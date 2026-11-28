"""Deep Audit A2b (read-only): how each response field is written across all GET routes (ST7301 owner, in-process).
For every key: the value kinds seen (number / numeric text / date text formats / bool / null ...) and in which routes.
Usage: cd /app/backend && python /app/memory/deep_audit/a2b_census.py"""
import asyncio
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/memory/deep_audit")
os.chdir("/app/backend")
from a2_get_sweep import FIXED, SKIP, samples  # noqa: E402

OUT = "/app/memory/deep_audit/a2b_census.json"
PATTERNS = [
    ("date", re.compile(r"^\d{4}-\d{2}-\d{2}$")),
    ("datetime_z", re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")),
    ("datetime_offset", re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?[+-]\d{2}:\d{2}$")),
    ("datetime_naive", re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?$")),
    ("dd/mm/yyyy", re.compile(r"^\d{2}[/-]\d{2}[/-]\d{4}$")),
    ("numeric_text", re.compile(r"^-?[\d,]+(\.\d+)?$")),
    ("money_text", re.compile(r"^-?₹\s?[\d,]+(\.\d+)?$")),
    ("uuid", re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")),
    ("objectid_hex", re.compile(r"^[0-9a-f]{24}$")),
]
WATCH = re.compile(r"(amount|total|balance|value|rate|qty|quantity|tds|gst|cost|due|paid|received|^date$|_date$|_at$|^id$|_id$|^count$|_count$)", re.I)


def kind(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, (dict, list)):
        return type(v).__name__
    s = str(v)
    if s == "":
        return "empty_text"
    for name, rx in PATTERNS:
        if rx.match(s):
            return name
    return "text"


def walk(v, route, census, depth=0):
    if depth > 6:
        return
    if isinstance(v, dict):
        for k, x in v.items():
            if WATCH.search(k) and not isinstance(x, (dict, list)):
                census[k][kind(x)].add(route)
            walk(x, route, census, depth + 1)
    elif isinstance(v, list):
        for x in v[:25]:
            walk(x, route, census, depth + 1)


async def main():
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db
    inv = json.load(open("/app/memory/deep_audit/a1_inventory.json"))
    c = await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    cid = c["id"]
    owner = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
    ids = await samples(raw_db, cid)
    ids.update({"company_id": cid, "user_id": owner["id"]})
    census = defaultdict(lambda: defaultdict(set))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as client:
        for r in inv["routes"]:
            if r["method"] != "GET" or r["path"].startswith(SKIP):
                continue
            path = r["path"]
            for p in r["path_params"]:
                path = re.sub(r"\{" + p + r"(:path)?\}", str(ids.get(p) or FIXED.get(p) or "TEST-AUDIT-none"), path)
            params = {q["name"]: ids.get(q["name"]) or FIXED.get(q["name"]) or "TEST-AUDIT" for q in r["query"] if q["required"]}
            resp = await client.get(path, headers=h, params=params)
            if resp.status_code == 200 and "json" in resp.headers.get("content-type", ""):
                walk(resp.json(), r["key"], census)
    out = {k: {kk: sorted(vv) for kk, vv in kinds.items()} for k, kinds in census.items()}
    json.dump(out, open(OUT, "w"), indent=1, sort_keys=True)
    mixed = {k: {kk: len(vv) for kk, vv in kinds.items()} for k, kinds in out.items()
             if len(set(kinds) - {"null"}) > 1}
    print("keys watched", len(out), "| keys written more than one way", len(mixed))
    for k, v in sorted(mixed.items(), key=lambda kv: -sum(kv[1].values()))[:80]:
        print(" ", k, v)


if __name__ == "__main__":
    asyncio.run(main())

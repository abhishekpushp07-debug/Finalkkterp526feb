"""Company wall: as the Owner of ST7301 and of WA2606, read every website GET address (no path part, or a path part filled with the company's
own first site / party / staff / wallet / item), every phone pipeline report and list, and look for any id that belongs to ANOTHER company.
Read-only (GET only, as the two writable test companies). python tests/walls/check_company_walls.py [--quick]   (from /app/backend). Exit 1 on a leak."""
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

BACKEND = os.environ.get("BACKEND_DIR", "/app/backend")   # a throwaway copy only for the planted-mistake proof (plant_wall_mistakes.py)
os.chdir(BACKEND)
sys.path.insert(0, BACKEND)
os.environ.setdefault("NIGHTLY_CI_SCHEDULER", "disabled")
OUT = Path("/app/memory/walls")
COMPANIES = ("ST7301", "WA2606")
SKIP = re.compile(r"cron|webhook|backup|migrat|seed|cleanup|purge|reset|/run|trigger|night|prewarm|export|download|/file|pdf|excel|xlsx|zip|csv|"
                  r"tally-xml|logout|unlink|token|send|share|notify|email|whatsapp|sms|health|debug|stream|events|sse|/ws|/ceo|/ci/|/admin/", re.I)
FILL = {"site_id": "sites", "party_id": "parties", "staff_id": "salary_staff", "wallet_id": "roznamcha_wallets", "item_id": "items", "report_id": None, "key": None}
ONLY = os.environ.get("WALL_PATHS", "")   # a regex: only these addresses (the planted-mistake proof)
PARAMS = ({}, {"date_from": "2026-04-01", "date_to": "2026-12-31", "from_date": "2026-04-01", "to_date": "2026-12-31"})


def owners(db) -> dict[str, str]:
    """id -> company_id of every record that belongs to a real company (not the shared catalogs such as '__catalog__')."""
    real, out = {c["id"] for c in db.companies.find({}, {"_id": 0, "id": 1})}, {}
    for name in db.list_collection_names():
        for doc in db[name].find({"id": {"$type": "string"}, "company_id": {"$type": "string"}}, {"_id": 0, "id": 1, "company_id": 1}):
            if doc["company_id"] in real:
                out[doc["id"]] = doc["company_id"]
    return out


def strings(value: object, path: str = "$"):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k, f"{path}.<key>"
            yield from strings(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value[:5000]):
            yield from strings(v, f"{path}[{i}]")
    elif isinstance(value, str):
        yield value, path


def addresses(app, registry, lists, own: dict[str, str]) -> list[str]:
    paths = []
    for r in app.routes:
        if not hasattr(r, "methods") or "GET" not in r.methods or not r.path.startswith("/api") or SKIP.search(r.path):
            continue
        parts = re.findall(r"{(\w+)}", r.path)
        if all(p in own for p in parts):
            paths.append(re.sub(r"{(\w+)}", lambda m: own[m.group(1)], r.path))
    paths += [f"/api/owner-app/v1/reports/{rid}" for rid, s in registry.REPORTS.items() if s.get("read") and not s.get("child_of")]
    paths += [f"/api/owner-app/v1/lists/{key}" for key in lists.LISTS]
    return sorted(set(paths))


async def crawl(code: str, quick: bool) -> dict:
    import httpx
    import server
    from auth import create_access_token
    from owner_app import lists, registry
    from pymongo import MongoClient
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    cid = db.companies.find_one({"code": code})["id"]
    user = db.users.find_one({"company_id": cid, "is_owner": True})
    first = lambda coll: (db[coll].find_one({"company_id": cid}, {"_id": 0, "id": 1}, sort=[("id", 1)]) or {}).get("id")  # noqa: E731
    own = {k: first(v) for k, v in FILL.items() if v and first(v)}
    head = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
    foreign = {i: c for i, c in OWNERS.items() if c != cid}
    paths = [p for p in addresses(server.app, registry, lists, own) if re.search(ONLY, p)][: 40 if quick else None]
    leaks, status, gate = [], {}, asyncio.Semaphore(4)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180) as client:
        async def read(path: str, params: dict) -> None:
            async with gate:
                try:
                    r = await client.get(path, params=params, headers=head)
                except Exception as error:   # noqa: BLE001  one address that breaks is written down, the crawl goes on
                    status[f"{path} {params}"] = f"error {type(error).__name__}"
                    return
            status[f"{path} {json.dumps(params)}"] = r.status_code
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json"):
                for text, where in strings(r.json()):
                    if text in foreign:
                        leaks.append({"path": path, "params": params, "id": text, "of_company": foreign[text], "at": where})
        await asyncio.gather(*(read(p, q) for p in paths for q in PARAMS))
    return {"code": code, "addresses": len(paths), "calls": len(status), "ok_200": sum(1 for s in status.values() if s == 200),
            "leaks": leaks, "status": status}


if __name__ == "__main__":
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv(f"{BACKEND}/.env")
    OWNERS = owners(MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]])
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0

    async def both() -> list[tuple[dict, float]]:
        out = []
        for code in COMPANIES:
            t = time.time()
            out.append((await crawl(code, "--quick" in sys.argv), t))
        return out
    for res, t in asyncio.run(both()):
        code = res["code"]
        (OUT / f"company_walls_{code}.json").write_text(json.dumps(res, default=str, indent=1))
        where = sorted({(x["path"], x["of_company"]) for x in res["leaks"]})
        print(f"{'BAD' if where else 'OK '} {code}: {res['addresses']} addresses, {res['calls']} reads ({res['ok_200']} answered 200) in {time.time() - t:.0f}s,"
              f" ids of another company: {len(res['leaks'])} at {where[:10]}")
        bad += bool(where)
    print("records with an owner:", len(OWNERS))
    sys.exit(1 if bad else 0)

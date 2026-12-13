"""Site wall: as the site-limited person of ST7301 (S1 Site Supervisor, one site), read the same addresses as the company wall and look for
any entry (bill, challan, payment, kharcha, receipt, salary, labour, P2, trip, kiraya ...) of a site that is not his. Read-only (GET only).
python tests/walls/check_site_walls.py [--quick]   (from /app/backend). Exit 1 when an entry of another site is shown."""
import asyncio
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_company_walls import BACKEND, ONLY, OUT, PARAMS, addresses, strings  # noqa: E402

CODE, PHONE = "ST7301", "9111107302"
ENTRIES = ("payments", "labour_register", "salary_slips", "bills", "challans", "salary_payments", "roznamcha_entries", "subcontracts", "sc_deals",
           "p2_receipts", "p2_expenses", "trip_register", "govt_receipts", "kiraya_register", "roznamcha_expenses", "other_income", "staff_advances",
           "fd_master", "bg_master", "loans_v2", "agreements", "bg_expenses", "bg_charges", "fd_income")


async def crawl(quick: bool) -> dict:
    import httpx
    import server
    from auth import create_access_token
    from owner_app import lists, registry
    from pymongo import MongoClient
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    cid = db.companies.find_one({"code": CODE})["id"]
    user = db.users.find_one({"company_id": cid, "phone": PHONE})
    mine = set(user["assigned_site_ids"])
    other = {d["id"]: (name, d["site_id"]) for name in ENTRIES
             for d in db[name].find({"company_id": cid, "site_id": {"$nin": list(mine), "$type": "string"}, "id": {"$type": "string"}}, {"_id": 0, "id": 1, "site_id": 1})}
    own = {"site_id": sorted(mine)[0]}
    head = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
    paths = [p for p in addresses(server.app, registry, lists, own) if re.search(ONLY, p)][: 40 if quick else None]
    seen, status, gate = [], {}, asyncio.Semaphore(4)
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
                seen.extend({"path": path, "params": params, "id": t, "kind": other[t][0], "site": other[t][1], "at": w} for t, w in strings(r.json()) if t in other)
        await asyncio.gather(*(read(p, q) for p in paths for q in PARAMS))
    return {"code": CODE, "person": PHONE, "his_sites": sorted(mine), "addresses": len(paths), "calls": len(status),
            "ok_200": sum(1 for s in status.values() if s == 200), "other_site_entries": seen, "status": status}


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(f"{BACKEND}/.env")
    t = time.time()
    res = asyncio.run(crawl("--quick" in sys.argv))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "site_walls_ST7301_S1.json").write_text(json.dumps(res, default=str, indent=1))
    where = sorted({(x["path"], x["kind"]) for x in res["other_site_entries"]})
    print(f"{'BAD' if where else 'OK '} {CODE} S1 Site Supervisor: {res['addresses']} addresses, {res['calls']} reads ({res['ok_200']} answered 200) in {time.time() - t:.0f}s,"
          f" entries of another site: {len(res['other_site_entries'])} at {where[:12]}")
    sys.exit(1 if where else 0)

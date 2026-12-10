"""Pocket 6: Run check. ST7301 client (portal test client) and read-only owners of two more companies.
1 the 4 Insights reports: client-side and owner-side all lines equal; 2 a changed Paid on one party line and one party-type Status is named with
its party / type and both amounts; 3 a client with no report chosen is never 'sab theek' (message); 4 the real check again (all reports)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
from server import app  # noqa: E402
from check_client_portal_st7301 import NAME  # noqa: E402

FOUR = ("company-insights.suppliers", "company-insights.parties", "company-insights.site-suppliers", "company-insights.site-parties")


async def main():
    from client_portal import checker
    from owner_app import registry
    out = {}
    st = db.companies.find_one({"code": "ST7301"})["id"]
    client = db.client_companies.find_one({"company_id": st, "name": NAME}, {"_id": 0, "id": 1})
    req, user, sid = await checker.client_reader(app, st, client["id"])
    try:
        res = {rid: await checker.numbers(req, user, rid) for rid in FOUR}
        out["1a client side: ok / lines"] = {rid.split(".")[1]: (n["ok"], len(n["lines"])) for rid, n in res.items()}
        real = registry.run

        async def bent(reader, who, rid, query):
            got = await real(reader, who, rid, query)
            if rid == "company-insights.parties" and not query.get("open"):
                for blk in got[0]["blocks"]:
                    if blk and blk["type"] == "table" and blk["rows"]:
                        blk["rows"][0]["paid" if blk.get("title") != "Party types" else "status"] += 1
            return got
        registry.run = bent
        try:
            n = await checker.numbers(req, user, "company-insights.parties")
        finally:
            registry.run = real
        misses = [(x["name"], x["left"], x["right"]) for x in n["lines"] if not x["ok"]]
        out["2 changed Paid / type Status named with amounts"] = (n["ok"], misses[:4])
    finally:
        db.client_portal_sessions.update_one({"id": sid}, {"$set": {"status": "closed"}}) if "client_portal_sessions" in db.list_collection_names() else None
    for code in ("ST7301", "LO2600", "WA2606"):
        c = db.companies.find_one({"code": code})
        if not c:
            continue
        oreq, person = await checker.owner_reader(app, c["id"])
        if not oreq:
            out[f"1b owner {code}"] = "no owner"
            continue
        res = {rid: await checker.numbers(oreq, person, rid) for rid in FOUR}
        out[f"1b owner {code} (read only): ok / lines"] = {rid.split(".")[1]: (n["ok"], len(n["lines"]), [x["name"] for x in n["lines"] if not x["ok"]][:2]) for rid, n in res.items()}
    real_portal = checker.portal_of
    checker.portal_of = lambda doc: {**real_portal(doc), "reports": []}
    try:
        empty = await checker.check_client(app, st, client["id"], "Pocket 6 test")
    finally:
        checker.portal_of = real_portal
    out["3 no report chosen"] = (empty["ok"], empty.get("message"))
    again = await checker.check_client(app, st, client["id"], "Pocket 6 test")
    out["4 real check again"] = (again["ok"], len(again["reports"]), [(r["id"], r.get("error"), r.get("why")) for r in again["reports"] if not r["ok"]][:3])
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)

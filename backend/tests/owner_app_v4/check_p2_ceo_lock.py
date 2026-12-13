"""Phase 2 pocket O9: the CEO panel shows a locked company's name only (no figures, no lists). Read-only: the lock is simulated in-process."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
from fastapi import HTTPException

import emergency_lock
from deps import db
from routers import ceo

BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


async def main():
    co = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1, "name": 1})
    cid = co["id"]
    me = {"phone": os.environ.get("CEO_PHONE", "ceo"), "is_ceo": True}
    kw = {"from_date": "2026-04-01", "to_date": "2026-12-31"}
    before_k = await ceo.ceo_company_kpis(cid, ceo=me, **kw)
    before_o = await ceo.ceo_overview(ceo=me, segment=None, **kw)
    ok(not before_k.get("figures_hidden") and before_k["financials"], "unlocked: figures shown")

    real_is, real_ids = emergency_lock.is_locked, emergency_lock.locked_ids

    async def is_locked(x):
        return x == cid

    async def locked_ids():
        return {cid}
    emergency_lock.is_locked, emergency_lock.locked_ids = is_locked, locked_ids
    try:
        k = await ceo.ceo_company_kpis(cid, ceo=me, **kw)
        ok(k.get("figures_hidden") and k["company_name"] == co["name"] and k["financials"] == {} and k["masters"] == {} and k["top_parties"] == [],
           "locked: kpis name only")
        for fn, key in (("ceo_company_bills", "bills"), ("ceo_company_payments", "payments"), ("ceo_company_challans", "challans"),
                        ("ceo_company_expenses", "expenses"), ("ceo_company_govt_receipts", "receipts")):
            r = await getattr(ceo, fn)(cid, ceo=me, **kw)
            ok(r.get("figures_hidden") and r[key] == [] and r["total"] == 0, f"locked: {fn} empty")
        a = await ceo.ceo_company_activity(cid, ceo=me)
        ok(a.get("figures_hidden") and a["activities"] == [], "locked: activity empty")
        try:
            await ceo.ceo_export_bills(cid, ceo=me, **kw)
            ok(False, "locked: export refused")
        except HTTPException as e:
            ok(e.status_code == 403, "locked: export refused")
        cards = (await ceo.ceo_companies(ceo=me))["companies"]
        mine = [c for c in cards if c["company_id"] == cid]
        ok(len(mine) == 1 and mine[0]["figures_hidden"] and mine[0]["bills_value"] == 0 and mine[0]["owner_phone"] == "",
           "locked: companies card name only")
        ok(all(not c.get("figures_hidden") for c in cards if c["company_id"] != cid), "other companies unchanged")
        al = await ceo.ceo_alerts(ceo=me, severity=None, limit=200)
        ok(cid not in str(al) and co["name"] not in str(al), "locked: no alert")
        after_o = await ceo.ceo_overview(ceo=me, segment=None, **kw)
        print("overview before", {k: before_o.get(k) for k in list(before_o)[:12]})
        print("overview after ", {k: after_o.get(k) for k in list(after_o)[:12]})
        ok(str(before_o) != str(after_o), "locked: overview figures drop the company")
    finally:
        emergency_lock.is_locked, emergency_lock.locked_ids = real_is, real_ids
    again = await ceo.ceo_company_kpis(cid, ceo=me, **kw)
    ok(not again.get("figures_hidden"), "unlock: figures back")
    print("BAD", len(BAD), BAD)


asyncio.run(main())
sys.exit(1 if BAD else 0)

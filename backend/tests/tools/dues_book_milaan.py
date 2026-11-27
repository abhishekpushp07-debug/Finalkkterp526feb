import asyncio, os, sys, json
sys.path.insert(0, '/app/backend'); os.chdir('/app/backend')
import server
from deps import raw_db
import dues_book
from supplier_settlement import money
from routers.reports_simple import total_party_dues
from routers.outstanding import outstanding_payables
from control_sources import today_ist
async def main():
    async for c in raw_db.companies.find({}, {"_id": 0, "id": 1, "code": 1, "name": 1}):
        u = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
        if not u: continue
        b = await dues_book.book(u)
        mine = {p["id"]: p for t in b["types"] for p in t["parties"]}
        card = await total_party_dues("1900-01-01", today_ist(), None, None, u)
        theirs = {}
        for t in card["party_types"]:
            for i in t.get("individuals", []):
                theirs[i["party_id"]] = (t["party_type"], i)
        pay = await outstanding_payables(None, None, None, None, None, None, u)
        outs = {r["party_id"]: r for r in pay["data"] if r.get("party_id")}
        print("=====", c["code"], "book people", len(mine), "card people", len(theirs), "card nonzero", sum(1 for _, i in theirs.values() if i["subtotal"]["bill_total"] or i["subtotal"]["pay_total"]), "outstanding rows", len(pay["data"]), "summary", pay["summary"])
        same = diff = 0
        for pid, p in mine.items():
            ct = theirs.get(pid)
            cs = ct[1]["subtotal"]["status"] if ct else None
            o = outs.get(pid)
            op = -o["pending"] if o else None
            if cs is not None and money(cs) == p["balance"]:
                same += 1
            else:
                diff += 1
                if diff <= 12: print("  DIFF", p["name"][:28], p["type"], "book", p["balance"], "card", cs, "outstanding", op)
        only_card = [(t, i["party_name"], i["subtotal"]) for pid, (t, i) in theirs.items() if pid not in mine and (i["subtotal"]["bill_total"] or i["subtotal"]["pay_total"])]
        print("  same", same, "diff", diff, "only on card (non-zero):", only_card[:8])
        odiff = [(mine[pid]["name"], mine[pid]["balance"], -r["pending"]) for pid, r in outs.items() if pid in mine and money(-r["pending"]) != mine[pid]["balance"]]
        onot = [(r["party_name"], r["pending"]) for pid, r in outs.items() if pid not in mine]
        print("  outstanding differing", odiff[:8], "| outstanding rows not in book", onot[:8], "| rows w/o party", [(r.get("party_name"), r.get("party_type"), r.get("pending")) for r in pay["data"] if not r.get("party_id")][:6])
asyncio.run(main())

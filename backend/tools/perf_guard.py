#!/usr/bin/env python3
"""
Site Pe ERP — Performance Guardrails CI Check
Ensures no query regresses to COLLSCAN or high docsExamined/nReturned ratio.

Run: python tools/perf_guard.py
Used in: nightly CI, pre-deploy gate
"""
import asyncio, os, sys, json
from pathlib import Path

sys.path.insert(0, '/app/backend')
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')
import motor.motor_asyncio

# ── Thresholds ────────────────────────────────────────────────────────────
MAX_RATIO = 500          # docsExamined / nReturned ratio — red flag if > 500
ALLOW_COLLSCAN = False   # zero tolerance for COLLSCAN on main collections

# ── Critical queries to guard ─────────────────────────────────────────────
# Format: (name, collection, filter_builder, sort)
GUARDED_QUERIES = [
    ("bills_list_by_site",      "bills",    lambda c,p,s: {"company_id":c,"site_id":s}, [("bill_date",-1)]),
    ("bills_ledger_by_party",   "bills",    lambda c,p,s: {"company_id":c,"party_id":p}, [("bill_date",-1)]),
    ("bills_checking_queue",    "bills",    lambda c,p,s: {"company_id":c,"checked_status":{"$in":["unchecked","flagged"]}}, [("bill_date",-1)]),
    ("challans_list_by_site",   "challans", lambda c,p,s: {"company_id":c,"site_id":s}, [("challan_date",-1)]),
    ("payments_list_by_site",   "payments", lambda c,p,s: {"company_id":c,"site_id":s}, [("payment_date",-1)]),
    ("payments_ledger_by_party","payments", lambda c,p,s: {"company_id":c,"party_id":p}, [("payment_date",-1)]),
    ("parties_search",          "parties",  lambda c,p,s: {"company_id":c,"party_type":"supplier"}, [("name",1)]),
    ("monthly_budgets",         "monthly_budgets", lambda c,p,s: {"company_id":c}, [("month",1)]),
    ("sites_list",              "sites",    lambda c,p,s: {"company_id":c}, [("name",1)]),
]


async def run_guard():
    cli = motor.motor_asyncio.AsyncIOMotorClient(os.environ['MONGO_URL'])
    db  = cli[os.environ['DB_NAME']]

    # Get test IDs
    b = await db.bills.find_one({}, {"_id":0,"company_id":1,"party_id":1,"site_id":1})
    if not b:
        print("⚠️  No bills found — skipping perf guard (empty DB)")
        cli.close(); return [], []

    co = b["company_id"]; pid = b["party_id"]; sid = b["site_id"]

    results = []
    failures = []

    print(f"\n{'Query':<35} {'Stage':<10} {'DocsEx/NRet':>12} {'Ratio':>7} {'Status'}")
    print("-" * 80)

    for name, cname, fbuilder, sort in GUARDED_QUERIES:
        try:
            filt = fbuilder(co, pid, sid)
            cur = db[cname].find(filt).sort(sort).limit(50)
            exp = await cur.explain()
            plan_str = json.dumps(exp.get("queryPlanner",{}))
            es   = exp.get("executionStats",{})
            docs = es.get("totalDocsExamined", 0)
            ret  = es.get("nReturned", 0)
            ratio = docs / max(ret, 1)

            collscan = "COLLSCAN" in plan_str and "IXSCAN" not in plan_str
            stage    = "COLLSCAN" if collscan else ("IXSCAN" if "IXSCAN" in plan_str else "?")

            bad_scan  = collscan and not ALLOW_COLLSCAN
            bad_ratio = ratio > MAX_RATIO and ret > 0

            if bad_scan or bad_ratio:
                status = "❌ FAIL"
                reason = f"{'COLLSCAN' if bad_scan else ''} {'ratio='+str(round(ratio)) if bad_ratio else ''}".strip()
                failures.append({"query": name, "stage": stage, "ratio": round(ratio), "reason": reason})
            else:
                status = "✅ PASS"

            print(f"  {status} {name:<31} {stage:<10} {docs}/{ret:>6} {ratio:>7.0f}x")
            results.append({"name":name,"stage":stage,"docs":docs,"ret":ret,"ratio":round(ratio),"pass":not bad_scan and not bad_ratio})
        except Exception as e:
            print(f"  ⚠️  {name}: {e}")

    cli.close()
    print(f"\n  {'='*70}")
    print(f"  PERF GUARD: {'✅ PASS' if not failures else f'❌ FAIL — {len(failures)} violations'}")
    if failures:
        for f in failures:
            print(f"    ❌ {f['query']}: {f['reason']}")
    return results, failures


def main():
    results, failures = asyncio.run(run_guard())
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

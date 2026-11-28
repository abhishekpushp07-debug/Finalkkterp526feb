"""Pocket D2 (2026-11-29): every period-preset report of /api/reports read in-process with one code copy, nothing saved.
Run before and after the IST-date fix (between 00:00 and 05:30 IST the two differ only in the day the period ends/starts).
Usage: cd <backend> && python /app/backend/tests/tools/d2_period_snap.py OUT.json"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.getcwd())
sys.path.insert(0, "/app/backend/tests/tools")
from p21_full_compare import clean  # noqa: E402

PATHS = ['/financial/summary', '/financial/bills-analysis', '/financial/payments-analysis', '/financial/receipts-analysis', '/financial/expenses-analysis',
         '/financial/cash-flow', '/financial/profitability', '/financial/tax-summary', '/financial/bank-reconciliation', '/inventory/stock-summary',
         '/inventory/movement-summary', '/inventory/grn-register', '/inventory/consumption-analysis', '/inventory/transfer-register',
         '/inventory/reorder-analysis', '/inventory/abc-analysis', '/inventory/dead-stock', '/inventory/rate-variance', '/inventory/supplier-wise-purchase',
         '/inventory/site-wise-stock', '/inventory/expiry-tracking', '/projects/site-performance', '/projects/cost-analysis',
         '/projects/resource-utilization', '/projects/labour-analysis', '/projects/equipment-utilization', '/projects/subcontractor-performance',
         '/parties/supplier-analysis', '/parties/ledger/{party_id}', '/parties/subcontractor-analysis', '/parties/labour-contractor-analysis',
         '/parties/payment-history', '/parties/new-parties', '/parties/rate-comparison', '/parties/compliance-status', '/parties/transaction-summary',
         '/operations/challan-register', '/operations/checking-status', '/operations/audit-trail', '/operations/user-activity',
         '/operations/exception-report', '/operations/compliance-checklist', '/operations/kpi-dashboard', '/operations/mismatch-report',
         '/operations/summary-dashboard']   # every /api/reports route whose preset goes through get_date_range (2026-11-29)
PARTY = "a98c0202-ae8b-4fc1-be46-617a5aeaacd4"   # TEST P15 TDS Supplier (ST7301), for the two party routes
ASKS = [("fy", {"period": "fy"}), ("today", {"period": "today"}), ("month", {"period": "month"}),
        ("typed", {"from_date": "2026-04-01", "to_date": "2026-11-28"})]


async def main(path):
    import httpx
    import server
    from auth import create_access_token
    from deps import raw_db
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300)
    c = await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    owner = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": c["id"], "pv": owner.get("pin_version", 0)})}
    out = {}
    for p in PATHS:
        for name, params in ASKS:
            r = await client.get("/api/reports" + p.replace("{party_id}", PARTY), headers=h, params={**params, "party_id": PARTY})
            out[f"{p}?{name}"] = clean(r.json()) if r.status_code == 200 else {"status": r.status_code, "body": r.text[:200]}
    await client.aclose()
    json.dump(out, open(path, "w"), sort_keys=True, default=str)
    print("saved", path, len(out))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))

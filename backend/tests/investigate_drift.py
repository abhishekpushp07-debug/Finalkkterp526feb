"""Quick investigation of the 1000 diff in company GOLDEN_A."""
import asyncio
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from deps import db

async def investigate():
    cid = "d584ffa5-3c0f-5558-9f95-eda8944789ae"  # GOLDEN_A (0001)

    sites = await db.sites.find(
        {"company_id": cid, "status": "active"},
        {"_id": 0, "id": 1, "name": 1, "is_office": 1}
    ).to_list(50)
    print("=== SITES ===")
    non_office_ids = []
    office_ids = []
    for s in sites:
        bq = {"company_id": cid, "site_id": s["id"], "bill_type": {"$ne": "site_transfer_bill"}}
        bills = await db.bills.find(bq, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(100)
        total = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        is_off = s.get("is_office", False)
        print(f"  {s['name']:25s} office={is_off} bills={len(bills)} total={total}")
        if is_off:
            office_ids.append(s["id"])
        else:
            non_office_ids.append(s["id"])

    # All non-transfer bills
    all_bills = await db.bills.find(
        {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}},
        {"_id": 0, "site_id": 1, "grand_total": 1, "total_amount": 1, "bill_type": 1, "bill_no": 1}
    ).to_list(200)

    all_site_ids = [s["id"] for s in sites]
    total_all = sum(b.get("grand_total", b.get("total_amount", 0)) for b in all_bills)
    total_non_office = sum(b.get("grand_total", b.get("total_amount", 0)) for b in all_bills if b["site_id"] in non_office_ids)
    total_office = sum(b.get("grand_total", b.get("total_amount", 0)) for b in all_bills if b["site_id"] in office_ids)

    print(f"\n=== BILL TOTALS (non-transfer, {len(all_bills)} bills) ===")
    print(f"  Total ALL:        {total_all}")
    print(f"  Non-office sites: {total_non_office}")
    print(f"  Office sites:     {total_office}")
    print(f"  Diff:             {total_all - total_non_office}")

    # Find office/orphan bills
    print("\n=== OFFICE SITE BILLS ===")
    for b in all_bills:
        if b["site_id"] in office_ids:
            gt = b.get("grand_total", b.get("total_amount", 0))
            print(f"  bill_no={b.get('bill_no','N/A')} amount={gt} site_id={b['site_id']}")

    # Check if endpoint include_office=false still queries all bills
    print("\n=== ORACLE vs ENDPOINT LOGIC CHECK ===")
    # Oracle with non-office site_ids
    from report_logic_canonical.oracle import canonical_bills
    oracle_non_office, _ = await canonical_bills(cid, None, None, non_office_ids)
    oracle_all, _ = await canonical_bills(cid, None, None, None)
    print(f"  Oracle (all sites):       {oracle_all}")
    print(f"  Oracle (non-office only): {oracle_non_office}")
    print(f"  Oracle diff:              {oracle_all - oracle_non_office}")

asyncio.get_event_loop().run_until_complete(investigate())

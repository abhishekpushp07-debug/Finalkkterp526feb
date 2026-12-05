import asyncio, os, sys
sys.path.insert(0, os.getcwd())
async def main():
    import server  # noqa
    from deps import db
    from rejected_cash import live
    w = await db.roznamcha_wallets.find_one({"name": "TEST P9 Office Cash"}, {"_id": 0})
    rows = await db.roznamcha_entries.find(live({"company_id": w["company_id"], "wallet_id": w["id"]}), {"_id": 0}).to_list(None)
    bal = w.get("opening_balance", 0) + sum(r["amount"] if r["entry_type"] == "CREDIT" else -r["amount"] for r in rows)
    print("cached", w.get("current_balance"), "ledger", round(bal, 2))
    for d in await db.p2_deals.find({"company_id": w["company_id"]}, {"_id": 0, "deal_no": 1, "status": 1, "received_total": 1, "pending_amount": 1, "checked_status": 1}).sort("deal_no", 1).to_list(None):
        print(d)
asyncio.run(main())

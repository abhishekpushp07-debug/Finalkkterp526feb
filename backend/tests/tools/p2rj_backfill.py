"""Phase 7 backfill (Preview test data, made before the P2 Rejected rule): bring final Rejected P2 entries in line with what a Reject
does now. Run from /app/backend:  python tests/tools/p2rj_backfill.py [--apply]   (default: dry run, prints the plan).
- Rejected collection: its wallet line stops counting (cash back = the credit leaves the wallet; refused if a wallet day goes below 0).
- Rejected collection that was later cancelled (old rule: cancel was the fix): that cancel undid an entry that is already out, so it counts
  nowhere too: checked_status rejected, legacy_rule_fix (why), legacy_check (its old checking kept), its wallet line out. Net = as before.
- Rejected cancel: R3 (its collection live again). Rejected deal: commission out; Rejected deal cancel: deal live again.
Nothing is deleted; every change has an audit line."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.getcwd())
APPLY = "--apply" in sys.argv
FIXTURE = "/app/test_reports/p2rj/fixture.json"
WHY = "Cancel of a Rejected collection made before rule R1 (2026-12-05): the collection is already out, so this cancel counts nowhere"
CHECK = ("checked_status", "checked_by", "checked_at", "checker_comment", "flagged_by", "flagged_at", "flag_reason", "flag_kind", "flagged_by_name")


async def main():
    import server  # noqa: F401
    from deps import create_audit_log, db
    from factory_cash import refresh_balance
    from p2_rejects import cancel_rejected, stamp
    from rejected_cash import live
    from rejected_rule import COUNTS
    from routers.p2 import _recalc_deal
    mine = set(json.load(open(FIXTURE)).values()) if os.path.exists(FIXTURE) else set()
    system = {"id": "system-p2rj-backfill", "name": "P2 rule backfill"}
    plan, wallets, deals, gone = [], set(), set(), []

    async def legs_out(cid, receipt_id, label):
        for leg in await db.roznamcha_entries.find(live({"company_id": cid, "source_receipt_id": receipt_id}), {"_id": 0}).to_list(None):
            plan.append(f"  wallet line {leg.get('entry_no')} {leg['entry_type']} {leg['amount']} out ({label})")
            wallets.add((cid, leg["wallet_id"]))
            gone.append(leg)
            if APPLY:
                await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": {"source_rejected": True, "updated_at": stamp()}})
                await create_audit_log(cid, "roznamcha_entry", leg["id"], "rejected_cash_back", system["id"], system["name"], leg, {"source_rejected": True})

    for r in await db.p2_receipts.find({"checked_status": "rejected"}, {"_id": 0}).to_list(None):
        if r["id"] in mine or r.get("legacy_rule_fix"):  # already brought in line (a re-run must not undo it)
            continue
        cid = r["company_id"]
        deals.add((cid, r["p2_deal_id"]))
        if r.get("reverses_receipt_id"):
            plan.append(f"{r['receipt_no']}: Rejected cancel -> its collection live again")
            if APPLY:
                await db.p2_receipts.update_one({"company_id": cid, "id": r["reverses_receipt_id"], "reversal_id": r["id"]},
                                                {"$unset": {"reversal_id": "", "reversal_date": ""}})
            await legs_out(cid, r["id"], "Rejected cancel")
            continue
        plan.append(f"{r['receipt_no']}: Rejected collection {r.get('amount_received')} {r.get('mode')}")
        await legs_out(cid, r["id"], "Rejected collection")
        for contra in await db.p2_receipts.find({"company_id": cid, "reverses_receipt_id": r["id"], **COUNTS}, {"_id": 0}).to_list(None):
            plan.append(f"  {contra['receipt_no']}: its old-rule cancel ({contra.get('checked_status')}) counts nowhere too")
            if APPLY:
                kept = {k: contra.get(k) for k in CHECK if contra.get(k) is not None}
                await db.p2_receipts.update_one({"company_id": cid, "id": contra["id"]},
                                                {"$set": {"checked_status": "rejected", "legacy_rule_fix": WHY, "legacy_check": kept, "updated_at": stamp()}})
                await create_audit_log(cid, "p2_receipt", contra["id"], "legacy_rule_fix", system["id"], system["name"], kept, {"checked_status": "rejected", "why": WHY})
            await legs_out(cid, contra["id"], "old-rule cancel")
    for d in await db.p2_deals.find({"checked_status": "rejected"}, {"_id": 0}).to_list(None):
        if d["id"] in mine:
            continue
        plan.append(f"{d['deal_no']}: Rejected deal ({d.get('status')})")
        if APPLY:
            if d.get("status") == "CANCELLED":
                await cancel_rejected({**system, "company_id": d["company_id"]}, d)
            else:
                await db.p2_expenses.update_many({"company_id": d["company_id"], "p2_deal_id": d["id"], **COUNTS},
                                                 {"$set": {"checked_status": "rejected", "deal_rejected": True, "updated_at": stamp()}})
    # every touched wallet stays solvent day by day (lowest running balance before -> after)
    for cid, wallet_id in wallets:
        wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": wallet_id}, {"_id": 0})
        days = {}
        for row in await db.roznamcha_entries.find(live({"company_id": cid, "wallet_id": wallet_id}), {"_id": 0, "id": 1, "entry_date": 1, "entry_type": 1, "amount": 1}).to_list(None):
            days.setdefault(row["entry_date"], []).append(row)
        out = {leg["id"] for leg in gone}

        def lowest(skip):
            run, low = wallet.get("opening_balance", 0), None
            for day in sorted(days):
                run += sum((x["amount"] if x["entry_type"] == "CREDIT" else -x["amount"]) for x in days[day] if x["id"] not in skip)
                low = run if low is None else min(low, run)
            return round(low or 0, 2)
        before, after = lowest(set()), lowest(out if not APPLY else set())
        plan.append(f"wallet {wallet['name']}: lowest day {before} -> {after}")
        if not APPLY and after < 0 and after < before:
            sys.exit("\n".join(plan) + "\nREFUSED: a wallet day would go below zero")
    if APPLY:
        for cid, wallet_id in wallets:
            await refresh_balance(cid, wallet_id)
        for cid, deal_id in deals:
            await _recalc_deal(deal_id, cid, reopen=True)
    print("\n".join(plan) or "nothing to do", "\nAPPLIED" if APPLY else "\n(dry run)")


asyncio.run(main())

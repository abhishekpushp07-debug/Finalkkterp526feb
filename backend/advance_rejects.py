"""Phase 3 staff advance (owner rule, same as salary payouts): a final Rejected staff advance counts nowhere. An advance has two faces, its
staff_advances row and its payments line, and they take ONE Checking decision; a refund's (or refund reversal's) payments line and its
settlement row take one decision too. A Rejected advance: its cash is back in the books, nothing is owed; it takes no refund / recovery
(the right advance is a new entry). Its final Reject waits while a refund or salary recovery stands on it. A reversed refund is not
Rejected (its reversal already cancels it); a Rejected refund reversal never happened (the refund stands again)."""
from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counting, counts
from supplier_settlement import money

REFUNDS = ("staff_advance_refund", "staff_advance_refund_reversal")
BUSY = "Is advance par refund / salary recovery khada hai, isliye final Reject tab tak rukta hai. Pehle use reverse kariye."
REVERSED = ("Yeh refund reverse ho chuka hai, isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reversal entry ko Reject kariye.")
LOCKED = "Yeh advance Reject hua hai, isliye hisaab se bahar hai: is par refund / recovery nahi. Sahi advance nayi entry se kariye."
NO_REVERSE = "Reject hua refund pehle hi hisaab se bahar hai; reverse ki zaroorat nahi."


async def faces(cid, module, entry):
    """(advance row, payments line, settlement row) of an advance or a refund, from either face."""
    if module == "staff_advances":
        line = await db.payments.find_one({"company_id": cid, "id": entry.get("source_payment_id")}, {"_id": 0}) if entry.get("source_payment_id") else None
        return entry, line, None
    if module != "payments":
        return None, None, None
    if entry.get("source_module") == "staff_advance" and entry.get("source_staff_advance_id"):
        return await db.staff_advances.find_one({"company_id": cid, "id": entry["source_staff_advance_id"]}, {"_id": 0}), entry, None
    if entry.get("source_module") in REFUNDS and entry.get("source_advance_settlement_id"):
        return None, entry, await db.staff_advance_settlements.find_one({"company_id": cid, "id": entry["source_advance_settlement_id"]}, {"_id": 0})
    return None, None, None


async def live_settled(cid, advance_id):
    rows = await db.staff_advance_settlements.aggregate([{"$match": counting({"company_id": cid, "advance_id": advance_id})},
                                                         {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}], maxTimeMS=10000).to_list(1)
    return money(rows[0]["amount"] if rows else 0)


async def before_check(user, module, entry, wanted, outcome):
    cid = user["company_id"]
    advance, line, settlement = await faces(cid, module, entry)
    if advance and outcome == REJECTED and await live_settled(cid, advance["id"]) > 0:
        raise HTTPException(409, BUSY)
    if settlement and wanted == REJECTED and not settlement.get("reverses_settlement_id") and await db.staff_advance_settlements.find_one(
            counting({"company_id": cid, "reverses_settlement_id": settlement["id"]}), {"_id": 0, "id": 1}):
        raise HTTPException(409, REVERSED)
    if module == "staff_advances" and line:   # the payments face's own guards run in the verify route when it is the one checked
        from payment_rejects import guard_check
        from rejected_cash import guard
        guard_check(line, wanted)
        await guard(user, "payments", line, outcome)
    return advance, line, settlement


async def sync(user, module, advance, line, settlement, fields):
    """One decision for the faces."""
    cid = user["company_id"]
    if module == "payments" and advance:
        await db.staff_advances.update_one({"company_id": cid, "id": advance["id"]}, {"$set": fields})
    if module == "staff_advances" and line:
        await db.payments.update_one({"company_id": cid, "id": line["id"]}, {"$set": fields})
    if settlement:
        await db.staff_advance_settlements.update_one({"company_id": cid, "id": settlement["id"]}, {"$set": fields})


async def after_check(user, module, advance, line, settlement, outcome):
    if outcome != REJECTED:
        return
    if module == "staff_advances" and line:
        from rejected_cash import follow
        await follow(user, "payments", line, outcome)
    if settlement:
        await recount(user["company_id"], settlement["advance_id"])


async def recount(cid, advance_id):
    """The advance's settled / remaining from the settlements that count."""
    advance = await db.staff_advances.find_one({"company_id": cid, "id": advance_id}, {"_id": 0, "amount": 1})
    if not advance:
        return
    settled = await live_settled(cid, advance_id)
    await db.staff_advances.update_one({"company_id": cid, "id": advance_id}, {"$set": {"settled_amount": settled,
        "remaining_amount": money(advance["amount"] - settled),
        "status": "settled" if settled == money(advance["amount"]) else "partially_settled" if settled else "outstanding"}})


def refuse(advance):
    if not counts(advance):
        raise HTTPException(409, LOCKED)


def refuse_reverse(settlement):
    if not counts(settlement):
        raise HTTPException(409, NO_REVERSE)

"""Phase 3 salary payout (owner rule, same as payments): a final Rejected salary payout counts nowhere. A payout has two faces, its
salary_payments row and its payments line, and they take ONE Checking decision (like a wallet spend and its payment). A Rejected payout:
its cash is back in the wallet, the slip is unpaid again by that amount; it is never reversed (fix = Edit). A reversed payout is not
Rejected (its reversal already cancels it). A Rejected reversal never happened: its payout (both faces) is live again."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_rule import REJECTED, counting, counts
from supplier_settlement import money

FACES = ("salary", "salary_payout_reversal")
REVERSED = ("Yeh salary payout reverse ho chuka hai, isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reversal entry ko Reject kariye.")
NO_REVERSE = "Reject hua salary payout pehle hi hisaab se bahar hai (slip phir baaki); reverse ki zaroorat nahi. Sudhaar ke liye Edit kariye."
REVERSE_REJECTED = "Is salary payout ka reverse Reject hua tha, isliye payout khada hai. Badlaav ke liye payout ko Edit kariye."


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def faces(cid, module, entry):
    """(salary_payments row, payments line) of a payout, from either face; (None, None) for anything else."""
    if module == "salary_payments":
        line = await db.payments.find_one({"company_id": cid, "id": entry.get("source_payment_id")}, {"_id": 0}) if entry.get("source_payment_id") else None
        return entry, line
    if module == "payments" and entry.get("source_module") in FACES and entry.get("source_salary_payment_id"):
        return await db.salary_payments.find_one({"company_id": cid, "id": entry["source_salary_payment_id"]}, {"_id": 0}), entry
    return None, None


def refuse_reverse(original, existing):
    if existing and not counts(existing):
        raise HTTPException(409, REVERSE_REJECTED)
    if not existing and not counts(original):
        raise HTTPException(409, NO_REVERSE)


async def before_check(user, module, entry, wanted, outcome):
    """Both faces are judged together: a reversed payout is never Rejected; a Rejected reversal must find its cash in the wallet."""
    payout, line = await faces(user["company_id"], module, entry)
    if not payout:
        return None, None
    if wanted == REJECTED and (payout.get("reversal_id") or payout.get("status") == "reversed"):
        raise HTTPException(409, REVERSED)
    if module == "salary_payments" and line:   # the payments face's own guards run in the verify route when it is the one checked
        from payment_rejects import guard_check
        from rejected_cash import guard
        guard_check(line, wanted)
        await guard(user, "payments", line, outcome)
    return payout, line


async def sync(user, module, payout, line, fields):
    """One decision for both faces."""
    cid = user["company_id"]
    if module == "payments" and payout:
        await db.salary_payments.update_one({"company_id": cid, "id": payout["id"]}, {"$set": fields})
    if module == "salary_payments" and line:
        await db.payments.update_one({"company_id": cid, "id": line["id"]}, {"$set": fields})


async def after_check(user, module, payout, line, outcome):
    if outcome != REJECTED or not payout:
        return
    cid = user["company_id"]
    if module == "salary_payments" and line:
        from rejected_cash import follow
        await follow(user, "payments", line, outcome)
    if payout.get("reverses_salary_payment_id"):
        original = await db.salary_payments.find_one({"company_id": cid, "id": payout["reverses_salary_payment_id"], "reversal_id": payout["id"]}, {"_id": 0})
        if original:
            now = stamp()
            await db.salary_payments.update_one({"company_id": cid, "id": original["id"]}, {"$unset": {"status": "", "reversal_id": ""}, "$set": {"updated_at": now}})
            await create_audit_log(cid, "salary_payment", original["id"], "reverse_rejected", user["id"], user.get("name", ""),
                                   {"reversal_id": payout["id"], "status": "reversed"}, {"reversal_id": None, "status": None})
            if line and original.get("source_payment_id"):
                done = await db.payments.update_one({"company_id": cid, "id": original["source_payment_id"], "reversal_id": line["id"]},
                                                    {"$unset": {"status": "", "reversal_id": ""}, "$set": {"updated_at": now}})
                if done.modified_count:
                    await create_audit_log(cid, "payment", original["source_payment_id"], "reverse_rejected", user["id"], user.get("name", ""),
                                           {"reversal_id": line["id"], "status": "reversed"}, {"reversal_id": None, "status": None})
    await recount_slip(cid, payout["slip_id"])


async def recount_slip(cid, slip_id):
    """The slip's paid / balance from the payouts that count."""
    paid = await db.salary_payments.aggregate([{"$match": counting({"company_id": cid, "slip_id": slip_id})},
                                               {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}], maxTimeMS=10000).to_list(1)
    paid = money(paid[0]["amount"] if paid else 0)
    slip = await db.salary_slips.find_one({"company_id": cid, "id": slip_id}, {"_id": 0, "net_salary": 1})
    source = db.salary_slips
    if not slip:
        slip = await db.opening_balances.find_one({"company_id": cid, "id": slip_id}, {"_id": 0, "net_salary": 1, "amount": 1})
        source = db.opening_balances
    if not slip:
        return
    balance = money((slip.get("net_salary") if slip.get("net_salary") is not None else slip.get("amount", 0)) - paid)
    await source.update_one({"company_id": cid, "id": slip_id}, {"$set": {"paid_amount": paid, "balance": balance,
        "payment_status": "paid" if balance <= 0 else "partial" if paid else "unpaid", "updated_at": stamp()}})

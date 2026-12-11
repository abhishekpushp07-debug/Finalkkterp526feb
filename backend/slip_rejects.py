"""Phase 3 salary slip (owner rule): a final Rejected salary slip counts nowhere: no payroll cost, staff payable, Salary TDS due, register,
CTC, site cost or owner app figure. Like consumed stock, its final Reject waits while money already stands on it (a live payout, an advance
recovery or a Govt deposit of its Salary TDS). A Rejected slip takes no new payout or recovery; the fix is Edit (Correct slip)."""
from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counting, counts
from supplier_settlement import money

BUSY = "Is salary slip par {what} khada hai, isliye final Reject tab tak rukta hai. Pehle use reverse / cancel kariye, ya slip ko Correct kariye."
LOCKED = "Yeh salary slip Reject hui hai, isliye hisaab se bahar hai: is par naya payout ya recovery nahi. Pehle slip ko Correct kariye (Edit)."


async def guard(user, slip, outcome):
    if outcome != REJECTED:
        return
    cid, what = user["company_id"], []
    if await db.salary_payments.find_one(counting({"company_id": cid, "slip_id": slip["id"], "amount": {"$gt": 0},
                                                   "status": {"$ne": "reversed"}, "reversal_id": {"$in": [None, ""]}}), {"_id": 0, "id": 1}):
        what.append("payout")
    if money(slip.get("advance_recovery_amount") or 0) > 0:
        what.append("advance recovery")
    from salary_tds_deposits import live_deposit
    if await live_deposit(cid, slip["id"]):
        what.append("Govt Salary TDS deposit")
    if what:
        raise HTTPException(409, BUSY.format(what=" / ".join(what)))


def refuse(slip):
    if slip.get("cancelled"):
        raise HTTPException(409, "Yeh salary slip cancel hai: is par payment ya recovery nahi hoti. Zarurat ho to 'Make again' dabaiye.")
    if not counts(slip):
        raise HTTPException(409, LOCKED)

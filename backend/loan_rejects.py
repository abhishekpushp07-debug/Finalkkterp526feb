"""Phase 3 loans (owner rule): a final Rejected loan repayment / drawdown counts nowhere (principal, interest, bank, cash, lender ledger,
reports). A repayment's two faces (its loan_payments_v2 event and its payments line) take ONE Checking decision. A reversed repayment or
drawdown is not Rejected (its reversal already cancels it); a Rejected repayment is fixed by Edit, never reversed; a Rejected reversal never
happened (its original stands again). The final Reject waits while leaving the entry out would break the loan's dated timeline (a later
repayment left unfunded, or over the approved amount). Old-contract loans are not Rejected (they need a reviewed reconciliation first)."""
from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counting, counts

REVERSED = ("Yeh loan entry reverse ho chuki hai, isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reversal entry ko Reject kariye.")
LEGACY = "Purane loan contract ki entry Reject nahi hoti; pehle loan ka reconciliation kariye."
TIMELINE = "Is entry ke bina loan ka hisaab tootta hai, isliye final Reject tab tak rukta hai. Pehle baad wali entry theek kariye"
NO_REVERSE_DRAW = "Reject hua drawdown pehle hi hisaab se bahar hai; reverse ki zaroorat nahi."
REVERSE_FIELD = {"loan_payments_v2": "reverses_payment_id", "loan_disbursements_v2": "reverses_drawdown_id"}


async def faces(cid, module, entry):
    """(loan event, its payments line, the event's collection) from either face; (None, None, None) for anything else."""
    if module == "loan_disbursements_v2":
        return entry, None, module
    if module == "loan_payments_v2":
        line = await db.payments.find_one({"company_id": cid, "id": entry.get("source_payment_id")}, {"_id": 0}) if entry.get("source_payment_id") else None
        return entry, line, module
    if module == "payments" and entry.get("source_module") == "loan" and entry.get("source_loan_payment_id"):
        event = await db.loan_payments_v2.find_one({"company_id": cid, "id": entry["source_loan_payment_id"]}, {"_id": 0})
        return event, entry, "loan_payments_v2" if event else None
    return None, None, None


async def before_check(user, module, entry, wanted, outcome):
    cid = user["company_id"]
    event, line, collection = await faces(cid, module, entry)
    if not event:
        return None
    if wanted == REJECTED and await db[collection].find_one(counting({"company_id": cid, REVERSE_FIELD[collection]: event["id"]}), {"_id": 0, "id": 1}):
        raise HTTPException(409, REVERSED)
    if outcome == REJECTED:
        loan = await db.loans_v2.find_one({"company_id": cid, "id": event.get("loan_id")}, {"_id": 0})
        if not loan or loan.get("interest_contract_version") != 2:
            raise HTTPException(409, LEGACY)
        from loan_positions import loan_sources, validate_timeline
        try:
            validate_timeline(loan, await loan_sources(loan, without=event["id"]))
        except HTTPException as error:
            raise HTTPException(409, f"{TIMELINE} ({error.detail}).")
        from rejected_cash import guard
        if line and module != "payments":   # the payments face's own cash guard runs in the verify route when it is the one checked
            await guard(user, "payments", line, outcome)
        if collection == "loan_disbursements_v2":
            await guard(user, collection, event, outcome)
    return event, line, collection


async def sync(user, module, faces_, fields):
    """One decision for both faces of a repayment."""
    event, line, collection = faces_
    cid = user["company_id"]
    if module == "payments" and collection == "loan_payments_v2":
        await db.loan_payments_v2.update_one({"company_id": cid, "id": event["id"]}, {"$set": fields})
    if module == "loan_payments_v2" and line:
        await db.payments.update_one({"company_id": cid, "id": line["id"]}, {"$set": fields})


async def after_check(user, module, faces_, outcome):
    if outcome != REJECTED:
        return
    event, line, collection = faces_
    from rejected_cash import follow
    if module == "loan_payments_v2" and line:
        await follow(user, "payments", line, outcome)
    if collection == "loan_disbursements_v2":
        await follow(user, collection, event, outcome)


def refuse_reverse(original, existing=None):
    """A Rejected repayment / drawdown is not reversed; a repayment whose reversal was Rejected is fixed by Edit."""
    if existing is not None and not counts(existing):
        raise HTTPException(409, "Is repayment ka reverse Reject hua tha, isliye repayment khadi hai. Badlaav ke liye repayment ko Edit kariye.")
    if not counts(original):
        raise HTTPException(409, "Reject hui loan entry pehle hi hisaab se bahar hai; reverse ki zaroorat nahi. Repayment ho to Edit kariye."
                            if original.get("event_type") == "payment" else NO_REVERSE_DRAW)


async def rate_guard(user, entry, outcome):
    """A final Rejected rate change never happened: interest runs on the earlier rate (paid interest beyond that becomes prepaid credit).
    The fix is a new rate change on the right date. Old-contract loans are not Rejected."""
    if outcome != REJECTED:
        return
    loan = await db.loans_v2.find_one({"company_id": user["company_id"], "id": entry.get("loan_id")}, {"_id": 0, "interest_contract_version": 1})
    if not loan or loan.get("interest_contract_version") != 2:
        raise HTTPException(409, LEGACY)

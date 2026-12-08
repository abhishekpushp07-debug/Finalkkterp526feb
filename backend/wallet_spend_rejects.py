"""Phase 2 wallet spend (Roznamcha kharch), owner rules 2026-12-05, same as Daily Kharch and payments: a Rejected wallet spend counts
nowhere and its cash is back in the wallet (rejected_cash); a reversed one is not Rejected (its reverse already cancels it); a Rejected
one is not reversed (it is already out); a Rejected reverse never happened (the spend and its payment are live again)."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_rule import REJECTED, counts

REVERSED = ("Yeh wallet kharch reverse ho chuka hai, isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reverse entry ko Reject kariye.")
NO_REVERSE = ("Reject hua wallet kharch pehle hi hisaab se bahar hai (paisa wallet mein wapas); reverse ki zaroorat nahi. "
              "Sahi kharch nayi entry se likhiye.")
REVERSE_REJECTED = "Is wallet kharch ka reverse Reject hua tha, isliye kharch khada hai; dobara reverse nahi hota."


def guard_check(spend, wanted):
    if wanted == REJECTED and spend.get("reversal_id"):
        raise HTTPException(409, REVERSED)


def guard_reverse(source, existing):
    if not counts(source):
        raise HTTPException(409, NO_REVERSE)
    if existing and not counts(existing):
        raise HTTPException(409, REVERSE_REJECTED)


async def of_payment(cid, payment):
    """The wallet spend behind a wallet-spend payment (its other face), else None."""
    if payment.get("source_module") != "wallet_spend" or not payment.get("source_wallet_expense_id"):
        return None
    return await db.roznamcha_expenses.find_one({"company_id": cid, "id": payment["source_wallet_expense_id"]}, {"_id": 0})


async def before_check(user, spend, wanted, outcome):
    from rejected_cash import guard
    guard_check(spend, wanted)
    if outcome == REJECTED and spend.get("payment_purpose") == "deposit":
        from deposit_refunds import guard_refunds
        await guard_refunds(user["company_id"], spend.get("wallet_payment_id"))
    await guard(user, "roznamcha_expenses", spend, outcome)


async def after_check(user, spend, outcome):
    """Cash back in the wallet; and a Rejected reverse never happened: its spend and that spend's payment are live again."""
    from rejected_cash import follow
    await follow(user, "roznamcha_expenses", spend, outcome)
    if outcome != REJECTED or not spend.get("reverses_expense_id"):
        return
    cid, now = user["company_id"], datetime.now(timezone.utc).isoformat()
    original = await db.roznamcha_expenses.find_one({"company_id": cid, "id": spend["reverses_expense_id"], "reversal_id": spend["id"]}, {"_id": 0})
    if not original:
        return
    await db.roznamcha_expenses.update_one({"company_id": cid, "id": original["id"]},
                                           {"$unset": {"reversal_id": "", "reversal_date": ""}, "$set": {"updated_at": now}})
    await create_audit_log(cid, "roznamcha_expense", original["id"], "reverse_rejected", user["id"], user.get("name", ""),
                           before_data={"reversal_id": spend["id"]}, after_data={"reversal_id": None})
    if original.get("wallet_payment_id") and spend.get("wallet_payment_id"):
        done = await db.payments.update_one({"company_id": cid, "id": original["wallet_payment_id"], "reversal_id": spend["wallet_payment_id"]},
                                            {"$unset": {"reversal_id": ""}, "$set": {"updated_at": now}})
        if done.modified_count:
            await create_audit_log(cid, "payment", original["wallet_payment_id"], "reverse_rejected", user["id"], user.get("name", ""),
                                   before_data={"reversal_id": spend["wallet_payment_id"]}, after_data={"reversal_id": None})


async def checked(user, spend, fields, outcome):
    """After the Checking decision on a wallet spend: its wallet line and its payment carry the same mark, then after_check."""
    from wallet_payments import sync_check
    await db.roznamcha_entries.update_one({"expense_id": spend["id"], "company_id": user["company_id"]}, {"$set": {"checked_status": outcome}})
    await sync_check(user["company_id"], wallet_expense=spend, fields=fields)
    await after_check(user, spend, outcome)

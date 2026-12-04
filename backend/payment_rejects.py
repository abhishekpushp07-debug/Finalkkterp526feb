"""Phase 2 payments (owner rule, same as PC): a rejected payment is never reversed, a reversed payment is not rejected
(its reverse already cancels it), and a rejected reverse never happened (its payment is live again)."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_rule import REJECTED, counts

REVERSED = ("Yeh payment reverse ho chuka hai, isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reverse entry ko Reject kariye.")
NO_REVERSE = "Reject hua payment pehle hi hisaab se bahar hai; reverse ki zaroorat nahi. Sudhaar ke liye Edit kariye."
REJECTED_ALLOCATION = "Reject hua payment hisaab se bahar hai; iska bill se jod nahi badalta. Sudhaar ke liye Edit kariye (phir Checking)."
REVERSE_REJECTED = "Is payment ka reverse Reject hua tha, isliye payment khada hai. Badlaav ke liye payment ko Edit kariye."


def guard_check(entry, wanted):
    if wanted == REJECTED and (entry.get("reversal_id") or entry.get("status") == "reversed"):
        raise HTTPException(409, REVERSED)


def guard_reverse(original, existing):
    if existing and not counts(existing):
        raise HTTPException(409, REVERSE_REJECTED)
    if not existing and not counts(original):
        raise HTTPException(409, NO_REVERSE)


async def after_check(cid, entry, outcome, user):
    """A rejected (manual) reverse never happened: its payment is live again, so it counts and can be edited."""
    if outcome != REJECTED or entry.get("source_module") != "payment_reversal" or not entry.get("source_payment_id"):
        return
    now = datetime.now(timezone.utc).isoformat()
    done = await db.payments.update_one({"company_id": cid, "id": entry["source_payment_id"], "reversal_id": entry["id"]},
                                        {"$unset": {"status": "", "reversal_id": ""}, "$set": {"updated_at": now}})
    if done.modified_count:
        await create_audit_log(cid, "payment", entry["source_payment_id"], "reverse_rejected", user["id"], user.get("name", ""),
                               {"reversal_id": entry["id"], "status": "reversed"}, {"reversal_id": None, "status": None})

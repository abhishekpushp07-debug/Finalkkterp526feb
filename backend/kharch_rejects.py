"""Phase 2 Daily Kharch (owner rule, same as PC and payments): a rejected Daily Kharch is never reversed (it is already out),
a reversed one is not rejected (its reverse already cancels it), and a rejected reverse never happened (the kharch is live again).
A Rejected Daily Kharch may be fixed in full by Edit, rakam / tareekh / wallet too (owner 2026-12-05): its cash is already back."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_rule import REJECTED, counts

REVERSED = ("Yeh Daily Kharch reverse ho chuki hai, isliye pehle hi cancel hai. Reject nahi hota: Approve kariye. "
            "Reverse galat ho to us reverse entry ko Reject kariye.")
NO_REVERSE = ("Reject hui Daily Kharch pehle hi hisaab se bahar hai (paisa wallet mein wapas); reverse ki zaroorat nahi. "
              "Sudhaar ke liye Edit kariye: rakam, tareekh aur wallet bhi badal sakte hain.")
REVERSE_REJECTED = "Is Daily Kharch ka reverse Reject hua tha, isliye kharch khada hai. Badlaav ke liye isse Edit kariye."


def guard_check(entry, wanted):
    if wanted == REJECTED and entry.get("reversal_id"):
        raise HTTPException(409, REVERSED)


def guard_reverse(source, existing=None):
    if not counts(source):
        raise HTTPException(409, NO_REVERSE)
    if existing and not counts(existing):
        raise HTTPException(409, REVERSE_REJECTED)


async def after_check(cid, entry, outcome, user):
    """A rejected reverse never happened: its Daily Kharch is live again (counts, and can be edited). Its cash leg: rejected_cash.follow."""
    if outcome != REJECTED or not entry.get("reverses_expense_id"):
        return
    done = await db.expenses.update_one({"company_id": cid, "id": entry["reverses_expense_id"], "reversal_id": entry["id"]},
                                        {"$unset": {"reversal_id": "", "reversal_date": ""},
                                         "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}})
    if done.modified_count:
        await create_audit_log(cid, "expense", entry["reverses_expense_id"], "reverse_rejected", user["id"], user.get("name", ""),
                               before_data={"reversal_id": entry["id"]}, after_data={"reversal_id": None})

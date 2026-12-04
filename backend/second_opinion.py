"""Owner's Checking rule (2026-12): one person never rejects an entry alone.

First look: Approve = checked. Reject or Flag = '2nd Opinion' (stored as checked_status "flagged", with who, when, why and
whether it was a reject). 2nd Opinion: another checker (not the maker, not the first checker) decides: Approve = checked,
Reject = final "rejected". A final rejected entry is corrected by its operator (an edit sends it back to Checking)."""
from fastapi import HTTPException

WAITING = "flagged"
DONE_REJECTED = "Yeh entry reject ho chuki hai. Operator ise Edit karke dobara bhejega; bina sudhare pass nahi hoti."
ALREADY_WAITING = "Yeh entry pehle se 2nd Opinion me hai. Ab Approve ya Reject hi hoga."
FIRST_IS_YOURS = "Pehla faisla aapka tha. 2nd Opinion koi doosra checker dega."
RACE = "Is entry par abhi kisi aur checker ne faisla kiya. List refresh karke dekhein."


def unchanged(entry):
    """Filter part: the entry still has the status this decision was made on (two checkers at once: one wins)."""
    status = entry.get("checked_status") or "unchecked"
    return {"checked_status": {"$in": ["unchecked", None, ""]}} if status == "unchecked" else {"checked_status": status}


def first_mine(entry, user):
    return (entry.get("checked_status") == WAITING) and bool(entry.get("flagged_by")) and entry.get("flagged_by") == user.get("id")


def decide(entry, wanted, user, comment, now):
    """-> (fields to $set, the status the entry gets). Raises when this person may not take this step now."""
    status = entry.get("checked_status") or "unchecked"
    if status == "rejected":
        raise HTTPException(409, DONE_REJECTED)
    if status == WAITING:
        if wanted == WAITING:
            raise HTTPException(409, ALREADY_WAITING)
        if first_mine(entry, user):
            raise HTTPException(403, FIRST_IS_YOURS)
        return {"checked_status": wanted, "checked_by": user["id"], "checked_at": now, "checker_comment": comment}, wanted
    if wanted == "checked":
        return {"checked_status": "checked", "checked_by": user["id"], "checked_at": now, "checker_comment": comment}, "checked"
    return {"checked_status": WAITING, "flagged_by": user["id"], "flagged_by_name": user.get("name", ""), "flagged_at": now,
            "flag_reason": comment, "flag_kind": "reject" if wanted == "rejected" else "flag"}, WAITING


def said(wanted, outcome):
    """The answer the checker reads after his click."""
    if outcome == WAITING and wanted == "rejected":
        return "Reject 2nd Opinion me gaya. Doosra checker faisla karega."
    if outcome == WAITING:
        return "Flag 2nd Opinion me gaya. Doosra checker faisla karega."
    return f"Entry marked as {outcome}"

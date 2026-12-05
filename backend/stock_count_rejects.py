"""Phase 3 stock counts (owner rule: a final Rejected entry counts nowhere; fixed by Edit). The stock adjustments a count's approval
posted leave site stock when the count is final Rejected (an addition leaves, a cut comes back) and count in no stock balance, value,
ledger or report. If the added material was already used, the final Reject waits ("Final Reject tab tak ruke"). A Rejected count is
not approved; Edit (recount: date and physical quantities) sends it back to pending approval and Checking."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db
from rejected_rule import REJECTED, counting

WAIT = ("Is stock count se aaya maal site par aage use ho chuka hai ({use}). Final Reject tab tak ruka hai: "
        "pehle us maal ki entry theek kariye, ya count ko Approve kariye.")
NO_APPROVE = "Yeh stock count Checking mein Reject hai. Pehle Edit karke dobara ginti bhejiye."


async def adjustments(cid, count_id):
    """The stock adjustments this count's approval posted, while they still count."""
    return await db.stock_transactions.find(counting({"company_id": cid, "source_stock_count_id": count_id, "source_rejected": {"$ne": True}}),
                                            {"_id": 0}).to_list(None)


async def guard(user, entry, outcome):
    if outcome != REJECTED:
        return
    from stock_periods import IN_TYPES
    from stock_rejects import used_at
    cid = user["company_id"]
    for row in await adjustments(cid, entry["id"]):
        use = row.get("txn_type") in IN_TYPES and await used_at(cid, row)
        if use:
            raise HTTPException(409, WAIT.format(use=use))


async def follow(user, entry, outcome):
    """After a final Reject: undo each adjustment in site stock at its own value and mark it Rejected (it counts nowhere)."""
    if outcome != REJECTED:
        return
    from stock_rejects import follow_entry
    cid, now = user["company_id"], datetime.now(timezone.utc).isoformat()
    rows = await adjustments(cid, entry["id"])
    for row in rows:
        await follow_entry(user, row, REJECTED)
        await db.stock_transactions.update_one({"company_id": cid, "id": row["id"]},
                                               {"$set": {"checked_status": REJECTED, "source_rejected": True, "updated_at": now}})
    if rows:
        await db.stock_counts.update_one({"company_id": cid, "id": entry["id"]}, {"$set": {"adjustments_withdrawn": True, "updated_at": now}})


def refuse_approve(session):
    if session.get("checked_status") == REJECTED:
        raise HTTPException(409, NO_APPROVE)

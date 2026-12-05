"""Phase 2 / 7 P2 (owner rule, same as payments): a final Rejected P2 deal or collection counts nowhere. A Rejected deal's collections
stay (ledger business: entitlement one side, money received the other) and its commission leaves the books. A Rejected collection is
never cancelled (fix = Edit); a cancelled collection is not Rejected (its cancel already undoes it); a Rejected cancel never happened:
the collection or deal is live again (owner: "Rejected P2 cancel recovery"; the cancel entry can be Edited and sent again)."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_rule import COUNTS, REJECTED, counts

CANCELLED = ("Yeh collection cancel ho chuki hai, isliye pehle hi hisaab se bahar hai. Reject nahi hoti: Approve kariye. "
             "Cancel galat ho to us cancel entry ko Reject kariye.")
NO_CANCEL = "Reject hui entry pehle hi hisaab se bahar hai; cancel ki zaroorat nahi. Sudhaar ke liye Edit kariye."
CANCEL_REJECTED = ("Is collection ka cancel Reject hua tha, isliye collection khadi hai. Cancel sahi tha to us cancel entry ko "
                   "Edit karke dobara Checking me bhejiye.")
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def guard(user, module, entry, wanted, outcome):
    """Before Checking writes: a cancelled collection is not Rejected; a cash collection's Reject needs its cash still in the wallet."""
    if module == "p2_receipts" and wanted == REJECTED and entry.get("reversal_id"):
        raise HTTPException(409, CANCELLED)
    if module == "p2_receipts":
        from rejected_cash import guard as cash_guard
        await cash_guard(user, module, entry, outcome)


async def follow(user, module, entry, outcome):
    """After a final Reject."""
    if outcome != REJECTED:
        return
    from routers.p2 import _recalc_deal
    cid = user["company_id"]
    if module == "p2_receipts":
        from rejected_cash import follow as cash_follow
        await cash_follow(user, module, entry, outcome)
        if entry.get("reverses_receipt_id"):
            done = await db.p2_receipts.update_one({"company_id": cid, "id": entry["reverses_receipt_id"], "reversal_id": entry["id"]},
                                                   {"$unset": {"reversal_id": "", "reversal_date": ""}, "$set": {"updated_at": stamp()}})
            if done.modified_count:
                await create_audit_log(cid, "p2_receipt", entry["reverses_receipt_id"], "cancel_rejected", user["id"], user.get("name", ""),
                                       {"reversal_id": entry["id"]}, {"reversal_id": None})
        await _recalc_deal(entry["p2_deal_id"], cid, reopen=True)
        return
    if module != "p2_deals":
        return
    if entry.get("status") == "CANCELLED":
        await cancel_rejected(user, entry)
        return
    # the deal's commission is checked with its deal, so it leaves with it (Edit of the deal brings it back)
    await db.p2_expenses.update_many({"company_id": cid, "p2_deal_id": entry["id"], **COUNTS},
                                     {"$set": {"checked_status": REJECTED, "deal_rejected": True, "updated_at": stamp()}})


async def cancel_rejected(user, deal):
    """A Rejected deal cancel never happened: the deal is live again (back in Checking as a deal); its commission contra counts nowhere."""
    from routers.p2 import _recalc_deal
    cid, now = user["company_id"], stamp()
    await db.p2_expenses.update_many({"company_id": cid, "p2_deal_id": deal["id"], "reversal_of": {"$nin": [None, ""]}, **COUNTS},
                                     {"$set": {"checked_status": REJECTED, "cancel_rejected": True, "updated_at": now}})
    record = {"date": deal.get("cancellation_date"), "reason": deal.get("cancellation_reason"), "rejected_by": user["id"],
              "rejected_by_name": user.get("name", ""), "rejected_at": now}
    await db.p2_deals.update_one({"company_id": cid, "id": deal["id"]},
                                 {"$set": {"status": "OPEN", "checked_status": "unchecked", "updated_at": now},
                                  "$unset": {"cancellation_date": "", "cancellation_reason": "", **UNCHECK},
                                  "$push": {"rejected_cancels": record}})
    await _recalc_deal(deal["id"], cid)
    await create_audit_log(cid, "p2_deal", deal["id"], "cancel_rejected", user["id"], user.get("name", ""),
                           {"status": "CANCELLED", "cancellation_date": deal.get("cancellation_date")}, {"status": "live again", **record})


async def refuse_cancel(cid, receipt):
    """Before a collection cancel: Rejected (already out), or its cancel was Rejected (fix that cancel entry), or already cancelled."""
    if not counts(receipt):
        raise HTTPException(409, NO_CANCEL)
    existing = await db.p2_receipts.find_one({"company_id": cid, "reverses_receipt_id": receipt["id"]}, {"_id": 0, "id": 1, "checked_status": 1})
    if existing and not counts(existing):
        raise HTTPException(409, CANCEL_REJECTED)
    if receipt.get("reversal_id") or existing:
        raise HTTPException(409, "Yeh collection pehle hi cancel ho chuki hai")

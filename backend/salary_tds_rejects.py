"""Phase 3 Salary TDS deposits (owner rule, P2 precedent): a final Rejected deposit or cancel counts nowhere (bank, TDS due, register,
CA / Tally, cash flow). A Rejected deposit lets go of its slip lines (they are to deposit again) and is fixed by Edit, which holds them
again; it is never cancelled. A cancelled deposit is not Rejected (its cancel already undoes it). A Rejected cancel never happened:
the deposit is live again (back in Checking) and the cancel entry can be Edited and sent again."""
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, db
from rejected_rule import REJECTED, counting

CANCELLED = ("Yeh deposit cancel ho chuka hai, isliye pehle hi hisaab se bahar hai. Reject nahi hota: Approve kariye. "
             "Cancel galat ho to us cancel entry ko Reject kariye.")
NO_CANCEL = "Reject hua deposit pehle hi hisaab se bahar hai; cancel ki zaroorat nahi. Sudhaar ke liye Edit kariye."
CANCEL_REJECTED = ("Is deposit ka cancel Reject hua tha, isliye deposit khada hai. Cancel sahi tha to us cancel entry ko "
                   "Edit karke dobara Checking me bhejiye.")
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}
UNCANCEL = {"cancelled_by_id": "", "cancelled_on": "", "cancelled_at": "", "cancelled_by_name": ""}


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def free_to_hold(cid, deposit, verb, reference=True):
    """The deposit can hold its slip lines (and, coming back unchanged, its challan reference) again: nothing else took them, and every
    slip still counts. An Edit brings its own reference, checked by the Edit itself."""
    ids = [x["slip_id"] for x in deposit.get("lines") or []]
    taken = [{"lines.slip_id": {"$in": ids}}] + ([{"bank_account_id": deposit.get("bank_account_id"), "reference": deposit.get("reference")}] if reference else [])
    other = await db.salary_tds_deposits.find_one({"company_id": cid, "active": True, "id": {"$ne": deposit["id"]}, "$or": taken},
                                                  {"_id": 0, "deposit_no": 1})
    if other:
        raise HTTPException(409, f"{verb}: is deposit ki lines ya challan reference ab deposit {other.get('deposit_no') or ''} me hain")
    live = await db.salary_slips.count_documents(counting({"company_id": cid, "id": {"$in": ids}}))
    if live != len(set(ids)):
        raise HTTPException(409, f"{verb}: is deposit ki ek slip ab Reject hai")


async def guard(user, entry, outcome):
    """Before Checking writes."""
    if outcome != REJECTED:
        return
    if entry.get("event_type") == "deposit" and entry.get("cancelled_by_id"):
        raise HTTPException(409, CANCELLED)
    if entry.get("reverses_deposit_id"):
        original = await db.salary_tds_deposits.find_one({"company_id": user["company_id"], "id": entry["reverses_deposit_id"]}, {"_id": 0})
        if original:
            await free_to_hold(user["company_id"], original, "Final Reject ruka hai")


async def follow(user, entry, outcome):
    """After a final Reject: a deposit lets go of its lines; a Rejected cancel makes its deposit live again."""
    if outcome != REJECTED:
        return
    cid, now = user["company_id"], stamp()
    if entry.get("event_type") == "deposit":
        await db.salary_tds_deposits.update_one({"company_id": cid, "id": entry["id"], "active": True},
                                                {"$set": {"active": False, "reject_withdrawn": True, "updated_at": now}})
        return
    record = {"cancel_id": entry["id"], "cancel_no": entry.get("deposit_no") or "", "date": entry.get("deposit_date"), "reason": entry.get("reason"),
              "rejected_by": user["id"], "rejected_by_name": user.get("name", ""), "rejected_at": now}
    try:
        done = await db.salary_tds_deposits.update_one(
            {"company_id": cid, "id": entry["reverses_deposit_id"], "cancelled_by_id": entry["id"]},
            {"$set": {"active": True, "checked_status": "unchecked", "updated_at": now}, "$unset": {**UNCANCEL, **UNCHECK},
             "$push": {"rejected_cancels": record}})
    except DuplicateKeyError:   # the save journal undoes the Reject with this error
        raise HTTPException(409, "Final Reject ruka hai: is deposit ki lines ya challan reference ab doosre deposit me hain") from None
    if done.modified_count:
        await create_audit_log(cid, "salary_tds_deposit", entry["reverses_deposit_id"], "cancel_rejected", user["id"], user.get("name", ""),
                               {"cancelled_by_id": entry["id"]}, {"status": "live again", **record})


async def refuse_cancel(cid, deposit):
    """Before a cancel: a Rejected deposit (already out), or its cancel was Rejected (fix that cancel entry)."""
    if deposit.get("checked_status") == REJECTED:
        raise HTTPException(409, NO_CANCEL)
    if await db.salary_tds_deposits.find_one({"company_id": cid, "reverses_deposit_id": deposit["id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(409, CANCEL_REJECTED)


async def resend_cancel(user, before, when, reason):
    """Edit of a Rejected cancel entry: the cancel is sent again (new date / reason); its deposit is cancelled again."""
    cid, now = user["company_id"], stamp()
    original = await db.salary_tds_deposits.find_one({"company_id": cid, "id": before["reverses_deposit_id"]}, {"_id": 0})
    if not original or not original.get("active") or original.get("cancelled_by_id") or original.get("checked_status") == REJECTED:
        raise HTTPException(409, "Is cancel ka deposit ab khada nahi hai (Reject ya cancel ho chuka); cancel dobara nahi bheja ja sakta")
    if when < original["deposit_date"]:
        raise HTTPException(400, "Cancel date cannot be before the deposit date")
    if len(reason) < 5:
        raise HTTPException(400, "Cancel reason likhiye (kam se kam 5 akshar)")
    mark = {"cancelled_by_id": before["id"], "cancelled_on": when, "cancelled_at": now, "cancelled_by_name": user.get("name") or "", "active": False}
    held = await db.salary_tds_deposits.update_one({"company_id": cid, "id": original["id"], "active": True, "cancelled_by_id": None}, {"$set": mark})
    if held.modified_count != 1:
        raise HTTPException(409, "Is cancel ka deposit ab khada nahi hai; list dobara kholiye")
    update = {"deposit_date": when, "reason": reason, "checked_status": "unchecked", "revision": int(before.get("revision") or 1) + 1,
              "updated_by": user["id"], "updated_by_name": user.get("name") or "", "updated_at": now}
    await db.salary_tds_deposits.update_one({"company_id": cid, "id": before["id"]}, {"$set": update, "$unset": UNCHECK})
    after = {**{k: v for k, v in before.items() if k not in UNCHECK}, **update}
    await create_audit_log(cid, "salary_tds_deposit", before["id"], "update", user["id"], user.get("name") or "", before_data=before, after_data=after)
    await create_audit_log(cid, "salary_tds_deposit", original["id"], "cancel", user["id"], user.get("name") or "", before_data=original,
                           after_data={**original, **mark})
    return {"message": "Cancel dobara bheja gaya. Deposit phir se cancel hai; cancel entry Checking me hai.", "deposit": after}


async def rejected_list(user):
    """Rejected Salary TDS deposits and cancels: they count nowhere, so the register leaves them out; they are listed here to Edit."""
    rows = await db.salary_tds_deposits.find({"company_id": user["company_id"], "is_deleted": {"$ne": True}, "checked_status": REJECTED},
                                             {"_id": 0}).sort([("deposit_date", -1), ("created_at", -1)]).to_list(500)
    from salary_tds import slip_query
    ids = list({x["slip_id"] for r in rows for x in r.get("lines") or []})
    seen = set(await db.salary_slips.distinct("id", {**slip_query(user), "id": {"$in": ids}})) if ids else set()
    rows = [r for r in rows if r.get("lines") and all(x["slip_id"] in seen for x in r["lines"])]  # only deposits whose every slip this person sees
    return {"rows": [{"id": r["id"], "deposit_no": r.get("deposit_no") or "", "kind": "Cancel" if r.get("reverses_deposit_id") else "Deposit",
                      "date": r.get("deposit_date"), "ref": r.get("reference") or "", "bank_account_id": r.get("bank_account_id"),
                      "bank": r.get("bank_name") or "", "staff": r.get("staff_summary") or "", "staff_count": r.get("staff_count") or 0, "months": r.get("months") or "",
                      "amount": r.get("amount") or 0, "remarks": r.get("remarks") or "", "reason": r.get("reason") or "",
                      "reverses_deposit_no": r.get("reverses_deposit_no") or "", "rejected_reason": r.get("checker_comment") or r.get("flag_reason") or ""}
                     for r in rows]}

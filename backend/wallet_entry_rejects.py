"""Phase 3 own wallet entries (owner rule: a final Rejected entry counts nowhere; fixed by Edit): wallet transfer legs and adjustments
("Wallet top-up" / manual cut). Both legs of a transfer are one decision: what a checker decides on one leg, the other leg gets too.
A final Rejected leg is marked like a Rejected cash leg (source_rejected): its cash is back where it came from and no wallet balance,
book or report counts it. The final Reject waits while the wallet that received the money has spent it. Edit (transfer: both legs;
adjustment: amount / date / reason) counts it again and sends it back to Checking."""
from datetime import datetime, timezone

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from rejected_cash import FLAG
from rejected_rule import REJECTED

WAIT = ("Final Reject ruka hai: {name} me yeh paisa aage kharch ho chuka hai (Reject se uska balance {low:.2f} ho jayega). "
        "Pehle wahan ki entry theek kariye.")
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


def own(entry):
    return not entry.get("source_module") and entry.get("sub_type") not in ("EXPENSE", "EXPENSE_REVERSAL")


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def legs(cid, entry):
    if not entry.get("transfer_id"):
        return [entry]
    return await db.roznamcha_entries.find({"company_id": cid, "transfer_id": entry["transfer_id"], "source_module": None}, {"_id": 0}).to_list(3)


async def sync(user, entry, fields):
    """One decision for both legs of a wallet transfer (Checked, 2nd Opinion, Rejected)."""
    if own(entry) and entry.get("transfer_id"):
        await db.roznamcha_entries.update_many({"company_id": user["company_id"], "transfer_id": entry["transfer_id"], "source_module": None,
                                                "id": {"$ne": entry["id"]}}, {"$set": fields})


async def guard(user, entry, outcome):
    """Before Checking writes: the money a Rejected credit brought must still be in its wallet on every later day."""
    if outcome != REJECTED or not own(entry):
        return
    from wallet_transfer_edit import lowest_balance
    cid = user["company_id"]
    for leg in await legs(cid, entry):
        if leg["entry_type"] != "CREDIT" or leg.get(FLAG):
            continue
        wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": leg["wallet_id"]}, {"_id": 0})
        before, after = await lowest_balance(cid, wallet, []), await lowest_balance(cid, wallet, [leg["id"]])
        if after < 0 and after < before:
            raise HTTPException(409, WAIT.format(name=wallet.get("name") or "Wallet", low=after))


async def follow(user, entry, outcome):
    """After a final Reject: every leg stops counting and the wallet balances are worked out again."""
    if outcome != REJECTED or not own(entry):
        return
    from routers.roznamcha import _recalc_balance
    cid = user["company_id"]
    mine = [leg for leg in await legs(cid, entry) if not leg.get(FLAG)]
    for leg in mine:
        await db.roznamcha_entries.update_one({"company_id": cid, "id": leg["id"]}, {"$set": {FLAG: True, "updated_at": stamp()}})
        await create_audit_log(cid, "roznamcha_entry", leg["id"], "rejected_cash_back", user["id"], user.get("name", ""),
                               before_data=leg, after_data={FLAG: True})
    for wallet_id in {leg["wallet_id"] for leg in mine}:
        await _recalc_balance(wallet_id, cid)


class AdjustmentEdit(BaseModel):
    amount: float = Field(gt=0, allow_inf_nan=False)
    entry_date: str
    reason: str = Field(min_length=3, max_length=500)
    correction_reason: str = Field(default="", max_length=500)


async def edit_adjustment(entry_id, req, user):
    """Edit of a wallet adjustment (admin, like making one): amount, date, reason. A Rejected one counts again; back to Checking."""
    if not user.get("is_admin"):
        raise HTTPException(403, "Only admin can edit adjustments")
    from routers.roznamcha import _recalc_balance
    from wallet_access import available_or_stop
    from wallet_sources import get_wallet_source, validate_cash
    from wallet_transfer_edit import keeps_cash
    cid = user["company_id"]
    before = await db.roznamcha_entries.find_one({"company_id": cid, "id": entry_id, "sub_type": "ADJUSTMENT", "source_module": None}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Adjustment not found")
    reason, correction = req.reason.strip(), req.correction_reason.strip()
    if len(reason) < 3:
        raise HTTPException(400, "Adjustment needs an audit reason")
    if before.get("checked_status") == "checked" and len(correction) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    wallet = await get_wallet_source(user, before["wallet_id"], active=False)
    validate_cash(req.amount, req.entry_date, wallet)
    if before["entry_type"] == "DEBIT":
        await available_or_stop(user, wallet, req.amount, req.entry_date, before["id"])
    else:
        await keeps_cash(cid, wallet, before, (req.amount, req.entry_date))
    update = {"amount": req.amount, "entry_date": req.entry_date, "narration": f"Adjustment: {reason}", "checked_status": "unchecked",
              "correction_reason": correction or None, "revision": int(before.get("revision") or 1) + 1,
              "updated_by": user["id"], "updated_by_name": user.get("name", ""), "updated_at": stamp()}
    await db.roznamcha_entries.update_one({"company_id": cid, "id": entry_id}, {"$set": update, "$unset": {**UNCHECK, FLAG: ""}})
    balance = await _recalc_balance(wallet["id"], cid)
    await create_audit_log(cid, "roznamcha_adjustment", entry_id, "update", user["id"], user.get("name", ""), before_data=before,
                           after_data={**before, **update})
    from wallet_access import balance_or_none
    return {"message": "Adjustment updated; it goes back to Checking", "entry_id": entry_id, "wallet_balance": await balance_or_none(user, wallet, balance)}

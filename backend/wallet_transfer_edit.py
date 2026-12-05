"""Edit of a wallet transfer (owner 2026-12: "Har ek mein Edit button jodo"): both legs change together, go back to Checking,
and neither wallet may run short of cash on any day because of the change."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_cash import live
from supplier_settlement import money
from wallet_sources import get_wallet_source, validate_cash

UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}
SUB_TYPES = {("OFFICE", "STAFF"): "OFFICE_TO_STAFF", ("OFFICE", "SITE"): "OFFICE_TO_SITE", ("STAFF", "SITE"): "STAFF_TO_SITE",
             ("SITE", "STAFF"): "SITE_TO_STAFF", ("SITE", "SITE"): "SITE_TO_SITE", ("STAFF", "OFFICE"): "RETURN_TO_OFFICE",
             ("SITE", "OFFICE"): "RETURN_TO_OFFICE", ("STAFF", "STAFF"): "STAFF_TO_STAFF"}


async def lowest_balance(cid, wallet, exclude_ids, add=None):
    """Lowest day-end balance of the wallet with some lines left out and one credit (amount, date) added."""
    rows = await db.roznamcha_entries.aggregate([
        {"$match": live({"company_id": cid, "wallet_id": wallet["id"], "id": {"$nin": exclude_ids}})},
        {"$group": {"_id": "$entry_date", "net": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}},
    ], maxTimeMS=10000).to_list(None)
    days = {r["_id"]: r["net"] for r in rows}
    if add:
        days[add[1]] = days.get(add[1], 0) + add[0]
    running, low = money(wallet.get("opening_balance", 0)), money(wallet.get("opening_balance", 0))
    for day in sorted(days):
        running = money(running + days[day])
        low = min(low, running)
    return low


async def keeps_cash(cid, wallet, old_leg, new_credit):
    """The wallet that received the transfer must not go short on any day after the change."""
    before = await lowest_balance(cid, wallet, [], None)
    after = await lowest_balance(cid, wallet, [old_leg["id"]], new_credit)
    if after < 0 and after < before:
        raise HTTPException(409, f"{wallet['name']} ka paisa aage kharch ho chuka hai: is badlav se uska balance {after:.2f} ho jayega. "
                                 "Pehle wahan ki entry theek kariye.")


async def edit_transfer(transfer_id, req, user):
    cid = user["company_id"]
    legs = await db.roznamcha_entries.find({"company_id": cid, "transfer_id": transfer_id, "source_module": None}, {"_id": 0}).to_list(3)
    debit = next((leg for leg in legs if leg["entry_type"] == "DEBIT"), None)
    credit = next((leg for leg in legs if leg["entry_type"] == "CREDIT"), None)
    if len(legs) != 2 or not debit or not credit:
        raise HTTPException(404, "Transfer not found")
    if req.from_wallet_id == req.to_wallet_id:
        raise HTTPException(400, "Cannot transfer to same wallet")
    reason = (req.correction_reason or "").strip()
    if "checked" in (debit.get("checked_status"), credit.get("checked_status")) and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    await get_wallet_source(user, debit["wallet_id"], active=False)
    await get_wallet_source(user, credit["wallet_id"], active=False)
    src = await get_wallet_source(user, req.from_wallet_id, active=req.from_wallet_id != debit["wallet_id"])
    dst = await get_wallet_source(user, req.to_wallet_id, active=req.to_wallet_id != credit["wallet_id"])
    validate_cash(req.amount, req.entry_date, dst)
    from wallet_access import available_or_stop
    await available_or_stop(user, src, req.amount, req.entry_date, debit["id"] if src["id"] == debit["wallet_id"] else None)
    old_dst = dst if dst["id"] == credit["wallet_id"] else await db.roznamcha_wallets.find_one({"company_id": cid, "id": credit["wallet_id"]}, {"_id": 0})
    await keeps_cash(cid, old_dst, credit, (req.amount, req.entry_date) if old_dst["id"] == dst["id"] else None)
    now = datetime.now(timezone.utc).isoformat()
    common = {"amount": req.amount, "entry_date": req.entry_date, "checked_status": "unchecked", "correction_reason": reason or None,
              "updated_by": user["id"], "updated_by_name": user.get("name", ""), "updated_at": now}
    sides = {
        debit["id"]: {**common, "wallet_id": src["id"], "wallet_name": src["name"], "wallet_type": src["wallet_type"], "site_id": src.get("site_id"),
                      "counterparty_wallet_id": dst["id"], "counterparty_wallet_name": dst["name"],
                      "narration": req.narration or f"Transfer to {dst['name']}", "revision": int(debit.get("revision") or 1) + 1},
        credit["id"]: {**common, "wallet_id": dst["id"], "wallet_name": dst["name"], "wallet_type": dst["wallet_type"], "site_id": dst.get("site_id"),
                       "sub_type": SUB_TYPES.get((src["wallet_type"], dst["wallet_type"]), "WALLET_TRANSFER"),
                       "counterparty_wallet_id": src["id"], "counterparty_wallet_name": src["name"],
                       "narration": req.narration or f"Received from {src['name']}", "revision": int(credit.get("revision") or 1) + 1},
    }
    for leg_id, values in sides.items():
        await db.roznamcha_entries.update_one({"company_id": cid, "id": leg_id}, {"$set": values, "$unset": {**UNCHECK, "source_rejected": ""}})  # a Rejected transfer counts again
    from routers.roznamcha import _recalc_balance
    for wallet_id in {debit["wallet_id"], credit["wallet_id"], src["id"], dst["id"]}:
        await _recalc_balance(wallet_id, cid)
    await create_audit_log(cid, "roznamcha_transfer", transfer_id, "update", user["id"], user.get("name", ""),
                           {"debit": debit, "credit": credit}, {"from": src["name"], "to": dst["name"], "amount": req.amount,
                                                                "entry_date": req.entry_date, "reason": reason})
    return {"message": "Transfer updated; both sides go back to Checking", "transfer_id": transfer_id}

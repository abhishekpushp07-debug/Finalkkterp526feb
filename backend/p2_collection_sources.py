"""Actual receiving custody for P2. No synthetic gross-up or inferred wallet."""
from datetime import datetime, timezone
import uuid

from fastapi import HTTPException
from deps import db, get_next_number
from ledger_periods import validate_period
from wallet_sources import get_wallet_source, balance_of, validate_cash, visible_wallet_query


async def receiving_source(user, request):
    if request.mode == "cash":
        if request.bank_account_id:
            raise HTTPException(400, "Cash collection cannot credit a bank account")
        if not request.cash_wallet_id:
            raise HTTPException(400, "Select the cash custody that actually received this collection")
        wallet = await get_wallet_source(user, request.cash_wallet_id)
        validate_cash(request.amount_received, request.receipt_date, wallet)
        return {"cash_wallet_id": wallet["id"], "cash_custody_name": wallet["name"],
                "custody_site_id": wallet.get("site_id"), "bank_account_id": None,
                "receiving_account_name": wallet["name"], "collection_basis": "wallet_cash"}
    if request.cash_wallet_id:
        raise HTTPException(400, "Bank or UPI collection cannot also credit a cash wallet")
    bank = await db.bank_accounts.find_one(
        {"company_id": user["company_id"], "id": request.bank_account_id}, {"_id": 0})
    if not bank or bank.get("status", "active") != "active" or bank.get("active") is False:
        raise HTTPException(400, "Select an active receiving bank account in this company")
    validate_period(bank.get("opening_date"), request.receipt_date)
    return {"bank_account_id": bank["id"], "cash_wallet_id": None,
            "receiving_account_name": bank.get("bank_name") or bank.get("name") or bank["id"],
            "receiving_account_last4": str(bank.get("account_number") or bank.get("account_no") or "")[-4:],
            "collection_basis": "bank_cash"}


async def post_cash_collection(user, receipt):
    """One linked wallet credit in the same journaled business command."""
    if receipt["mode"] != "cash":
        return
    wallet = await get_wallet_source(user, receipt["cash_wallet_id"])
    now = datetime.now(timezone.utc).isoformat()
    entry = {"id": str(uuid.uuid4()), "company_id": user["company_id"],
        "entry_no": await get_next_number(user["company_id"], "roznamcha", "RZ"),
        "wallet_id": wallet["id"], "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"],
        "site_id": wallet.get("site_id"), "entry_type": "CREDIT", "sub_type": "P2_COLLECTION",
        "amount": receipt["amount_received"], "entry_date": receipt["receipt_date"],
        "is_expense": False, "source_module": "p2", "source_receipt_id": receipt["id"],
        "p2_deal_id": receipt["p2_deal_id"], "narration": f"P2 collection {receipt['receipt_no']}",
        "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now}
    await db.roznamcha_entries.insert_one(dict(entry))
    await db.p2_receipts.update_one({"company_id": user["company_id"], "id": receipt["id"]},
                                  {"$set": {"source_wallet_entry_id": entry["id"]}})
    receipt["source_wallet_entry_id"] = entry["id"]
    await db.roznamcha_wallets.update_one({"company_id": user["company_id"], "id": wallet["id"]},
        {"$set": {"current_balance": await balance_of(wallet, user["company_id"]), "updated_at": now}})


async def cash_choices(user):
    rows = await db.roznamcha_wallets.find({**await visible_wallet_query(user), "active": True},
        {"_id": 0, "id": 1, "name": 1, "wallet_type": 1, "site_id": 1, "opening_date": 1}).sort("name", 1).limit(501).to_list(501)
    if len(rows) > 500:
        raise HTTPException(409, "Cash custody options exceed the complete-list limit")
    return {"wallets": rows}

CHECK_FIELDS = ("_id", "checked_by", "checked_at", "opened_by", "first_opened_at", "page_session_id", "open_count", "checker_comment", "flagged_by",
                "flagged_at", "flag_reason", "updated_by", "attachments", "attachment", "source_wallet_entry_id", "reversal_id", "reversal_date")


def not_ahead(when, earliest):
    """A cancel is dated today or earlier. An entry that is itself dated ahead can still be cancelled on its own date."""
    from zoneinfo import ZoneInfo
    if when > max(datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat(), earliest):
        raise HTTPException(409, "Cancel ki tareekh aaj ke baad ki nahi ho sakti")


async def cancel_collection(receipt, request, user):
    """Full cancel: a minus collection on the chosen date takes the same money out of the same bank / cash wallet; the original stays."""
    from source_corrections import dated
    from wallet_sources import require_available
    cid = user["company_id"]
    if receipt.get("reverses_receipt_id"):
        raise HTTPException(409, "Yeh khud cancel ki entry hai; ise dobara cancel nahi kiya ja sakta")
    if receipt.get("reversal_id") or await db.p2_receipts.find_one({"company_id": cid, "reverses_receipt_id": receipt["id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Yeh collection pehle hi cancel ho chuki hai")
    amount, when, now = receipt["amount_received"], dated(request, receipt["receipt_date"]), datetime.now(timezone.utc).isoformat()
    not_ahead(when, receipt["receipt_date"])
    wallet = None
    if receipt.get("mode") == "cash":
        if not receipt.get("cash_wallet_id"):
            raise HTTPException(409, "Is purani cash collection ka wallet record me nahi hai; yeh cancel nahi ho sakti")
        wallet = await get_wallet_source(user, receipt["cash_wallet_id"])
        try:
            await require_available(user, wallet, amount, when)
        except HTTPException as exc:
            if "Insufficient dated cash" not in str(exc.detail):
                raise
            raise HTTPException(409, f"{wallet['name']} me us tareekh par itna cash nahi hai; collection cancel nahi ho sakti") from None
    else:
        bank = await db.bank_accounts.find_one({"company_id": cid, "id": receipt.get("bank_account_id")}, {"_id": 0})
        if not bank or bank.get("status", "active") != "active" or bank.get("active") is False:
            raise HTTPException(409, "Jis bank me yeh collection aayi thi woh ab chalu nahi hai; pehle bank chalu kijiye")
    contra = {**receipt, "id": str(uuid.uuid4()), "receipt_no": await get_next_number(cid, "p2_receipt", "P2R"), "receipt_date": when,
        "amount_received": -amount, "cancelled_amount": amount, "reverses_receipt_id": receipt["id"], "reverses_receipt_no": receipt.get("receipt_no"),
        "remarks": request.reason, "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now}
    for key in CHECK_FIELDS:
        contra.pop(key, None)
    if wallet:
        entry = {"id": str(uuid.uuid4()), "company_id": cid, "entry_no": await get_next_number(cid, "roznamcha", "RZ"),
            "wallet_id": wallet["id"], "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"], "site_id": wallet.get("site_id"),
            "entry_type": "DEBIT", "sub_type": "P2_COLLECTION_REVERSAL", "amount": amount, "entry_date": when, "is_expense": False,
            "source_module": "p2", "source_receipt_id": contra["id"], "p2_deal_id": receipt["p2_deal_id"],
            "reverses_entry_id": receipt.get("source_wallet_entry_id"),
            "narration": f"P2 collection {receipt.get('receipt_no')} cancelled: {request.reason}", "checked_status": "unchecked",
            "created_by": user["id"], "created_by_name": user["name"], "created_at": now, "updated_at": now}
        contra["source_wallet_entry_id"] = entry["id"]
        await db.roznamcha_entries.insert_one(dict(entry))
    await db.p2_receipts.insert_one(dict(contra))
    await db.p2_receipts.update_one({"company_id": cid, "id": receipt["id"]},
                                  {"$set": {"reversal_id": contra["id"], "reversal_date": when, "updated_at": now}})
    if wallet:
        await db.roznamcha_wallets.update_one({"company_id": cid, "id": wallet["id"]},
            {"$set": {"current_balance": await balance_of(wallet, cid), "updated_at": now}})
    return contra

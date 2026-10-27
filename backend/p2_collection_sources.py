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
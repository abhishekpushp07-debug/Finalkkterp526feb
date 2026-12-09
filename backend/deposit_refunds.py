"""Phase 2.1b (owner 2026-12-07, Kharcha ka Ek Niyam §3): a Jama coming back is an entry of its own on the day it comes —
minus kharcha that day, money into the bank, the jama's 'baaki' goes down. The jama itself never changes."""
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from datetime import date as Date

from fastapi import HTTPException
from pydantic import BaseModel, field_validator

from deps import create_audit_log, db, get_next_number
from rejected_rule import counting, counts
from supplier_settlement import money

REFUND = "deposit_refund"
OWN_SOURCES = (None, "", "wallet_spend")   # a jama given by bank / cash payment or from a wallet


class DepositRefundRequest(BaseModel):
    refund_date: str
    amount: float
    bank_account_id: str
    reference_no: str = ""
    remarks: str = ""

    @field_validator("refund_date")
    @classmethod
    def valid_date(cls, value):
        return Date.fromisoformat(value).isoformat()

    @field_validator("amount")
    @classmethod
    def valid_amount(cls, value):
        if value <= 0 or money(value) != value:
            raise ValueError("Amount positive ho, do decimal tak")
        return value


async def returned(cid, deposit_ids):
    """Money back so far per jama (Rejected wapsi counts nowhere)."""
    rows = await db.payments.aggregate([
        {"$match": counting({"company_id": cid, "source_module": REFUND, "source_payment_id": {"$in": list(deposit_ids)}})},
        {"$group": {"_id": "$source_payment_id", "back": {"$sum": "$amount"}}}]).to_list(None)
    return {r["_id"]: money(-r["back"]) for r in rows}


async def guard_refunds(cid, payment_id, keep_at_least=None):
    """A jama with money already back (or zabt) cannot be rejected, reversed, moved or cut below that amount."""
    if not payment_id:
        return
    from deposit_forfeits import forfeited
    back = (await returned(cid, [payment_id])).get(payment_id, 0)
    kept = (await forfeited(cid, [payment_id])).get(payment_id, 0)
    if (back or kept) and (keep_at_least is None or keep_at_least < back + kept):
        if kept:
            raise HTTPException(409, f"Is jama ka ₹{kept:,.2f} zabt likha hai. Pehle woh zabt hataiye, phir yeh badlaav kariye.")
        raise HTTPException(409, f"Is jama mein se ₹{back:,.2f} wapas aa chuka hai. Pehle woh 'Jama wapas' entry Reject kariye, phir yeh badlaav kariye.")


@asynccontextmanager
async def busy(cid, deposit_id):
    """One wapsi / zabt at a time for a jama, so two clicks never take out more than was given."""
    now = datetime.now(UTC)
    held = await db.payments.update_one(
        {"company_id": cid, "id": deposit_id, "$or": [{"refund_busy": {"$exists": False}}, {"refund_busy": {"$lt": (now - timedelta(seconds=30)).isoformat()}}]},
        {"$set": {"refund_busy": now.isoformat()}})
    if not held.modified_count:
        raise HTTPException(409, "Is jama ki ek wapsi / zabt abhi save ho rahi hai; thodi der baad dobara try kariye")
    try:
        yield
    finally:
        await db.payments.update_one({"company_id": cid, "id": deposit_id}, {"$unset": {"refund_busy": ""}})


async def deposit_position(cid, deposit):
    refunds = await db.payments.find({"company_id": cid, "source_module": REFUND, "source_payment_id": deposit["id"]},
        {"_id": 0, "id": 1, "payment_no": 1, "payment_date": 1, "amount": 1, "checked_status": 1, "remarks": 1}).sort("payment_date", 1).to_list(None)
    from deposit_forfeits import forfeit_list
    back = money(sum(-r["amount"] for r in refunds if counts(r)))
    zabt = await forfeit_list(cid, deposit["id"])
    kept = money(sum(f["amount"] for f in zabt if not f.get("undone_at")))
    return {"payment_id": deposit["id"], "payment_no": deposit.get("payment_no"), "payment_date": deposit["payment_date"],
            "deposit_kind": deposit.get("deposit_kind"), "amount": money(deposit["amount"]), "returned": back, "forfeited": kept,
            "left": money(deposit["amount"] - back - kept), "refunds": [{**r, "amount": money(-r["amount"])} for r in refunds], "forfeits": zabt,
            "expected_return_date": deposit.get("expected_return_date"), "return_date_history": deposit.get("return_date_history") or []}


async def live_deposit(user, payment_id):
    deposit = await db.payments.find_one({"company_id": user["company_id"], "id": payment_id}, {"_id": 0})
    if not deposit:
        raise HTTPException(404, "Payment not found")
    from transaction_queries import assert_site_access
    assert_site_access(user, deposit.get("site_id"))
    if deposit.get("payment_purpose") != "deposit" or deposit.get("source_module") not in OWN_SOURCES or deposit.get("amount", 0) <= 0:
        raise HTTPException(409, "Yeh payment Jama nahi hai; wapsi sirf Jama ki hoti hai")
    return deposit


async def refund_deposit(payment_id, request, user):
    cid = user["company_id"]
    deposit = await live_deposit(user, payment_id)
    if not counts(deposit):
        raise HTTPException(409, "Reject hua jama hisaab mein nahi hai; uski wapsi nahi banti")
    if deposit.get("reversal_id") or deposit.get("status") == "reversed":
        raise HTTPException(409, "Reverse hua jama pehle hi cancel hai; uski wapsi nahi banti")
    if request.refund_date < deposit["payment_date"]:
        raise HTTPException(400, "Wapsi ki tareekh jama ki tareekh se pehle nahi ho sakti")
    site = await db.sites.find_one({"company_id": cid, "id": deposit["site_id"]}, {"_id": 0})
    from routers.site_lifecycle import guard_site_active
    guard_site_active(site)
    if not await db.bank_accounts.find_one({"company_id": cid, "id": request.bank_account_id}, {"_id": 1}):
        raise HTTPException(400, "Paisa kis bank mein aaya, woh company bank chuniye")
    now = datetime.now(UTC)
    async with busy(cid, deposit["id"]):
        left = (await deposit_position(cid, deposit))["left"]
        if request.amount > left:
            raise HTTPException(409, f"Is jama mein sirf ₹{left:,.2f} baaki hai")
        refund = {"id": str(uuid.uuid4()), "company_id": cid, "payment_no": await get_next_number(cid, "payment", "JW"),
                  "payment_date": request.refund_date, "payment_type": deposit.get("payment_type"), "site_id": deposit["site_id"],
                  "project_id": deposit.get("project_id"), "party_id": deposit["party_id"], "party_type": deposit["party_type"],
                  "bank_account_id": request.bank_account_id, "is_cash": False, "is_audit": True, "amount": -request.amount,
                  "reference_no": request.reference_no, "bill_references": [], "allocations": [], "attachments": [],
                  "remarks": request.remarks.strip() or f"Jama wapas: {deposit.get('payment_no')}", "checked_status": "unchecked",
                  "source_module": REFUND, "source_payment_id": deposit["id"], "payment_purpose": "deposit",
                  "deposit_kind": deposit.get("deposit_kind"), "party_bank": None, "created_by": user["id"],
                  "created_at": now.isoformat(), "updated_at": now.isoformat(),
                  **{k: deposit[k] for k in ("sc_deal_id", "sc_deal_name", "cost_basis") if deposit.get(k)}}
        await db.payments.insert_one(dict(refund))
    await create_audit_log(cid, "payment", refund["id"], "create", user["id"], user["name"], after_data=refund)
    await create_audit_log(cid, "payment", deposit["id"], "deposit_refund", user["id"], user["name"], None,
                           {"refund_id": refund["id"], "amount": request.amount, "refund_date": request.refund_date})
    from materialization import on_payment_create
    await on_payment_create(cid, refund["site_id"], refund["payment_date"], refund["amount"])
    return {"message": "Jama wapas likh diya", "refund": refund, "position": await deposit_position(cid, deposit)}

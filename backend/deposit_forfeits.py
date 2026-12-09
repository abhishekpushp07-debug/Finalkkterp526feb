"""Owner 9 Dec 2026 (pre-live plan, pocket 6): a Jama the department keeps (zabt). Business books: no kharcha change (the jama was
kharcha on the day it was given); only its 'baaki' goes down. CA / Tally: 'EMD / Security Forfeited' Dr, the jama ledger Cr.
Undo never deletes: the zabt line keeps who undid it, when and why."""
import uuid
from datetime import UTC, datetime
from datetime import date as Date

from fastapi import HTTPException
from pydantic import BaseModel, field_validator

from deps import create_audit_log, db
from supplier_settlement import money

LIVE = {"undone_at": None}


class DepositForfeitRequest(BaseModel):
    forfeit_date: str
    amount: float
    reason: str

    @field_validator("forfeit_date")
    @classmethod
    def valid_date(cls, value):
        return Date.fromisoformat(value).isoformat()

    @field_validator("amount")
    @classmethod
    def valid_amount(cls, value):
        if value <= 0 or money(value) != value:
            raise ValueError("Amount positive ho, do decimal tak")
        return value

    @field_validator("reason")
    @classmethod
    def valid_reason(cls, value):
        value = " ".join((value or "").split())[:300]
        if not value:
            raise ValueError("Zabt hone ka kaaran likhiye")
        return value


class ForfeitUndoRequest(BaseModel):
    reason: str

    @field_validator("reason")
    @classmethod
    def valid_reason(cls, value):
        value = " ".join((value or "").split())[:300]
        if not value:
            raise ValueError("Zabt hatane ka kaaran likhiye")
        return value


async def forfeited(cid, deposit_ids, end=None):
    """Zabt so far per jama (undone zabt counts nowhere); `end` = only zabt up to that day."""
    match = {"company_id": cid, "payment_id": {"$in": list(deposit_ids)}, **LIVE}
    if end:
        match["forfeit_date"] = {"$lte": end}
    rows = await db.deposit_forfeits.aggregate([{"$match": match}, {"$group": {"_id": "$payment_id", "kept": {"$sum": "$amount"}}}]).to_list(None)
    return {r["_id"]: money(r["kept"]) for r in rows}


async def forfeit_list(cid, deposit_id):
    return await db.deposit_forfeits.find({"company_id": cid, "payment_id": deposit_id}, {"_id": 0, "company_id": 0}).sort("forfeit_date", 1).to_list(None)


async def forfeit_deposit(payment_id, request, user):
    from deposit_refunds import busy, deposit_position, live_deposit
    from rejected_rule import counts
    cid = user["company_id"]
    deposit = await live_deposit(user, payment_id)
    if not counts(deposit) or deposit.get("reversal_id") or deposit.get("status") == "reversed":
        raise HTTPException(409, "Reject ya reverse hua jama hisaab mein nahi hai; uska zabt nahi banta")
    if request.forfeit_date < deposit["payment_date"]:
        raise HTTPException(400, "Zabt ki tareekh jama ki tareekh se pehle nahi ho sakti")
    from routers.site_lifecycle import guard_site_active
    guard_site_active(await db.sites.find_one({"company_id": cid, "id": deposit["site_id"]}, {"_id": 0}))
    async with busy(cid, deposit["id"]):
        left = (await deposit_position(cid, deposit))["left"]
        if request.amount > left:
            raise HTTPException(409, f"Is jama mein sirf ₹{left:,.2f} baaki hai")
        now = datetime.now(UTC).isoformat()
        row = {"id": str(uuid.uuid4()), "company_id": cid, "payment_id": deposit["id"], "payment_no": deposit.get("payment_no"),
               "site_id": deposit["site_id"], "party_id": deposit["party_id"], "deposit_kind": deposit.get("deposit_kind"),
               "forfeit_date": request.forfeit_date, "amount": request.amount, "reason": request.reason,
               "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": now, "undone_at": None}
        await db.deposit_forfeits.insert_one(dict(row))
    await create_audit_log(cid, "payment", deposit["id"], "deposit_forfeit", user["id"], user.get("name", ""), None,
                           {"forfeit_id": row["id"], "amount": request.amount, "forfeit_date": request.forfeit_date, "reason": request.reason})
    row.pop("company_id")
    return {"message": "Jama zabt likh diya; kharcha nahi badla", "forfeit": row, "position": await deposit_position(cid, deposit)}


async def undo_forfeit(payment_id, forfeit_id, request, user):
    from deposit_refunds import deposit_position, live_deposit
    cid = user["company_id"]
    deposit = await live_deposit(user, payment_id)
    now = datetime.now(UTC).isoformat()
    done = await db.deposit_forfeits.update_one({"company_id": cid, "id": forfeit_id, "payment_id": deposit["id"], **LIVE},
                                                {"$set": {"undone_at": now, "undone_by": user["id"], "undone_by_name": user.get("name", ""), "undo_reason": request.reason}})
    if not done.matched_count:
        raise HTTPException(404, "Yeh zabt nahi mila ya pehle hi hataya ja chuka hai")
    await create_audit_log(cid, "payment", deposit["id"], "deposit_forfeit_undo", user["id"], user.get("name", ""), None,
                           {"forfeit_id": forfeit_id, "reason": request.reason})
    return {"message": "Zabt hata diya; jama phir se baaki mein", "position": await deposit_position(cid, deposit)}


async def ensure_indexes():
    await db.deposit_forfeits.create_index([("company_id", 1), ("payment_id", 1)], name="company_payment")
    await db.deposit_forfeits.create_index([("company_id", 1), ("forfeit_date", 1)], name="company_date")

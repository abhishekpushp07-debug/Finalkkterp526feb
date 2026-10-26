"""Bill allocations are settlement metadata, never another cash/cost posting."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

from deps import db
from transaction_queries import assert_site_access


def money(value):
    return float(Decimal(str(value or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def external_bill_query():
    return {"bill_type": {"$ne": "site_transfer_bill"},
            "document_type": {"$ne": "site_to_site"}, "status": {"$ne": "cancelled"}}


class PaymentAllocation(BaseModel):
    bill_id: str = Field(min_length=1, max_length=100)
    amount: float = Field(gt=0, allow_inf_nan=False)
    allocation_date: str | None = None

    @field_validator("allocation_date")
    @classmethod
    def valid_date(cls, value):
        if value and date.fromisoformat(value).isoformat() != value:
            raise ValueError("Use YYYY-MM-DD")
        return value


async def allocated_by_bill(company_id, bill_ids, *, exclude_payment_id=None, as_of=None):
    match = {"company_id": company_id, "amount": {"$gt": 0},
             "reversal_id": {"$in": [None, ""]}, "allocations.bill_id": {"$in": bill_ids}}
    if exclude_payment_id:
        match["id"] = {"$ne": exclude_payment_id}
    if as_of:
        match["payment_date"] = {"$lte": as_of}
    allocation_match = {"allocations.bill_id": {"$in": bill_ids}}
    if as_of:
        allocation_match["allocations.allocation_date"] = {"$lte": as_of}
    rows = await db.payments.aggregate([
        {"$match": match}, {"$unwind": "$allocations"}, {"$match": allocation_match},
        {"$group": {"_id": "$allocations.bill_id", "paid": {"$sum": "$allocations.amount"}}},
        {"$project": {"_id": 0, "bill_id": "$_id", "paid": 1}},
    ], maxTimeMS=10000).to_list(len(bill_ids))
    return {row["bill_id"]: money(row["paid"]) for row in rows}


async def resolve_allocations(user, payment, requested=None, references=None, exclude_id=None):
    explicit = requested is not None
    rows = [row.model_dump() if isinstance(row, BaseModel) else row for row in (requested or [])]
    ids = [row["bill_id"] for row in rows] if explicit else list(references or [])
    if len(ids) > 100 or len(set(ids)) != len(ids):
        raise HTTPException(400, "Choose up to100 different bills")
    if not ids:
        return []
    bills = await db.bills.find({"company_id": user["company_id"], "id": {"$in": ids},
                                **external_bill_query()}, {"_id": 0}).to_list(100)
    if len(bills) != len(ids):
        raise HTTPException(400, "One or more invoices are unavailable or are internal transfer vouchers")
    for bill in bills:
        if bill.get("party_id") != payment["party_id"]:
            raise HTTPException(400, "Every allocation must belong to the same supplier")
        assert_site_access(user, bill["site_id"])
        if bill["site_id"] != payment["site_id"]:
            raise HTTPException(409, "Cross-site settlement needs an explicit site reclassification. Use a payment for the invoice site.")
        if money(bill.get("retention_amount")) > 0:
            raise HTTPException(409, "A retained invoice requires its retention settlement workflow")
    paid = await allocated_by_bill(user["company_id"], ids, exclude_payment_id=exclude_id)
    by_id = {bill["id"]: bill for bill in bills}
    remaining = money(payment["amount"])
    selected = rows if explicit else [{"bill_id": bill["id"]} for bill in sorted(
        bills, key=lambda bill: (bill["bill_date"], bill["id"]))]
    allocations = []
    for selection in selected:
        bill = by_id[selection["bill_id"]]
        available = money(bill.get("grand_total", bill.get("total_amount", 0)) - paid.get(bill["id"], 0))
        value = money(selection["amount"]) if explicit else money(min(remaining, max(available, 0)))
        if value < 0 or value > remaining or value > available:
            raise HTTPException(409, "Allocation exceeds the remaining payment or invoice balance")
        if not value:
            continue
        effective = selection.get("allocation_date") or max(payment["payment_date"], bill["bill_date"])
        if effective < payment["payment_date"] or effective < bill["bill_date"]:
            raise HTTPException(400, "Allocation date cannot precede its payment or invoice")
        allocations.append({"bill_id": bill["id"], "bill_no": bill["bill_no"],
                            "site_id": bill["site_id"], "amount": value, "allocation_date": effective})
        remaining = money(remaining - value)
    return allocations


async def guard_allocated_bill_edit(user, before, request):
    paid = (await allocated_by_bill(user["company_id"], [before["id"]])).get(before["id"], 0)
    if paid and (request.party_id != before.get("party_id") or request.site_id != before.get("site_id")):
        raise HTTPException(409, "Remove or correct invoice allocations before changing its supplier/site")
    if money(request.grand_total or request.total_amount) < paid:
        raise HTTPException(409, "Invoice value cannot be less than its allocated payments")
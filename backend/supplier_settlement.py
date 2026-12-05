"""Bill allocations are settlement metadata, never another cash/cost posting."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

from deps import db
from rejected_rule import COUNTS, counting
from transaction_queries import assert_site_access


def money(value):
    rounded = Decimal(str(value or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return 0.0 if rounded.is_zero() else float(rounded)


def unreversed_at(cutoff):
    """Absence is not a fabricated future date (which can equal a valid cutoff)."""
    reversal_date = {"$ifNull": [{"$arrayElemAt": ["$_reversal.payment_date", 0]}, None]}
    return {"$or": [{"$eq": [reversal_date, None]}, {"$gt": [reversal_date, cutoff]}]}


def external_bill_query(with_rejected=False):
    """Supplier / labour bills that count. A final Rejected bill counts nowhere (rejected_rule); a list or an entry page
    passes with_rejected=True, so the bill stays visible there, named Rejected."""
    query = {"bill_type": {"$ne": "site_transfer_bill"}, "document_type": {"$ne": "site_to_site"}, "status": {"$ne": "cancelled"}}
    return query if with_rejected else {**query, **COUNTS}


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
    match = {"company_id": company_id, "amount": {"$gt": 0}, "allocations.bill_id": {"$in": bill_ids}}
    if not as_of:
        match["reversal_id"] = {"$in": [None, ""]}
    if exclude_payment_id:
        match["id"] = {"$ne": exclude_payment_id}
    if as_of:
        match["payment_date"] = {"$lte": as_of}
    allocation_match = {"allocations.bill_id": {"$in": bill_ids}}
    if as_of:
        allocation_match["allocations.allocation_date"] = {"$lte": as_of}
    pipeline = [{"$match": counting(match)}]
    if as_of:
        pipeline += [{"$lookup": {"from": "payments", "let": {"reversal": "$reversal_id"}, "pipeline": [
            {"$match": {"company_id": company_id, "$expr": {"$eq": ["$id", "$$reversal"]}}},
            {"$project": {"_id": 0, "payment_date": 1}}, {"$limit": 1}], "as": "_reversal"}},
            {"$match": {"$expr": unreversed_at(as_of)}}]
    rows = await db.payments.aggregate(pipeline + [
        {"$unwind": "$allocations"}, {"$match": allocation_match},
        {"$lookup": {"from": "bills", "let": {"bill": "$allocations.bill_id", "site": "$site_id", "party": "$party_id"},
            "pipeline": [{"$match": {"company_id": company_id, "$expr": {"$and": [
                {"$eq": ["$id", "$$bill"]}, {"$eq": ["$site_id", "$$site"]}, {"$eq": ["$party_id", "$$party"]}]}}},
                {"$project": {"_id": 0, "id": 1}}, {"$limit": 1}], "as": "_invoice_source"}},
        {"$lookup": {"from": "opening_balances", "let": {"source": "$allocations.bill_id", "site": "$site_id", "party": "$party_id"}, "pipeline": [
            {"$match": {"company_id": company_id, "kind": "supplier_retention", "status": "posted", "$expr": {"$and": [
                {"$eq": ["$id", "$$source"]}, {"$eq": ["$site_id", "$$site"]}, {"$eq": ["$entity_id", "$$party"]}]}}}, {"$match": COUNTS},
            {"$project": {"_id": 0, "id": 1}}], "as": "_opening_source"}},
        {"$match": {"$or": [{"_invoice_source.0.id": {"$exists": True}}, {"_opening_source.0.id": {"$exists": True}}]}},
        {"$group": {"_id": "$allocations.bill_id", "paid": {"$sum": "$allocations.amount"}}},
        {"$project": {"_id": 0, "bill_id": "$_id", "paid": 1}},
    ], maxTimeMS=10000).to_list(len(bill_ids))
    return {row["bill_id"]: money(row["paid"]) for row in rows}


async def resolve_allocations(user, payment, requested=None, references=None, exclude_id=None):
    from ledger_periods import validate_period
    validate_period(None, payment["payment_date"])
    explicit = requested is not None
    rows = [row.model_dump() if isinstance(row, BaseModel) else row for row in (requested or [])]
    ids = [row["bill_id"] for row in rows] if explicit else list(references or [])
    if explicit and references and set(ids) != set(references):
        raise HTTPException(400, "Invoice references and explicit allocations must identify the same bills")
    if len(ids) > 100 or len(set(ids)) != len(ids):
        raise HTTPException(400, "Choose up to100 different bills")
    if not ids:
        return []
    bills = await db.bills.find({"company_id": user["company_id"], "id": {"$in": ids},
                                **external_bill_query()}, {"_id": 0}).to_list(100)
    from opening_adapters import supplier_openings
    bills.extend(await supplier_openings(user, source_ids=ids))
    if len(bills) != len(ids):
        raise HTTPException(400, "One or more invoices are unavailable or are internal transfer vouchers")
    for bill in bills:
        if bill.get("party_id") != payment["party_id"]:
            raise HTTPException(400, "Every allocation must belong to the same supplier")
        assert_site_access(user, bill["site_id"])
        if bill["site_id"] != payment["site_id"]:
            raise HTTPException(409, "Cross-site settlement needs an explicit site reclassification. Use a payment for the invoice site.")
        if money(bill.get("retention_amount")) > 0 and bill.get("settlement_contract_version") != 2:
            raise HTTPException(409, "A retained invoice requires its retention settlement workflow")
    from bill_settlement_core import positions, allocation_timeline
    balances = await positions(user["company_id"], bills, exclude_payment_id=exclude_id)
    by_id = {bill["id"]: bill for bill in bills}
    remaining = money(payment["amount"])
    selected = rows if explicit else [{"bill_id": bill["id"]} for bill in sorted(
        bills, key=lambda bill: (bill["bill_date"], bill["id"]))]
    allocations = []
    for selection in selected:
        bill = by_id[selection["bill_id"]]
        if explicit and money(selection["amount"]) != selection["amount"]:
            raise HTTPException(400, "Allocation amounts must use at most two decimal places")
        available = balances[bill["id"]]["payable_now"]
        value = money(selection["amount"]) if explicit else money(min(remaining, max(available, 0)))
        if value < 0 or value > remaining or value > available:
            raise HTTPException(409, "Allocation exceeds the remaining payment or invoice balance")
        if not value:
            continue
        effective = selection.get("allocation_date") or max(payment["payment_date"], bill["bill_date"])
        validate_period(None, effective)
        if effective < payment["payment_date"] or effective < bill["bill_date"]:
            raise HTTPException(400, "Allocation date cannot precede its payment or invoice")
        allocations.append({"bill_id": bill["id"], "bill_no": bill["bill_no"],
                            "site_id": bill["site_id"], "amount": value, "allocation_date": effective})
        remaining = money(remaining - value)
    if not explicit and references and (remaining > 0 or {a["bill_id"] for a in allocations} != set(ids)):
        raise HTTPException(409, "Selected invoices cannot receive this full payment. Adjust the amount or invoice selection; an advance must be recorded explicitly without bill references")
    await allocation_timeline(user, ids, [{"bill_id": a["bill_id"], "date": a["allocation_date"], "delta": -a["amount"]} for a in allocations], exclude_id)
    return allocations


async def guard_allocated_bill_edit(user, before, request):
    from bill_settlement_core import invoice_fields, allocation_timeline, event_totals
    fields = invoice_fields(request)
    paid = (await allocated_by_bill(user["company_id"], [before["id"]])).get(before["id"], 0)
    if paid and (request.party_id != before.get("party_id") or request.site_id != before.get("site_id")):
        raise HTTPException(409, "Remove or correct invoice allocations before changing its supplier/site")
    if fields["party_liability_amount"] < paid:
        raise HTTPException(409, "Invoice value cannot be less than its allocated payments")
    if paid and request.bill_date != before["bill_date"]:
        raise HTTPException(409, "Correct linked allocations before changing the invoice effective date")
    protected_changed = any(getattr(request, key) != before.get(key, 0) for key in
        ("grand_total", "retention_amount", "withholding_amount", "bill_date", "party_id", "site_id"))
    if protected_changed and (await db.bill_retention_events.find_one({"company_id": user["company_id"], "bill_id": before["id"]}, {"_id": 0, "id": 1})
        or await db.bill_withholding_remittances.find_one(counting({"company_id": user["company_id"], "bill_id": before["id"]}), {"_id": 0, "id": 1})):
        raise HTTPException(409, "Released/remitted invoice terms need a source-linked correction, not a rewrite")
    await allocation_timeline(user, [before["id"]], replacements={before["id"]: fields["initial_payable_amount"]})
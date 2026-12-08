from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from deps import db, require_permission, create_audit_log
from supplier_settlement import PaymentAllocation, allocated_by_bill, external_bill_query, money, resolve_allocations, unreversed_at
from transaction_queries import site_scope
from ledger_periods import validate_period
from transaction_queries import assert_site_access
from bill_settlement_core import positions, liability_expression
from routers.bill_settlements import router as bill_settlements_router
from rejected_rule import counting, counts
from payment_rejects import REJECTED_ALLOCATION

router = APIRouter(prefix="/api/supplier-settlements", tags=["Supplier settlement"])
router.include_router(bill_settlements_router)


class AllocationChange(BaseModel):
    allocations: list[PaymentAllocation] = Field(max_length=100)
    reason: str = Field(min_length=3, max_length=500)


@router.put("/payments/{payment_id}/allocations")
async def change_allocations(payment_id: str, request: AllocationChange,
                             user: dict = Depends(require_permission("payment_edit"))):
    before = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Payment not found")
    assert_site_access(user, before["site_id"])
    if before.get("source_module") or before.get("reversal_id") or before.get("amount", 0) <= 0:
        raise HTTPException(409, "Only active manual supplier payments can be allocated here")
    if not counts(before):
        raise HTTPException(409, REJECTED_ALLOCATION)
    from payment_tds import kind_of, ONLY_TDS
    if kind_of(before) == ONLY_TDS and request.allocations:
        raise HTTPException(409, "Only Individual TDS cannot be linked to a bill, salary slip or loan")
    if before.get("payment_purpose") in ("advance", "deposit") and request.allocations:
        raise HTTPException(409, "Advance / Jama kisi bill se nahi judta")   # Phase 2.1: same rule as the payment form
    allocations = await resolve_allocations(user, before, request.allocations, exclude_id=payment_id)
    changes = {"allocations": allocations, "bill_references": [a["bill_id"] for a in allocations],
               "checked_status": "unchecked", "updated_by": user["id"],
               "updated_at": datetime.now(timezone.utc).isoformat(), "correction_reason": request.reason}
    await db.payments.update_one({"id": payment_id, "company_id": user["company_id"]},
        {"$set": changes, "$unset": {"checked_by": "", "checked_at": "", "first_opened_at": "", "opened_by": ""}})
    await create_audit_log(user["company_id"], "payment", payment_id, "allocate", user["id"], user["name"],
                           before, {**before, **changes})
    return {"message": "Allocation updated; payment needs rechecking", "allocations": allocations,
            "unallocated_amount": money(before["amount"] - sum(a["amount"] for a in allocations))}


@router.get("/{party_id}")
async def supplier_position(party_id: str, site_id: str | None = None, as_of: str | None = None,
                            limit: int = Query(50, ge=1, le=100), after_date: str | None = None,
                            after_id: str | None = None,
                            user: dict = Depends(require_permission("ledger_view"))):
    validate_period(None, as_of)
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]},
                                    {"_id": 0, "id": 1, "name": 1, "assigned_site_id": 1, "opening_balance": 1, "opening_balance_type": 1, "opening_balance_date": 1, "opening_events": 1, "source_opening_balance_id": 1})
    if not party:
        raise HTTPException(404, "Supplier not found")
    scope = {"company_id": user["company_id"], "party_id": party_id, **site_scope(user, site_id)}
    from opening_adapters import supplier_openings
    opening_documents = await supplier_openings(user, site_id, as_of, [party_id])
    bill_query = {**scope, **external_bill_query()}
    pay_query = dict(scope)
    if as_of:
        bill_query["bill_date"] = {"$lte": as_of}
        pay_query["payment_date"] = {"$lte": as_of}
    total_bills = await db.bills.aggregate([{"$match": bill_query}, {"$group": {"_id": None,
        "amount": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
        "withheld": {"$sum": {"$ifNull": ["$withholding_amount", 0]}},
        "retained": {"$sum": {"$ifNull": ["$retention_amount", 0]}},
        "unchecked": {"$sum": {"$cond": [{"$eq": ["$checked_status", "checked"]}, 0, 1]}}}}]).to_list(1)
    pay_pipeline = [{"$match": counting(pay_query)}]
    active = {"$not": ["$reversal_id"]}
    if as_of:
        pay_pipeline += [{"$lookup": {"from": "payments", "let": {"reversal": "$reversal_id"}, "pipeline": [
            {"$match": {"company_id": user["company_id"], "$expr": {"$eq": ["$id", "$$reversal"]}}},
            {"$project": {"_id": 0, "payment_date": 1}}, {"$limit": 1}], "as": "_reversal"}}]
        active = unreversed_at(as_of)
    total_paid = await db.payments.aggregate(pay_pipeline + [{"$group": {"_id": None,
        "amount": {"$sum": "$amount"}, "unchecked": {"$sum": {"$cond": [{"$eq": ["$checked_status", "checked"]}, 0, 1]}},
        "allocated": {"$sum": {"$cond": [{"$and": [{"$gt": ["$amount", 0]}, active]},
            {"$sum": {"$map": {"input": {"$ifNull": ["$allocations", []]}, "as": "a", "in": {
                "$cond": [{"$lte": ["$$a.allocation_date", as_of or "9999-12-31"]}, "$$a.amount", 0]}}}}, 0]}}}}]).to_list(1)
    query = dict(bill_query)
    if bool(after_date) != bool(after_id):
        raise HTTPException(400, "Both cursor fields are required")
    if after_date:
        validate_period(None, after_date)
        query["$or"] = [{"bill_date": {"$gt": after_date}}, {"bill_date": after_date, "id": {"$gt": after_id}}]
    bills = await db.bills.find(query, {"_id": 0, "id": 1, "bill_no": 1, "bill_date": 1, "site_id": 1,
        "grand_total": 1, "total_amount": 1, "source_challan_id": 1, "checked_status": 1,
        "retention_amount": 1, "withholding_amount": 1, "settlement_contract_version": 1}).sort([
            ("bill_date", 1), ("id", 1)]).limit(limit + 1).to_list(limit + 1)
    opening_page = [row for row in opening_documents if not after_date or (row["bill_date"], row["id"]) > (after_date, after_id)]
    bills = sorted(bills + opening_page, key=lambda row: (row["bill_date"], row["id"]))
    has_more, bills = len(bills) > limit, bills[:limit]
    balances = await positions(user["company_id"], bills, as_of)
    for bill in bills:
        bill.update(balances[bill["id"]])
    selected = scope.get("site_id", {}).get("$in", [])
    from party_ledger_rows import master_opening_rows
    opening_rows, carry, warnings = master_opening_rows(party, selected)
    declared = money(carry + sum(row["debit"] - row["credit"] for row in opening_rows if not as_of or row["date"] <= as_of))
    opening = money(declared + sum(row["grand_total"] for row in opening_documents))
    party = {"id": party["id"], "name": party["name"], "opening_balance": abs(declared), "opening_balance_type": "dr" if declared < 0 else "cr"}
    invoiced, paid = money(total_bills[0]["amount"] if total_bills else 0), money(total_paid[0]["amount"] if total_paid else 0)
    allocated = money(total_paid[0]["allocated"] if total_paid else 0)
    withheld = money((total_bills[0].get("withheld", 0) if total_bills else 0) + sum(row["withholding_amount"] for row in opening_documents))
    return {"party": party, "bills": bills, "has_more": has_more,
            "next_cursor": {"after_date": bills[-1]["bill_date"], "after_id": bills[-1]["id"]} if has_more else None,
            "summary": {"opening": opening, "invoiced": invoiced, "paid": paid,
                        "allocated": allocated, "unallocated": money(paid - allocated),
                        "withheld": withheld, "net_due": money(opening + invoiced - withheld - paid),
                        "unchecked_documents": sum(r.get("unchecked", 0) for r in total_bills + total_paid) + sum(row.get("checked_status") != "checked" for row in opening_documents)},
            "missing_history": warnings,
            "inclusion_policy": "Posted checked and unchecked entries; unchecked values are provisional. Opening positions are not new invoices or costs. Internal transfers excluded."}
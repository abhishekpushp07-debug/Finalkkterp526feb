"""Transactions router: Challans, Bills, Payments, Expenses, Govt Receipts, Checking, Ledgers"""
from profit_rules import GOVT_INCOME_EXPR, GOVT_COST_EXPR
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
import asyncio
import uuid

from deps import db, raw_db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log, update_stock
from feature_flags import flag_enabled
from materialization import on_bill_create, on_challan_create, on_payment_create, on_expense_create, on_receipt_create
from routers.site_lifecycle import guard_site_active
from transaction_validation import NonNegativeAmounts, charge_gst, validate_invoice
from transaction_queries import transaction_page, site_scope, assert_site_access
from rejected_rule import counting
from stock_receipts import sync_stock_receipt, apply_receipt_change
from stock_units import unit_table, stock_line
from item_identity import reject_service_items, service_item_ids, assert_party_items


def kept_items(before, request):
    """Items an old entry already carries for the same party: an edit may keep them; only newly added items are checked."""
    return [line.get("item_id") for line in before.get("line_items", [])] if before.get("party_id") == request.party_id else []
from payment_reversals import PaymentReversalRequest, reverse_payment
from deposit_refunds import DepositRefundRequest
from materialized_changes import on_source_change
from conversion_models import ChallanConversionRequest
from ledger_periods import validate_period
from supplier_settlement import PaymentAllocation, resolve_allocations, guard_allocated_bill_edit, external_bill_query
from material_movements import validate_stages
from access_control.service import _none
from challan_numbers import BillChallanRef, prepare_challan, prepare_bill_refs, attach_bill_refs, search_filter


async def _empty():
    return []
import party_banks
from corrections import correction_reason, protect_invoiced_receipt, protect_linked_invoice, protect_used_receipt
from usage_register import usage_bill
from receipt_models import GovtReceiptRequest, GovtReceiptEdit, ReceiptResult

router = APIRouter(prefix="/api", tags=["Transactions"])


async def services_keep_no_stock(company_id, lines):
    """A bill line of a service item is a cost only: it never posts stock, whatever the screen sent."""
    services = await service_item_ids(company_id, [line.item_id for line in lines])
    for line in lines:
        if line.item_id in services:
            line.track_inventory = False

# ── Request Models ──

class ChallanLineRequest(NonNegativeAmounts):
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    quantity: float = 0.0
    rate: float = 0.0
    amount: float = 0.0
    wp_stage_id: Optional[str] = None
    remarks: Optional[str] = None

class ChallanRequest(NonNegativeAmounts):
    challan_date: str
    site_id: str
    party_id: Optional[str] = None
    party_type: str = "supplier"
    vehicle_no: Optional[str] = None
    company_challan_no: Optional[str] = None  # number on the supplier's paper challan
    confirm_duplicate: bool = False  # operator saw the same-number warning and saves anyway
    line_items: List[ChallanLineRequest] = []
    discount_type: str = "flat"  # flat or percent
    discount_value: float = 0.0
    discount_amount: float = 0.0
    transport_charge: float = 0.0
    labour_charge: float = 0.0
    other_charge: float = 0.0
    gst_percent: float = 0.0  # on material after discount
    transport_gst_percent: float = 0.0  # optional GST on each charge; 0 = none
    labour_gst_percent: float = 0.0
    other_gst_percent: float = 0.0
    gst_amount: float = 0.0
    grand_total: float = 0.0
    remarks: Optional[str] = None
    is_audit: Optional[bool] = None  # B2: audit/non-audit. Default: True if GST entered

class BillLineRequest(NonNegativeAmounts):
    item_id: Optional[str] = None
    track_inventory: Optional[bool] = None
    item_name: str
    description: Optional[str] = None
    unit: str = "nos"
    quantity: float = 0.0
    rate: float = 0.0
    amount: float = 0.0
    tax_percent: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    wp_stage_id: Optional[str] = None

class BillRequest(NonNegativeAmounts):
    bill_date: str
    bill_type: str
    site_id: str
    party_id: str
    party_type: str
    source_challan_id: Optional[str] = None
    adjustment_of_bill_id: Optional[str] = None
    challan_refs: List[BillChallanRef] = Field(default=[], max_length=200)
    confirm_challan_warnings: bool = False
    line_items: List[BillLineRequest] = []
    subtotal: float = 0.0
    discount_type: str = "flat"
    discount_value: float = 0.0
    discount_amount: float = 0.0
    transport_charge: float = 0.0
    labour_charge: float = 0.0
    other_charge: float = 0.0
    gst_percent: float = 0.0  # on material after discount
    transport_gst_percent: float = 0.0  # optional GST on each charge; 0 = none
    labour_gst_percent: float = 0.0
    other_gst_percent: float = 0.0
    gst_amount: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    grand_total: float = 0.0
    due_date: Optional[str] = None
    retention_amount: float = 0.0
    withholding_amount: float = 0.0
    remarks: Optional[str] = None
    supplier_invoice_no: Optional[str] = Field(None, max_length=40)  # optional: the supplier's own invoice number, for the CA's GST register
    is_audit: Optional[bool] = None  # B2: audit/non-audit. Default: True if GST entered
    party_bank_account_id: Optional[str] = None      # optional: the party's account this bill should be paid into
    pay_from_bank_account_id: Optional[str] = None   # optional: the company account it should be paid from

def supplier_invoice_no(request, before=None):
    """The supplier's own invoice number; a save that does not send it keeps what the bill already has."""
    if before is not None and "supplier_invoice_no" not in request.model_fields_set:
        return before.get("supplier_invoice_no")
    return " ".join((request.supplier_invoice_no or "").split()) or None


class PaymentRequest(NonNegativeAmounts):
    payment_date: str
    payment_type: str
    site_id: str
    party_id: str
    party_type: str
    bank_account_id: Optional[str] = None
    is_cash: bool = False
    amount: float = Field(gt=0, allow_inf_nan=False)
    reference_no: Optional[str] = None
    bill_references: List[str] = []
    allocations: Optional[List[PaymentAllocation]] = None
    remarks: Optional[str] = None
    party_bank_account_id: Optional[str] = None   # optional: the party's account the money went into
    # Cross-module linking (same authority)
    source_loan_id: Optional[str] = None          # Link payment to a loan
    source_salary_slip_id: Optional[str] = None   # Link payment to a salary slip
    loan_allocation_principal: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    loan_allocation_interest: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    payment_kind: Optional[str] = None            # payment | payment_tds | tds_only (payment_tds.py); not sent = Payment
    tds_amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    tds_challan_no: Optional[str] = Field(default=None, max_length=60)
    sc_deal_id: Optional[str] = None              # C5: the contractor's deal this payment counts in (ledger only; empty = Common)
    payment_purpose: Optional[str] = None         # Phase 2.1: payment | advance | deposit (Jama, wapas milega); payment_purpose.py
    deposit_kind: Optional[str] = None            # Jama: security | emd | rent_deposit | other

class ExpenseRequest(NonNegativeAmounts):
    equipment_id: Optional[str] = None
    expense_date: str
    site_id: str
    category: str = ""
    description: str = ""
    party_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    amount: float = Field(gt=0, allow_inf_nan=False)
    remarks: Optional[str] = None
    # Daily Kharch (owner rule 2026-11-22): paid only from a staff / site wallet, naam typed, category from the Kharch master.
    wallet_id: Optional[str] = None
    paid_to: Optional[str] = None
    kharch_category_id: Optional[str] = None

class OpenEntryRequest(BaseModel):
    page_session_id: Optional[str] = None

class CheckRequest(BaseModel):
    checked_status: str
    comment: Optional[str] = None
    checkbox_confirmed: bool = False
    request_id: Optional[str] = None

# ═══ CHALLANS ═══

@router.get("/challans")
async def get_challans(site_id: Optional[str] = None, party_id: Optional[str] = None, status: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50,
                       cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
                       include_total: bool = True, search: Optional[str] = None,
                       user: dict = Depends(require_permission("challan_view"))):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if search and search.strip(): query.update(await search_filter("challans", user["company_id"], search))
    if party_id: query["party_id"] = party_id
    if status: query["status"] = status
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["challan_date"] = {"$gte": from_date}
    if to_date: query.setdefault("challan_date", {})["$lte"] = to_date
    challans, meta = await transaction_page(db.challans, query, "challan_date", page, limit, cursor_date, cursor_id, include_total)
    site_ids_set = {c.get("site_id") for c in challans if c.get("site_id")}
    party_ids_set = {c.get("party_id") for c in challans if c.get("party_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(party_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if party_ids_set else {}
    for challan in challans:
        challan["site_name"] = site_map.get(challan.get("site_id"))
        if challan.get("party_id"): challan["party_name"] = party_map.get(challan["party_id"])
    return {"challans": challans, **meta}

@router.get("/challans/{challan_id}")
async def get_challan(challan_id: str, user: dict = Depends(require_permission("challan_view"))):
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan: raise HTTPException(status_code=404, detail="Challan not found")
    assert_site_access(user, challan["site_id"])
    site = await db.sites.find_one({"id": challan["site_id"], "company_id": user["company_id"]}, {"_id": 0})
    challan["site_name"] = site["name"] if site else None
    challan["project_name"] = None
    if site:
        project = await db.projects.find_one({"id": site["project_id"], "company_id": user["company_id"]}, {"_id": 0})
        challan["project_name"] = project["name"] if project else None
    if challan.get("party_id"):
        party = await db.parties.find_one({"id": challan["party_id"], "company_id": user["company_id"]}, {"_id": 0})
        challan["party_name"] = party["name"] if party else None
    return {"challan": challan}

def supplier_only(party_type):
    """Phase 2.2 (owner 2026-12-07): challan sirf Supplier ka; contractor and other types use their own forms."""
    if party_type != "supplier" and flag_enabled("CHALLAN_SUPPLIER_ONLY_V27"):
        raise HTTPException(409, "Challan sirf Supplier ka banta hai. Contractor / doosre types ka kaam unke apne form mein likhiye (jaise Labour Register).")


@router.post("/challans")
async def create_challan(request: ChallanRequest, user: dict = Depends(require_permission("challan_create"))):
    validate_invoice(request)
    supplier_only(request.party_type)
    await reject_service_items(user["company_id"], [line.item_id for line in request.line_items])
    await validate_stages(user, request.site_id, [line.model_dump() for line in request.line_items])
    assert_site_access(user, request.site_id)
    # FIX D001, D050: Validate party_type against party_types collection
    check_types = flag_enabled("FF_VALIDATE_TXN_TYPES_V1")
    # Independent master lookups: one concurrent round trip; errors are still raised in the original order.
    pt_valid, party_check, site = await asyncio.gather(
        db.party_types.find_one({"company_id": user["company_id"], "code": request.party_type, "is_active": True}, {"_id": 0, "id": 1}) if check_types else _none(),
        db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0, "party_type": 1}) if request.party_id else _none(),
        db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0}))
    if check_types:
        if not pt_valid:
            raise HTTPException(400, f"Invalid party_type: '{request.party_type}'")
        if request.party_id:
            if party_check and party_check.get("party_type") != request.party_type:
                raise HTTPException(400, f"Party type mismatch: party is '{party_check['party_type']}', request says '{request.party_type}'")
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    if request.party_id and not party_check:
        raise HTTPException(status_code=404, detail="Party not found")
    await assert_party_items(user["company_id"], request.party_id, [line.item_id for line in request.line_items])
    if not user.get("is_admin") and not user.get("is_owner"):
        if user.get("assigned_site_ids") and request.site_id not in user["assigned_site_ids"]:
            raise HTTPException(status_code=403, detail="You don't have access to this site")
    # FIX E004-E007: Challan line item validation
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1") and request.line_items:
        for idx, line in enumerate(request.line_items):
            if not line.item_name or not line.item_name.strip():
                raise HTTPException(400, f"Challan line {idx+1}: item_name required")
            if line.quantity < 0: raise HTTPException(400, f"Challan line {idx+1}: quantity cannot be negative")
            if line.rate < 0: raise HTTPException(400, f"Challan line {idx+1}: rate cannot be negative")
    # FIX C008: Soft-check line item references against items master
    line_warnings = []
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.line_items:
        for idx, line in enumerate(request.line_items):
            if line.item_id:
                item_exists = await db.items.find_one({"id": line.item_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
                if not item_exists:
                    line_warnings.append(f"Line {idx+1}: item_id '{line.item_id}' not found in items master")
    # FIX E010-E015: Prevent negative charges
    if request.discount_amount < 0: raise HTTPException(400, "discount_amount cannot be negative")
    if request.transport_charge < 0: raise HTTPException(400, "transport_charge cannot be negative")
    if request.labour_charge < 0: raise HTTPException(400, "labour_charge cannot be negative")
    if request.other_charge < 0: raise HTTPException(400, "other_charge cannot be negative")
    # FIX E024: Validate discount_amount matches discount_type + discount_value
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1") and request.discount_type and request.discount_value:
        from validators import validate_discount
        line_total = sum(round(line.quantity * line.rate, 2) for line in request.line_items) if request.line_items else 0
        validate_discount(request.discount_type, request.discount_value, request.discount_amount, line_total)
    # FIX E046: Validate challan line item amount = qty * rate
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1") and request.line_items:
        for idx, line in enumerate(request.line_items):
            expected_amt = round(line.quantity * line.rate, 2)
            if hasattr(line, 'amount') and line.amount and abs(line.amount - expected_amt) > 1.0:
                raise HTTPException(400, f"Challan line {idx+1}: amount mismatch. Expected {expected_amt}, got {line.amount}")
    await prepare_challan(request, user["company_id"])
    challan_no = await get_next_number(user["company_id"], "challan", "CH")
    total_amount = sum(line.amount for line in request.line_items)
    # FIX E043: Use 'is not None' for grand_total
    grand_total = request.grand_total
    challan = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "challan_no": challan_no, "company_challan_no": request.company_challan_no, "challan_date": request.challan_date, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "vehicle_no": request.vehicle_no, "line_items": [line.model_dump() for line in request.line_items], "total_amount": total_amount, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, **charge_gst(request), "gst_amount": request.gst_amount, "grand_total": grand_total, "remarks": request.remarks, "attachments": [], "status": "submitted", "checked_status": "unchecked", "is_audit": request.is_audit if request.is_audit is not None else (request.gst_percent > 0 or request.gst_amount > 0), "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.challans.insert_one(challan)
    resp = {"message": "Challan created", "id": challan["id"], "challan_no": challan_no}
    if line_warnings:
        resp["warnings"] = line_warnings
    # Update inventory: Challan = material received at site → increase stock
    for line in request.line_items:
        if line.item_name and line.quantity > 0:
            await update_stock(
                user["company_id"], request.site_id,
                line.item_id or "", line.item_name, line.unit,
                line.quantity, line.rate, line.wp_stage_id
            )
    # Create stock transaction record for traceability (with stage tagging)
    if request.line_items:
        unit_tbl = await unit_table(user["company_id"])
        stock_txn = {
            "id": str(uuid.uuid4()), "company_id": user["company_id"],
            "txn_no": challan_no, "txn_type": "grn_receive",
            "txn_date": request.challan_date, "site_id": request.site_id,
            "project_id": site.get("project_id"), "party_id": request.party_id,
            "source_challan_id": challan["id"],
            "items": [stock_line(unit_tbl, {"item_id": li.item_id or "", "item_name": li.item_name, "unit": li.unit, "quantity": li.quantity, "rate": li.rate, "amount": li.amount, "wp_stage_id": li.wp_stage_id}) for li in request.line_items if li.quantity > 0],
            "total_amount": total_amount, "remarks": f"Auto from Challan {challan_no}",
            "checked_status": "unchecked", "created_by": user["id"],
            "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.stock_transactions.insert_one(stock_txn)
    await create_audit_log(user["company_id"], "challan", challan["id"], "create", user["id"], user["name"], after_data=challan)
    # Materialization: increment daily_summary (non-blocking — never fails main flow)
    await on_challan_create(user["company_id"], challan["site_id"], challan["challan_date"], challan.get("grand_total", 0))
    resp_final = {"message": "Challan created", "challan": serialize_doc(challan)}
    if line_warnings:
        resp_final["warnings"] = line_warnings
    return resp_final

@router.put("/challans/{challan_id}")
async def update_challan(challan_id: str, request: ChallanRequest, user: dict = Depends(require_permission("challan_edit"))):
    validate_invoice(request)
    await reject_service_items(user["company_id"], [line.item_id for line in request.line_items])
    await validate_stages(user, request.site_id, [line.model_dump() for line in request.line_items])
    before = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Challan not found")
    if request.party_type != before.get("party_type"):
        supplier_only(request.party_type)   # an older challan of another type may be corrected, never moved to a non-supplier
    assert_site_access(user, before["site_id"])
    assert_site_access(user, request.site_id)
    await assert_party_items(user["company_id"], request.party_id, [line.item_id for line in request.line_items], kept_items(before, request))
    reason = correction_reason(before, request)
    protect_invoiced_receipt(before)
    await protect_used_receipt(before, request)
    await prepare_challan(request, user["company_id"], before)
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    total_amount = sum(line.amount for line in request.line_items)
    update_data = {"company_challan_no": request.company_challan_no, "challan_date": request.challan_date, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "vehicle_no": request.vehicle_no, "line_items": [line.model_dump() for line in request.line_items], "total_amount": total_amount, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, **charge_gst(request), "gst_amount": request.gst_amount, "grand_total": request.grand_total or total_amount, "remarks": request.remarks, "is_audit": request.is_audit if request.is_audit is not None else (request.gst_percent > 0 or request.gst_amount > 0), "status": "office_edited", "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    update_data["grand_total"] = request.grand_total
    update_data["correction_reason"] = reason
    await apply_receipt_change(user["company_id"], before, {**before, **update_data})
    await db.challans.update_one({"id": challan_id}, {"$set": update_data})
    # Edit resets checking — operator must re-verify the corrected challan
    await db.challans.update_one({"id": challan_id}, {"$set": {"checked_status": "unchecked"}, "$unset": {"first_opened_at": "", "opened_by": "", "checked_by": "", "checked_at": ""}})
    await sync_stock_receipt(user["company_id"], "challan", challan_id, {**before, **update_data}, user["id"])
    await create_audit_log(user["company_id"], "challan", challan_id, "update", user["id"], user["name"], before, {**before, **update_data})
    await on_source_change(user["company_id"], "challans", before, {**before, **update_data, "checked_status": "unchecked"})
    return {"message": "Challan updated"}

@router.post("/challans/{challan_id}/approve")
async def approve_challan(challan_id: str, user: dict = Depends(require_permission("challan_approve"))):
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan: raise HTTPException(status_code=404, detail="Challan not found")
    assert_site_access(user, challan["site_id"])
    if challan["status"] == "converted": raise HTTPException(status_code=400, detail="Challan already converted")
    await db.challans.update_one({"id": challan_id}, {"$set": {"status": "approved", "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": "Challan approved for billing"}

@router.post("/challans/{challan_id}/convert-to-bill")
async def convert_challan_to_bill(challan_id: str, request: Optional[ChallanConversionRequest] = None,
                                  user: dict = Depends(require_permission("challan_convert"))):
    from receipt_invoicing import invoice_challan
    return await invoice_challan(challan_id, request, user)


async def _retired_full_challan_conversion(challan_id, request, user):
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan: raise HTTPException(status_code=404, detail="Challan not found")
    assert_site_access(user, challan["site_id"])
    if challan["status"] == "converted": raise HTTPException(status_code=400, detail="Challan already converted")
    if not challan.get("party_id"): raise HTTPException(status_code=400, detail="Party is required for conversion")
    if not challan.get("line_items") or len(challan["line_items"]) == 0: raise HTTPException(status_code=400, detail="At least one line item is required")
    bill_no = await get_next_number(user["company_id"], "bill", "BILL")
    bill_lines = []
    subtotal = 0
    for line in challan["line_items"]:
        bl = {"item_id": line.get("item_id"), "item_name": line["item_name"], "unit": line.get("unit", "nos"), "quantity": line.get("quantity", 0), "rate": line.get("rate", 0), "amount": line.get("amount", 0), "tax_percent": 0, "tax_amount": 0, "total_amount": line.get("amount", 0), "wp_stage_id": line.get("wp_stage_id")}
        bill_lines.append(bl)
        subtotal += bl["amount"]
    # FIX D006: Dynamic bill_type mapping instead of hardcoded map
    party_type = challan.get("party_type", "supplier")
    bill_type_doc = await db.bill_types.find_one(
        {"company_id": user["company_id"], "party_type_code": party_type, "is_active": True},
        {"_id": 0, "code": 1}
    )
    if bill_type_doc:
        bill_type = bill_type_doc["code"]
    else:
        # Fallback to convention: {party_type}_bill
        bill_type = f"{party_type}_bill"
    # If challan was already checked, auto-check the bill
    bill_checked_status = "unchecked"
    bill_extra = {}
    if challan.get("checked_status") == "checked":
        bill_checked_status = "checked"
        bill_extra = {"checked_by": challan.get("checked_by"), "checked_at": challan.get("checked_at"), "checker_comment": "Auto-checked: converted from verified challan"}
    bill = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "bill_no": bill_no, "bill_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "bill_type": bill_type, "site_id": challan["site_id"], "project_id": challan["project_id"], "party_id": challan["party_id"], "party_type": challan.get("party_type", "supplier"), "source_challan_id": challan_id, "line_items": bill_lines, "subtotal": subtotal, "discount_type": challan.get("discount_type", "flat"), "discount_value": challan.get("discount_value", 0), "discount_amount": challan.get("discount_amount", 0), "transport_charge": challan.get("transport_charge", 0), "labour_charge": challan.get("labour_charge", 0), "other_charge": challan.get("other_charge", 0), "gst_percent": challan.get("gst_percent", 0), "gst_amount": challan.get("gst_amount", 0), "tax_amount": challan.get("gst_amount", 0), "total_amount": subtotal, "grand_total": challan.get("grand_total", subtotal), "is_audit": challan.get("is_audit", challan.get("gst_percent", 0) > 0 or challan.get("gst_amount", 0) > 0), "remarks": f"Converted from Challan {challan['challan_no']}", "attachments": challan.get("attachments", []), "checked_status": bill_checked_status, **bill_extra, "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    # Omitted body retains the legacy today-date contract for existing clients.
    # Explicit financial dates drive bill lists, ledgers and daily summaries;
    # the physical receipt stays dated to the original challan (no new stock).
    if request:
        bill["bill_date"] = request.bill_date
    if request and request.due_date:
        bill["due_date"] = request.due_date
    elif flag_enabled("FF_BILL_DUE_DATE_V1"):
        bill["due_date"] = bill["bill_date"]
    await db.bills.insert_one(dict(bill))
    await db.challans.update_one({"id": challan_id, "company_id": user["company_id"]}, {"$set": {"status": "converted", "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "bill", bill["id"], "create", user["id"], user["name"], after_data=bill)
    await on_source_change(user["company_id"], "bills", None, bill)
    return {"message": "Challan converted to bill", "bill": serialize_doc(bill)}

# ═══ BILLS ═══

@router.get("/bills")
async def get_bills(site_id: Optional[str] = None, party_id: Optional[str] = None, bill_type: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50,
                    # Cursor pagination (Fix 5): pass last_date + last_id from previous page → skips skip() entirely
                    cursor_date: Optional[str] = None,   # last bill_date from previous page
                    cursor_id:   Optional[str] = None,   # last _id from previous page
                    include_total: bool = True, include_internal: bool = False, search: Optional[str] = None,
                    user: dict = Depends(require_permission("bill_view"))):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if search and search.strip(): query.update(await search_filter("bills", user["company_id"], search))
    if party_id: query["party_id"] = party_id
    if bill_type: query["bill_type"] = bill_type
    if not include_internal and bill_type != "site_transfer_bill":
        query.update(external_bill_query(with_rejected=True))
        if bill_type: query["bill_type"] = bill_type
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["bill_date"] = {"$gte": from_date}
    if to_date: query.setdefault("bill_date", {})["$lte"] = to_date

    bills, meta = await transaction_page(db.bills, query, "bill_date", page, limit, cursor_date, cursor_id, include_total)
    # Bulk prefetch sites + parties (eliminates N+1)
    site_ids_set = {b.get("site_id") for b in bills if b.get("site_id")}
    party_ids_set = {b.get("party_id") for b in bills if b.get("party_id")}
    sites_rows, party_rows = await asyncio.gather(
        db.sites.find({"id": {"$in": list(site_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(500) if site_ids_set else _empty(),
        db.parties.find({"id": {"$in": list(party_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(None) if party_ids_set else _empty())
    site_map = {s["id"]: s["name"] for s in sites_rows}
    party_map = {p["id"]: p["name"] for p in party_rows}
    for bill in bills:
        bill["site_name"] = site_map.get(bill.get("site_id"))
        bill["party_name"] = party_map.get(bill.get("party_id"))
    await attach_bill_refs(user["company_id"], bills)
    return {"bills": bills, **meta}

@router.get("/bills/{bill_id}")
async def get_bill(bill_id: str, user: dict = Depends(require_permission("bill_view"))):
    bill = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"]}, {"_id": 0})
    if not bill: raise HTTPException(status_code=404, detail="Bill not found")
    assert_site_access(user, bill["site_id"])
    site = await db.sites.find_one({"id": bill["site_id"], "company_id": user["company_id"]}, {"_id": 0})
    bill["site_name"] = site["name"] if site else None
    party = await db.parties.find_one({"id": bill["party_id"], "company_id": user["company_id"]}, {"_id": 0})
    bill["party_name"] = party["name"] if party else None
    if bill.get("source_challan_id"):
        challan = await db.challans.find_one({"id": bill["source_challan_id"], "company_id": user["company_id"]}, {"_id": 0})
        bill["source_challan_no"] = challan["challan_no"] if challan else None
    await attach_bill_refs(user["company_id"], [bill])
    if bill.get("pay_from_bank_account_id"):
        bank = await db.bank_accounts.find_one({"id": bill["pay_from_bank_account_id"], "company_id": user["company_id"]}, {"_id": 0, "bank_name": 1, "account_no": 1})
        bill["pay_from_bank_name"] = f"{bank.get('bank_name', '')} - {(bank.get('account_no') or '')[-4:]}" if bank else None
    return {"bill": bill}

@router.get("/bills/{bill_id}/source-challan")
async def get_bill_source_challan(bill_id: str, user: dict = Depends(require_permission("bill_view"))):
    """Owner 2026-11-24: whoever may see a bill also sees the challan it was made from (read only), without the Challans right."""
    cid = user["company_id"]
    bill = await db.bills.find_one({"id": bill_id, "company_id": cid}, {"_id": 0, "site_id": 1, "source_challan_id": 1})
    if not bill: raise HTTPException(status_code=404, detail="Bill not found")
    assert_site_access(user, bill["site_id"])
    challan = await db.challans.find_one({"id": bill.get("source_challan_id"), "company_id": cid}, {"_id": 0}) if bill.get("source_challan_id") else None
    if not challan: raise HTTPException(status_code=404, detail="Yeh bill kisi challan se nahi bana")
    site = await db.sites.find_one({"id": challan.get("site_id"), "company_id": cid}, {"_id": 0, "name": 1})
    party = await db.parties.find_one({"id": challan.get("party_id"), "company_id": cid}, {"_id": 0, "name": 1}) if challan.get("party_id") else None
    keep = ("id", "challan_no", "company_challan_no", "vehicle_no", "challan_date", "status", "checked_status", "party_type", "remarks",
            "total_amount", "grand_total", "gst_amount", "transport_charge", "labour_charge", "other_charge", "discount_amount")
    lines = [{k: line.get(k) for k in ("item_name", "quantity", "unit", "rate", "amount")} for line in challan.get("line_items") or []]
    return {"challan": {**{k: challan.get(k) for k in keep}, "site_name": (site or {}).get("name"), "party_name": (party or {}).get("name"),
                        "line_items": lines, "attachment_count": len(challan.get("attachments") or [])}}

@router.post("/bills")
async def create_bill(request: BillRequest, user: dict = Depends(require_permission("bill_create"))):
    from bill_switch import guard_direct_bill
    await guard_direct_bill(user, request)
    await services_keep_no_stock(user["company_id"], request.line_items)
    await validate_stages(user, request.site_id, [line.model_dump() for line in request.line_items])
    if request.adjustment_of_bill_id:
        request.line_items = [line for line in request.line_items if line.quantity != 0]
        if not request.line_items:
            raise HTTPException(400, "An additional receipt adjustment needs a positive quantity")
    validate_invoice(request, is_bill=True)
    if request.source_challan_id:
        raise HTTPException(409, "Use the receipt conversion action to invoice received quantities safely")
    if request.bill_type == "site_transfer_bill":
        raise HTTPException(409, "Internal transfers are not supplier purchase invoices")
    adjustment_parent = None
    if request.adjustment_of_bill_id:
        adjustment_parent = await db.bills.find_one({"id": request.adjustment_of_bill_id, "company_id": user["company_id"], **external_bill_query(with_rejected=True)}, {"_id": 0})
        if adjustment_parent and adjustment_parent.get("checked_status") == "rejected":
            raise HTTPException(409, "Rejected bill ka adjustment nahi banta; pehle bill Edit karke Checking se pass karaiye")
        if not adjustment_parent or adjustment_parent["site_id"] != request.site_id or adjustment_parent["party_id"] != request.party_id:
            raise HTTPException(400, "Adjustment must preserve its source supplier and site")
        if adjustment_parent.get("source") == "fee_entry":
            raise HTTPException(409, "Fee entry ka adjustment nahi banta; Fee Register me 'Edit' se badliye")
        if adjustment_parent.get("source") == "govt_demand":
            raise HTTPException(409, "Govt demand ka adjustment nahi banta; Govt Demand screen me 'Edit' se badliye")
        if adjustment_parent.get("agreement_id"):
            raise HTTPException(409, f"Agreement {adjustment_parent.get('agreement_no') or ''} ke mahine ka adjustment nahi banta; rakam Agreement screen ke 'Edit' se badliye")
        if adjustment_parent.get("register_entry_ids") or adjustment_parent.get("deal_part_id") or adjustment_parent.get("subcontract_bill") or usage_bill(adjustment_parent):
            raise HTTPException(409, "Labour Register se bane bill ka adjustment nahi banta; register entries hi iska aadhaar hain")
        if len((request.correction_reason or "").strip()) < 3:
            raise HTTPException(400, "A linked adjustment needs a correction reason")
        if request.bill_date < adjustment_parent["bill_date"]:
            raise HTTPException(400, "Adjustment cannot precede its source invoice")
        source_ids = {line.get("item_id") for line in adjustment_parent.get("line_items", [])}
        if any(line.item_id not in source_ids for line in request.line_items):
            raise HTTPException(400, "Adjustment material must belong to its source invoice")
        latest = await db.stock_transactions.find_one({"company_id": user["company_id"], "site_id": request.site_id,
            "items.item_id": {"$in": list(source_ids)}}, {"_id": 0, "txn_date": 1}, sort=[("txn_date", -1)])
        if latest and request.bill_date < latest["txn_date"]:
            raise HTTPException(409, "A linked receipt adjustment cannot rewrite dates before subsequent stock movements")
    assert_site_access(user, request.site_id)
    check_types = flag_enabled("FF_VALIDATE_TXN_TYPES_V1")
    # Independent master lookups: one concurrent round trip; errors are still raised in the original order.
    site, party, pt_valid = await asyncio.gather(
        db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0}),
        db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0}),
        db.party_types.find_one({"company_id": user["company_id"], "code": request.party_type, "is_active": True}, {"_id": 0, "id": 1}) if check_types else _none())
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    if not party: raise HTTPException(status_code=404, detail="Party not found")
    if not request.adjustment_of_bill_id:
        await assert_party_items(user["company_id"], request.party_id, [line.item_id for line in request.line_items])
    # FIX D002, D005: Validate party_type and bill_type (flag-gated)
    if check_types:
        if not pt_valid:
            raise HTTPException(400, f"Invalid party_type: '{request.party_type}'")
        # FIX D054: Cross-validate party_type matches actual party
        if party.get("party_type") != request.party_type:
            raise HTTPException(400, f"Party type mismatch: party is '{party.get('party_type')}', request says '{request.party_type}'")
    # FIX E004-E007: Server-side line item validation
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1") and request.line_items:
        for idx, line in enumerate(request.line_items):
            if not line.item_name or not line.item_name.strip():
                raise HTTPException(400, f"Line item {idx+1}: item_name is required")
            if line.quantity < 0:
                raise HTTPException(400, f"Line item {idx+1}: quantity cannot be negative")
            if line.rate < 0:
                raise HTTPException(400, f"Line item {idx+1}: rate cannot be negative")
            # FIX E024: Recompute line amount server-side
            expected_amount = round(line.quantity * line.rate, 2)
            if abs(line.amount - expected_amount) > 0.50:
                raise HTTPException(400, f"Line item {idx+1}: amount ({line.amount}) != qty*rate ({expected_amount})")
    # FIX C009: Soft-check bill line item references against items master
    bill_line_warnings = []
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.line_items:
        for idx, line in enumerate(request.line_items):
            if hasattr(line, 'item_id') and line.item_id:
                item_exists = await db.items.find_one({"id": line.item_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
                if not item_exists:
                    bill_line_warnings.append(f"Line {idx+1}: item_id '{line.item_id}' not found in items master")
    # FIX E010-E015: Prevent negative values on financial fields
    if request.discount_amount < 0: raise HTTPException(400, "discount_amount cannot be negative")
    if request.transport_charge < 0: raise HTTPException(400, "transport_charge cannot be negative")
    if request.labour_charge < 0: raise HTTPException(400, "labour_charge cannot be negative")
    if request.other_charge < 0: raise HTTPException(400, "other_charge cannot be negative")
    if request.gst_amount < 0: raise HTTPException(400, "gst_amount cannot be negative")
    # FIX E005: Validate subtotal = sum of line amounts
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1") and request.subtotal is not None and request.line_items:
        computed_sub = sum(round(line.quantity * line.rate, 2) for line in request.line_items)
        if abs(request.subtotal - computed_sub) > 1.0:
            raise HTTPException(400, f"subtotal mismatch: submitted={request.subtotal}, computed={computed_sub}")
    # FIX E025: Validate discount_amount consistency
    if request.discount_type == "percentage" and request.discount_value and request.subtotal:
        expected_disc = round(request.subtotal * request.discount_value / 100, 2)
        if abs((request.discount_amount or 0) - expected_disc) > 1.0:
            pass  # Warn but don't block — frontend might use different base
    # FIX E026: Validate gst_amount if gst_percent given
    if request.gst_percent and request.gst_percent > 0 and request.subtotal:
        base_for_gst = (request.subtotal or 0) - (request.discount_amount or 0)
        expected_gst = round(base_for_gst * request.gst_percent / 100, 2)
        if abs((request.gst_amount or 0) - expected_gst) > 2.0:
            pass  # Warn but don't block — GST computation may vary
    challan_refs = await prepare_bill_refs(request, user["company_id"])
    bill_no = await get_next_number(user["company_id"], "bill", "BILL")
    # Shared create/edit arithmetic validator includes line tax and paise rounding.
    # FIX E048: Validate retention_amount doesn't exceed grand_total
    if flag_enabled("FF_BILL_RETENTION_AMOUNT_V1") and request.retention_amount > 0:
        effective_grand = request.grand_total if request.grand_total else request.total_amount
        if request.retention_amount > effective_grand:
            raise HTTPException(400, f"retention_amount ({request.retention_amount}) cannot exceed grand_total ({effective_grand})")
    # FIX E049: Validate due_date >= bill_date
    if request.due_date and request.due_date < request.bill_date:
        raise HTTPException(400, "due_date cannot be before bill_date")
    # S-KPI2: due_date auto-fill when flag ON
    due_date = request.due_date
    if flag_enabled("FF_BILL_DUE_DATE_V1") and not due_date:
        due_date = request.bill_date
    # FIX E043: Use 'is not None' for grand_total
    grand_total = request.grand_total if request.grand_total is not None else request.total_amount
    # B2: Determine is_audit — inherit from source challan if converting, else GST-based default
    is_audit = request.is_audit
    if is_audit is None and request.source_challan_id:
        src_challan = await db.challans.find_one({"id": request.source_challan_id, "company_id": user["company_id"]}, {"_id": 0, "is_audit": 1, "gst_percent": 1, "gst_amount": 1})
        if src_challan:
            is_audit = src_challan.get("is_audit", src_challan.get("gst_percent", 0) > 0 or src_challan.get("gst_amount", 0) > 0)
    if is_audit is None:
        is_audit = (request.gst_percent > 0 or request.gst_amount > 0)
    bill = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "bill_no": bill_no, "bill_date": request.bill_date, "bill_type": request.bill_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "source_challan_id": request.source_challan_id, "line_items": [line.model_dump() for line in request.line_items], "subtotal": request.subtotal, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, **charge_gst(request), "gst_amount": request.gst_amount, "tax_amount": request.tax_amount, "total_amount": request.total_amount, "grand_total": grand_total, "due_date": due_date, "remarks": request.remarks, "supplier_invoice_no": supplier_invoice_no(request), "attachments": [], "checked_status": "unchecked", "is_audit": is_audit, "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    # S-KPI2: retention_amount when flag ON
    from bill_settlement_core import invoice_fields
    bill.update(invoice_fields(request))
    bill["document_type"] = "purchase_adjustment" if adjustment_parent else "external_purchase"
    bill["physical_receipt_date"] = request.bill_date
    bill["adjustment_of_bill_id"] = request.adjustment_of_bill_id
    bill["correction_reason"] = request.correction_reason
    bill["challan_refs"] = challan_refs or []
    bill.update(await party_banks.bill_bank_fields(db, user["company_id"], request))
    await db.bills.insert_one(bill)
    # FIX E037: Auto-update item-supplier last_rate
    if flag_enabled("FF_AUTO_UPDATE_LAST_RATE_V1") and request.party_id:
        for line in request.line_items:
            if line.item_id and line.rate > 0:
                await db.item_supplier_mappings.update_one(
                    {"company_id": user["company_id"], "item_id": line.item_id, "supplier_party_id": request.party_id, "status": "active"},
                    {"$set": {"last_rate": round(line.rate, 2), "updated_at": datetime.now(timezone.utc).isoformat()}}
                )
    # Update inventory: Bill without source challan = direct purchase → increase stock
    if not request.source_challan_id and any(line.track_inventory for line in request.line_items):
        for line in request.line_items:
            if line.track_inventory and line.item_name and line.quantity > 0:
                await update_stock(
                    user["company_id"], request.site_id,
                    line.item_id or "", line.item_name, line.unit,
                    line.quantity, line.rate, line.wp_stage_id
                )
        await sync_stock_receipt(user["company_id"], "bill", bill["id"], bill, user["id"])
    await create_audit_log(user["company_id"], "bill", bill["id"], "create", user["id"], user["name"], after_data=bill)
    if adjustment_parent:
        await db.bills.update_one({"id": adjustment_parent["id"], "company_id": user["company_id"]},
            {"$addToSet": {"adjustment_ids": bill["id"]}, "$set": {"checked_status": "unchecked",
                "correction_reason": request.correction_reason, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()},
             "$unset": {"checked_by": "", "checked_at": "", "first_opened_at": "", "opened_by": ""}})
        await create_audit_log(user["company_id"], "bill", adjustment_parent["id"], "linked_adjustment", user["id"], user["name"],
            before_data=adjustment_parent, after_data={"adjustment_id": bill["id"], "reason": request.correction_reason, "effective_date": request.bill_date, "amount": bill["grand_total"]})
    await on_bill_create(user["company_id"], bill["site_id"], bill["bill_date"], bill.get("total_amount",0), bill.get("grand_total",0))
    return {"message": "Bill created", "bill": serialize_doc(bill)}

@router.put("/bills/{bill_id}")
async def update_bill(bill_id: str, request: BillRequest, user: dict = Depends(require_permission("bill_edit"))):
    await services_keep_no_stock(user["company_id"], request.line_items)
    validate_invoice(request, is_bill=True)
    await validate_stages(user, request.site_id, [line.model_dump() for line in request.line_items])
    before = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Bill not found")
    for field in ("retention_amount", "withholding_amount"):
        if field not in request.model_fields_set:
            setattr(request, field, before.get(field, 0))
    assert_site_access(user, before["site_id"])
    assert_site_access(user, request.site_id)
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    from validators import validate_party_exists
    await validate_party_exists(user["company_id"], request.party_id, request.party_type)
    await assert_party_items(user["company_id"], request.party_id, [line.item_id for line in request.line_items], kept_items(before, request))
    if request.due_date and request.due_date < request.bill_date:
        raise HTTPException(400, "due_date cannot be before bill_date")
    if request.retention_amount > request.grand_total:
        raise HTTPException(400, "retention_amount cannot exceed grand_total")
    if request.source_challan_id and request.source_challan_id != before.get("source_challan_id"):
        raise HTTPException(400, "Cannot change a bill's source challan")
    reason = correction_reason(before, request)
    protect_linked_invoice(before, request)
    await protect_used_receipt(before, request)
    await guard_allocated_bill_edit(user, before, request)
    challan_refs = None if before.get("register_entry_ids") or before.get("deal_part_id") or usage_bill(before) else await prepare_bill_refs(request, user["company_id"], before)
    # S-KPI2: due_date auto-fill when flag ON
    due_date = request.due_date
    if flag_enabled("FF_BILL_DUE_DATE_V1") and not due_date:
        due_date = request.bill_date
    update_data = {"bill_date": request.bill_date, "bill_type": request.bill_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "line_items": [line.model_dump() for line in request.line_items], "subtotal": request.subtotal, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, **charge_gst(request), "gst_amount": request.gst_amount, "tax_amount": request.tax_amount, "total_amount": request.total_amount, "grand_total": request.grand_total if request.grand_total is not None else request.total_amount, "due_date": due_date, "remarks": request.remarks, "supplier_invoice_no": supplier_invoice_no(request, before), "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    # S-KPI2: retention_amount when flag ON
    from bill_settlement_core import invoice_fields
    update_data.update(invoice_fields(request))
    if request.is_audit is not None:   # the Audit switch of the bill form; a save that does not send it keeps what the bill has
        update_data["is_audit"] = request.is_audit
    # Net correction only: do not undo already-consumed stock or reverse at average cost.
    update_data["correction_reason"] = reason
    if challan_refs is not None:
        update_data["challan_refs"] = challan_refs
    update_data.update(await party_banks.bill_bank_fields(db, user["company_id"], request, before))
    if not before.get("source_challan_id"):
        await apply_receipt_change(user["company_id"], before, {**before, **update_data})
    await db.bills.update_one({"id": bill_id}, {"$set": update_data})
    if not before.get("source_challan_id"):
        await sync_stock_receipt(user["company_id"], "bill", bill_id, {**before, **update_data}, user["id"])
    # Edit resets checking — operator must re-verify the corrected bill
    await db.bills.update_one({"id": bill_id}, {"$set": {"checked_status": "unchecked"}, "$unset": {"first_opened_at": "", "opened_by": "", "checked_by": "", "checked_at": ""}})
    await create_audit_log(user["company_id"], "bill", bill_id, "update", user["id"], user["name"], before, {**before, **update_data})
    await on_source_change(user["company_id"], "bills", before, {**before, **update_data, "checked_status": "unchecked"})
    return {"message": "Bill updated"}

# ═══ PAYMENTS ═══

@router.get("/payments")
async def get_payments(site_id: Optional[str] = None, party_id: Optional[str] = None, payment_type: Optional[str] = None, bank_account_id: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50,
                       cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
                       include_total: bool = True, payment_kind: Optional[str] = None, payment_purpose: Optional[str] = None,
                       user: dict = Depends(require_permission("payment_view"))):
    from payment_tds import KINDS, PAYMENT
    if payment_kind and payment_kind not in KINDS:
        raise HTTPException(400, "payment_kind must be one of: " + ", ".join(KINDS))
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if payment_kind:   # a plain Payment carries no kind field (old entries never got one)
        query["payment_kind"] = {"$nin": [k for k in KINDS if k != PAYMENT]} if payment_kind == PAYMENT else payment_kind
    if party_id: query["party_id"] = party_id
    if payment_purpose in ("advance", "deposit"):   # Phase 2.1: the Advance / Jama list (a plain payment has no purpose or 'payment')
        query["payment_purpose"] = payment_purpose
    elif payment_purpose:
        raise HTTPException(400, "payment_purpose must be advance or deposit")
    if payment_type: query["payment_type"] = payment_type
    if bank_account_id: query["bank_account_id"] = bank_account_id
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["payment_date"] = {"$gte": from_date}
    if to_date: query.setdefault("payment_date", {})["$lte"] = to_date
    payments, meta = await transaction_page(db.payments, query, "payment_date", page, limit, cursor_date, cursor_id, include_total)
    # Bulk prefetch sites + parties + banks (eliminates N+1)
    site_ids_set = {p.get("site_id") for p in payments if p.get("site_id")}
    party_ids_set = {p.get("party_id") for p in payments if p.get("party_id")}
    bank_ids_set = {p.get("bank_account_id") for p in payments if p.get("bank_account_id")}
    sites_rows, party_rows, bank_rows = await asyncio.gather(
        db.sites.find({"id": {"$in": list(site_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(500) if site_ids_set else _empty(),
        db.parties.find({"id": {"$in": list(party_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(None) if party_ids_set else _empty(),
        db.bank_accounts.find({"id": {"$in": list(bank_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "bank_name": 1, "name": 1}).to_list(100) if bank_ids_set else _empty())
    site_map = {s["id"]: s["name"] for s in sites_rows}
    party_map = {p["id"]: p["name"] for p in party_rows}
    bank_map = {b["id"]: b.get("bank_name", b.get("name", "")) for b in bank_rows}
    for payment in payments:
        payment["site_name"] = site_map.get(payment.get("site_id"))
        payment["party_name"] = party_map.get(payment.get("party_id"))
        if payment.get("bank_account_id"):
            payment["bank_name"] = bank_map.get(payment["bank_account_id"])
    return {"payments": payments, **meta}

@router.get("/payments/{payment_id}")
async def get_payment(payment_id: str, user: dict = Depends(require_permission("payment_view"))):
    payment = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not payment: raise HTTPException(status_code=404, detail="Payment not found")
    assert_site_access(user, payment["site_id"])
    site = await db.sites.find_one({"id": payment["site_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
    payment["site_name"] = site["name"] if site else None
    party = await db.parties.find_one({"id": payment["party_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
    payment["party_name"] = party["name"] if party else None
    if payment.get("bank_account_id"):
        bank = await db.bank_accounts.find_one(
            {"id": payment["bank_account_id"], "company_id": user["company_id"]},
            {"_id": 0, "bank_name": 1, "name": 1})
        payment["bank_name"] = (bank.get("bank_name") or bank.get("name")) if bank else None
    if payment.get("cash_wallet_id"):
        wallet = await db.roznamcha_wallets.find_one({"id": payment["cash_wallet_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
        payment["cash_wallet_name"] = wallet["name"] if wallet else None
    return {"payment": payment}

async def chosen_party_bank(user, request):
    """The party account picked on the payment form, checked before anything is saved."""
    if request.is_cash or not request.party_bank_account_id:
        return None
    party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, party_banks.PARTY_FIELDS)
    return party_banks.snapshot(party or {}, request.party_bank_account_id)


async def keep_party_bank(user, result, party_bank, tds=None):
    """Salary, loan and advance payments are saved by their own workflow; the chosen account (and TDS part) is added to that saved payment."""
    payment = result.get("payment") or {}
    fields = {**({"party_bank": party_bank} if party_bank else {}), **(tds or {})}
    if fields and payment.get("id"):
        await db.payments.update_one({"id": payment["id"], "company_id": user["company_id"]}, {"$set": fields})
        payment.update(fields)
    return result


CASH_NOT_HERE = ("Payment page se cash payment band hai. Cash dena ho to Wallet se (Kharch ka type: Individual, party ke ledger me judta hai) "
                 "ya Daily Kharch se kijiye.")


@router.post("/payments")
async def create_payment(request: PaymentRequest, user: dict = Depends(require_permission("payment_create"))):
    assert_site_access(user, request.site_id)
    if request.is_cash:
        raise HTTPException(409, CASH_NOT_HERE)   # owner rule 2026-11-27: cash goes out only through a wallet or Daily Kharch
    from payment_tds import tds_fields
    tds = tds_fields(request)
    if request.payment_purpose not in (None, "payment") and (request.payment_type == "staff_advance" or request.source_loan_id or request.source_salary_slip_id):
        raise HTTPException(409, "Advance / Jama ka chunaav staff advance, loan ya salary payment par nahi hota")
    if request.payment_type == "staff_advance":
        from financial_access import check
        from staff_advance_models import AdvanceCreate
        from staff_advance_service import create_advance
        from pydantic import ValidationError
        check(user, "advance_create")
        if request.party_type != "staff" or request.allocations or request.bill_references or request.source_loan_id or request.source_salary_slip_id:
            raise HTTPException(409, "Staff advance must identify only its staff party, not another source")
        try:
            advance_request = AdvanceCreate(advance_date=request.payment_date,
                staff_party_id=request.party_id, site_id=request.site_id, amount=request.amount,
                bank_account_id=request.bank_account_id, is_cash=request.is_cash, remarks=request.remarks)
        except ValidationError:
            raise HTTPException(400, "Advance requires a valid date and positive amount with at most two decimal places") from None
        party_bank = await chosen_party_bank(user, request)
        return await keep_party_bank(user, await create_advance(advance_request, user), party_bank)
    if request.source_loan_id or request.source_salary_slip_id:
        from linked_payments import create_linked_payment
        from salary_tds import refuse_second_tds
        await refuse_second_tds(user["company_id"], request.source_salary_slip_id, tds)
        party_bank = await chosen_party_bank(user, request)
        return await keep_party_bank(user, await create_linked_payment(request, user), party_bank, tds)
    if request.payment_type in ("loan_repayment", "staff_salary"):
        raise HTTPException(409, "Select the linked loan or salary slip before saving this payment")
    # FIX E012: Validate payment amount > 0
    if request.amount <= 0:
        raise HTTPException(400, "Payment amount must be greater than 0")
    # FIX D003, D004: Validate payment_type against masters (flag-gated)
    check_types = flag_enabled("FF_VALIDATE_TXN_TYPES_V1")
    check_bank = flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.bank_account_id
    # Independent master lookups: one concurrent round trip; errors are still raised in the original order.
    pt_valid, site, party, bank = await asyncio.gather(
        db.payment_types.find_one({"company_id": user["company_id"], "code": request.payment_type, "is_active": True}, {"_id": 0, "id": 1}) if check_types else _none(),
        db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0}),
        db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0}),
        db.bank_accounts.find_one({"id": request.bank_account_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1}) if check_bank else _none())
    if check_types and not pt_valid:
        raise HTTPException(400, f"Invalid payment_type: '{request.payment_type}'")
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    if not party: raise HTTPException(status_code=404, detail="Party not found")
    from kharcha_live import refuse_plain_lender_payment
    refuse_plain_lender_payment(party.get("party_type"))
    from payment_purpose import purpose_fields
    purpose = purpose_fields(party.get("party_type"), request.payment_purpose, request.deposit_kind, request.payment_kind,
                             bool(request.bill_references or request.allocations))
    # FIX D053: Cross-validate party_type matches actual party
    if flag_enabled("FF_VALIDATE_TXN_TYPES_V1") and request.party_type:
        if party.get("party_type") != request.party_type:
            raise HTTPException(400, f"Party type mismatch: party is '{party.get('party_type')}', request says '{request.party_type}'")
    if not request.is_cash and not request.bank_account_id: raise HTTPException(status_code=400, detail="Bank account is required for non-cash payment")
    # FIX D057: Validate bank account exists
    if check_bank and not bank:
        raise HTTPException(400, f"Invalid bank_account_id: '{request.bank_account_id}'")
    # FIX D058: Validate bill references exist and belong to same party
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.bill_references:
        from validators import validate_bill_references
        await validate_bill_references(user["company_id"], request.party_id, request.bill_references)
    payment_no = await get_next_number(user["company_id"], "payment", "PAY")
    now_ts = datetime.now(timezone.utc).isoformat()
    payment = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "payment_no": payment_no, "payment_date": request.payment_date, "payment_type": request.payment_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "is_audit": not request.is_cash, "amount": request.amount, "reference_no": request.reference_no, "bill_references": request.bill_references, "remarks": request.remarks, "attachments": [], "checked_status": "unchecked", "source_module": None, "source_loan_id": request.source_loan_id, "source_salary_slip_id": request.source_salary_slip_id, "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts}
    if (request.source_loan_id or request.source_salary_slip_id) and (request.allocations or request.bill_references):
        raise HTTPException(409, "Linked loan/salary payments cannot also settle supplier invoices")
    if request.sc_deal_id:
        from sc_deal_ledger import pay_fields
        payment.update(await pay_fields(user, request.site_id, request.party_id, request.sc_deal_id))
    payment["allocations"] = await resolve_allocations(user, payment, request.allocations, request.bill_references)
    payment["bill_references"] = [a["bill_id"] for a in payment["allocations"]]
    payment["party_bank"] = None if request.is_cash else party_banks.snapshot(party, request.party_bank_account_id)
    payment.update(tds)
    payment.update(purpose)
    if await settles_liability(user["company_id"], request.party_type):
        payment["cost_basis"] = "liability_settlement"
    from factory_cash import prepare_cash, commit_cash
    cash_leg = await prepare_cash(user, payment)
    await db.payments.insert_one(payment)
    await commit_cash(user, cash_leg)

    await create_audit_log(user["company_id"], "payment", payment["id"], "create", user["id"], user["name"], after_data=payment)
    await on_payment_create(user["company_id"], payment["site_id"], payment["payment_date"], payment.get("amount",0))
    return {"message": "Payment created", "payment": serialize_doc(payment)}

@router.put("/payments/{payment_id}")
async def update_payment(payment_id: str, request: PaymentRequest, user: dict = Depends(require_permission("payment_edit"))):
    before = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Payment not found")
    if before.get("source_module") == "payment_reversal" or before.get("reversal_id"):
        raise HTTPException(400, "Reversed payments and contra entries are immutable")
    reason = correction_reason(before, request)
    assert_site_access(user, before["site_id"])
    assert_site_access(user, request.site_id)
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    update_data = {"payment_date": request.payment_date, "payment_type": request.payment_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "amount": request.amount, "reference_no": request.reference_no, "bill_references": request.bill_references, "remarks": request.remarks, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    guard_site_active(site)
    if before.get("source_module"):
        raise HTTPException(409, "Correct linked payments through their source workflow")
    if request.is_cash and not before.get("is_cash"):
        raise HTTPException(409, CASH_NOT_HERE)   # an old cash payment may stay cash; a bank payment cannot become cash
    party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, party_banks.PARTY_FIELDS)
    if not party or party.get("party_type") != request.party_type:
        raise HTTPException(400, "Payment supplier/type is invalid")
    if party.get("party_type") == "lender" and before.get("party_id") != request.party_id:
        from kharcha_live import refuse_plain_lender_payment
        refuse_plain_lender_payment("lender")
    if "party_bank_account_id" in request.model_fields_set:
        update_data["party_bank"] = None if request.is_cash else party_banks.snapshot(
            party, request.party_bank_account_id, party_banks.same_party(before, request.party_id).get("party_bank"))
    if request.amount <= 0:
        raise HTTPException(400, "Payment amount must be positive")
    from payment_tds import tds_fields, clear_fields
    tds = tds_fields(request, before)
    update_data.update(tds)
    from payment_purpose import purpose_fields
    sent = request.model_fields_set   # a field not sent (older screen) keeps what the payment had
    update_data.update(purpose_fields(party.get("party_type"), request.payment_purpose if "payment_purpose" in sent else before.get("payment_purpose"),
                                      request.deposit_kind if "deposit_kind" in sent else before.get("deposit_kind"), request.payment_kind or before.get("payment_kind"),
                                      bool(request.bill_references)))
    if before.get("payment_purpose") == "deposit":   # 2.1b: money already back keeps its jama in place
        from deposit_refunds import guard_refunds
        stays = update_data["payment_purpose"] == "deposit" and (request.site_id, request.party_id) == (before.get("site_id"), before.get("party_id"))
        await guard_refunds(user["company_id"], payment_id, request.amount if stays else None)
    clear = clear_fields(before, tds)
    if not request.is_cash:
        if not request.bank_account_id or not await db.bank_accounts.find_one({"id": request.bank_account_id, "company_id": user["company_id"]}, {"_id": 1}):
            raise HTTPException(400, "A valid company bank account is required")
    wanted = request.allocations
    if wanted is None and set(request.bill_references) == set(before.get("bill_references", [])):
        wanted = before.get("allocations")
    update_data["allocations"] = await resolve_allocations(user, update_data, wanted, request.bill_references, payment_id)
    update_data["bill_references"] = [a["bill_id"] for a in update_data["allocations"]]
    update_data["correction_reason"] = reason
    moved = (request.site_id, request.party_id) != (before.get("site_id"), before.get("party_id"))
    if "sc_deal_id" in request.model_fields_set or (before.get("sc_deal_id") and moved):     # C5: a moved payment leaves its old deal
        from sc_deal_ledger import pay_fields
        update_data.update(await pay_fields(user, request.site_id, request.party_id, request.sc_deal_id if "sc_deal_id" in request.model_fields_set else None))
    if await settles_liability(user["company_id"], request.party_type):
        update_data["cost_basis"] = "liability_settlement"
    from factory_cash import resync_cash
    update_data.update(await resync_cash(user, before, {**before, **update_data}))
    await db.payments.update_one({"id": payment_id}, {"$set": update_data, **({"$unset": clear} if clear else {})})
    # Edit resets checking — operator must re-verify the corrected payment
    await db.payments.update_one({"id": payment_id}, {"$set": {"checked_status": "unchecked"}, "$unset": {"first_opened_at": "", "opened_by": "", "checked_by": "", "checked_at": ""}})
    after = {k: v for k, v in {**before, **update_data, "checked_status": "unchecked"}.items() if k not in clear}
    await on_source_change(user["company_id"], "payments", before, after)
    await create_audit_log(user["company_id"], "payment", payment_id, "update", user["id"], user["name"], before, after)
    return {"message": "Payment updated"}


async def settles_liability(company_id, party_type):
    """Payable parties (suppliers, government, bank, custom): cost is the bill, the payment only settles it."""
    from deps import get_payable_party_types, get_party_type_codes
    if party_type in await get_party_type_codes(company_id, "no_bill"):
        return False  # "Bill nahi banta" type: the payment itself is the kharcha (Non-supplier payments)
    return party_type in ("supplier", "labour", "labour_contractor", "subcontractor") or party_type in await get_payable_party_types(company_id)


@router.post("/payments/{payment_id}/reverse")
async def reverse_manual_payment(payment_id: str, request: PaymentReversalRequest, user: dict = Depends(require_permission("payment_edit"))):
    return await reverse_payment(payment_id, request, user)


@router.get("/payments/{payment_id}/deposit-position")
async def get_deposit_position(payment_id: str, user: dict = Depends(require_permission("payment_view"))):
    from deposit_refunds import deposit_position, live_deposit
    return await deposit_position(user["company_id"], await live_deposit(user, payment_id))


@router.post("/payments/{payment_id}/deposit-refund")
async def create_deposit_refund(payment_id: str, request: DepositRefundRequest, user: dict = Depends(require_permission("payment_create"))):
    from deposit_refunds import refund_deposit
    return await refund_deposit(payment_id, request, user)

# ═══ EXPENSES ═══

@router.get("/expenses")
async def get_expenses(site_id: Optional[str] = None, category: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50, cursor_date: Optional[str] = None, cursor_id: Optional[str] = None, include_total: bool = True, user: dict = Depends(require_permission("expense_view"))):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if category: query["category"] = category
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["expense_date"] = {"$gte": from_date}
    if to_date: query.setdefault("expense_date", {})["$lte"] = to_date
    expenses, meta = await transaction_page(db.expenses, query, "expense_date", page, limit, cursor_date, cursor_id, include_total)
    # Bulk prefetch sites (eliminates N+1)
    site_ids_set = {e.get("site_id") for e in expenses if e.get("site_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    for expense in expenses:
        expense["site_name"] = site_map.get(expense.get("site_id"))
    return {"expenses": expenses, **meta}

@router.post("/expenses")
async def create_expense(request: ExpenseRequest, user: dict = Depends(require_permission("expense_create"))):
    assert_site_access(user, request.site_id)
    from equipment_sources import equipment_charge_fields
    from daily_kharch import wallet_kharch_fields
    equipment_fields = await equipment_charge_fields(request, user)
    # FIX E013: Validate expense amount > 0
    if request.amount <= 0:
        raise HTTPException(400, "Expense amount must be greater than 0")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    kharch = await wallet_kharch_fields(user, request)
    expense_no = await get_next_number(user["company_id"], "expense", "EXP")
    now = datetime.now(timezone.utc).isoformat()
    expense = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "expense_no": expense_no, "expense_date": request.expense_date, "site_id": request.site_id, "project_id": site["project_id"], "amount": request.amount, "attachments": [], "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now, **kharch}
    expense.update(equipment_fields)
    from factory_cash import prepare_cash, commit_cash
    cash_leg = await prepare_cash(user, expense, "expenses")
    await db.expenses.insert_one(expense)
    await commit_cash(user, cash_leg)
    await create_audit_log(user["company_id"], "expense", expense["id"], "create", user["id"], user["name"], after_data=expense)
    await on_expense_create(user["company_id"], expense["site_id"], expense["expense_date"], expense.get("amount",0))
    return {"message": "Daily Kharch saved", "expense": serialize_doc(expense)}

@router.get("/expenses/{expense_id}")
async def get_expense(expense_id: str, user: dict = Depends(require_permission("expense_view"))):
    expense = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not expense: raise HTTPException(status_code=404, detail="Expense not found")
    assert_site_access(user, expense["site_id"])
    site = await db.sites.find_one({"id": expense["site_id"], "company_id": user["company_id"]}, {"_id": 0})
    expense["site_name"] = site["name"] if site else None
    if expense.get("party_id"):
        party = await db.parties.find_one({"id": expense["party_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
        expense["party_name"] = party["name"] if party else None
    if expense.get("cash_wallet_id"):
        wallet = await db.roznamcha_wallets.find_one({"id": expense["cash_wallet_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
        expense["cash_wallet_name"] = wallet["name"] if wallet else None
    return {"expense": expense}

@router.put("/expenses/{expense_id}")
async def update_expense(expense_id: str, request: ExpenseRequest, user: dict = Depends(require_permission("expense_edit"))):
    before = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Expense not found")
    assert_site_access(user, before["site_id"])
    assert_site_access(user, request.site_id)
    from equipment_sources import equipment_charge_fields
    from source_corrections import recheck_update
    if before.get("equipment_id") and not request.equipment_id:
        raise HTTPException(409, "A linked equipment charge cannot silently lose its source reference")
    if before.get("wallet_kharch") or before.get("reverses_expense_id"):
        from daily_kharch import kharch_edit
        site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
        if not site: raise HTTPException(status_code=404, detail="Site not found")
        guard_site_active(site)
        update_data = {**await kharch_edit(user, before, request), **await equipment_charge_fields(request, user, previous=before),
                       "site_id": request.site_id, "project_id": site["project_id"], "updated_by": user["id"], "checked_status": "unchecked"}
        await db.expenses.update_one({"id": expense_id, "company_id": user["company_id"]}, recheck_update(update_data))
        if "amount" in update_data:   # a Rejected Daily Kharch fixed in full: its wallet line follows and counts again
            from rejected_cash import fix_kharch
            await fix_kharch(user, before, {**before, **update_data})
        elif request.site_id != before.get("site_id") and before.get("cash_wallet_entry_id"):
            await db.roznamcha_entries.update_one({"company_id": user["company_id"], "id": before["cash_wallet_entry_id"]},
                                                  {"$set": {"source_site_id": request.site_id, "updated_at": datetime.now(timezone.utc).isoformat()}})
        await on_source_change(user["company_id"], "expenses", before, {**before, **update_data})
        await create_audit_log(user["company_id"], "expense", expense_id, "update", user["id"], user["name"], before, {**before, **update_data})
        return {"message": "Daily Kharch updated"}
    if not request.category.strip() or not request.description.strip():
        raise HTTPException(400, "Category aur description zaroori hain")
    if not request.is_cash and not request.bank_account_id:
        raise HTTPException(400, "Bank account is required for non-cash expense")
    equipment_fields = await equipment_charge_fields(request, user, previous=before)
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    update_data = {"expense_date": request.expense_date, "site_id": request.site_id, "project_id": site["project_id"], "category": request.category, "description": request.description, "party_id": request.party_id, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "amount": request.amount, "remarks": request.remarks, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    update_data.update(equipment_fields)
    update_data["checked_status"] = "unchecked"
    from factory_cash import resync_cash
    update_data.update(await resync_cash(user, before, {**before, **update_data}, "expenses"))
    await db.expenses.update_one({"id": expense_id, "company_id": user["company_id"]}, recheck_update(update_data))
    await on_source_change(user["company_id"], "expenses", before, {**before, **update_data})
    await create_audit_log(user["company_id"], "expense", expense_id, "update", user["id"], user["name"], before, {**before, **update_data})
    return {"message": "Expense updated"}

# ═══ GOVT RECEIPTS ═══

@router.get("/govt-receipts")
async def get_govt_receipts(site_id: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50, cursor_date: Optional[str] = None, cursor_id: Optional[str] = None, include_total: bool = True, user: dict = Depends(require_permission("receipt_view"))):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["receipt_date"] = {"$gte": from_date}
    if to_date: query.setdefault("receipt_date", {})["$lte"] = to_date
    receipts, meta = await transaction_page(db.govt_receipts, query, "receipt_date", page, limit, cursor_date, cursor_id, include_total)
    # Bulk prefetch sites (eliminates N+1)
    site_ids_set = {r.get("site_id") for r in receipts if r.get("site_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}, "company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    for receipt in receipts:
        receipt["site_name"] = site_map.get(receipt.get("site_id"))
    return {"receipts": receipts, **meta}

@router.post("/govt-receipts", response_model=ReceiptResult)
async def create_govt_receipt(request: GovtReceiptRequest, user: dict = Depends(require_permission("receipt_create"))):
    from receipt_service import create_receipt
    return await create_receipt(request, user)


@router.put("/govt-receipts/{receipt_id}")
async def update_govt_receipt(receipt_id: str, request: GovtReceiptEdit, user: dict = Depends(require_permission("receipt_edit"))):
    from receipt_service import update_receipt
    return await update_receipt(receipt_id, request, user)


@router.get("/govt-receipts-summary")
async def receipt_summary(site_id: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(require_permission("receipt_view"))):
    validate_period(from_date, to_date)
    q = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if checked_status: q["checked_status"] = checked_status
    if from_date: q["receipt_date"] = {"$gte": from_date}
    if to_date: q.setdefault("receipt_date", {})["$lte"] = to_date
    if not checked_status: q = counting(q)     # a final Rejected receipt counts in no total (asked for by name, it is listed)
    rows = await db.govt_receipts.aggregate([
        {"$match": q}, {"$group": {"_id": None, "count": {"$sum": 1}, "gross": {"$sum": "$gross_amount"}, "cash": {"$sum": "$net_amount"},
            "revenue": {"$sum": GOVT_INCOME_EXPR},
            "expense": {"$sum": GOVT_COST_EXPR}, "retention_held": {"$sum": {"$ifNull": ["$retention_deduction", 0]}}}},
        {"$project": {"_id": 0}},
    ], maxTimeMS=10000).to_list(1)
    summary = rows[0] if rows else {"count": 0, "gross": 0, "cash": 0, "revenue": 0, "expense": 0, "retention_held": 0}
    events = await db.govt_receipt_events.find(counting({"company_id": user["company_id"], "component": "retention",
        "kind": {"$in": ["collection", "collection_reversal"]}}), {"_id": 0, "mirror_receipt_id": 1}).to_list(None)
    back = await db.govt_receipts.aggregate([{"$match": {**q, "id": {"$in": [e["mirror_receipt_id"] for e in events]}}},
        {"$group": {"_id": None, "v": {"$sum": "$net_amount"}}}], maxTimeMS=10000).to_list(1)
    summary["retention_received"] = round(back[0]["v"], 2) if back else 0
    return {"summary": summary}


@router.get("/govt-receipts/{receipt_id}")
async def get_govt_receipt(receipt_id: str, user: dict = Depends(require_permission("receipt_view"))):
    """Individual receipt detail — used by checking popup."""
    receipt = await db.govt_receipts.find_one({"id": receipt_id, "company_id": user["company_id"]}, {"_id": 0})
    if not receipt: raise HTTPException(status_code=404, detail="Receipt not found")
    assert_site_access(user, receipt["site_id"])
    if receipt.get("site_id"):
        site = await db.sites.find_one({"id": receipt["site_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
        if site: receipt["site_name"] = site.get("name")
    if receipt.get("bank_account_id"):
        bank = await db.bank_accounts.find_one({"id": receipt["bank_account_id"], "company_id": user["company_id"]}, {"_id": 0, "bank_name": 1, "account_no": 1})
        if bank: receipt["bank_label"] = " · ".join(filter(None, [bank.get("bank_name"), f"A/C ••••{str(bank['account_no'])[-4:]}" if bank.get("account_no") else None]))
    return {"receipt": serialize_doc(receipt)}

# ═══ CHECKING / VERIFICATION ═══

PENDING_CAP = 500
# Light list for the Checking screen (?light=true): only what its card, search, filters and popup header read; the popup loads the rest itself.
PENDING_LIGHT_KEYS = frozenset((
    "id", "_module", "_label", "_generic", "_ref", "_amount", "_site_id", "site_id", "checked_status", "flag_reason", "remarks",
    "flagged_by", "flagged_by_name", "flagged_at", "flag_kind",
    "created_at", "created_by", "updated_by", "operator_name", "site_name", "party_name", "challan_no", "bill_no", "payment_no", "expense_no",
    "receipt_no", "advance_no", "reference_no", "ra_bill_no", "cheque_no", "supplier_invoice_no", "company_challan_no", "vehicle_no",
    "company_challan_nos", "system_challan_nos", "vehicle_nos", "grand_total", "total_amount", "amount", "net_amount", "bill_date", "challan_date",
    "payment_date", "payment_kind", "tds_amount", "source", "agreement_id", "agreement_model"))


def _light_entry(e):
    """A Drive file stays whole: the checker's window shows the file from the list row itself."""
    return e if e.get("_module") == "uploaded_files" else {k: v for k, v in e.items() if k in PENDING_LIGHT_KEYS}
# Own number fields of each waiting type, for the search that looks past the oldest 500 (party / site names and remarks too)
PENDING_NUMBERS = {"challans": (), "bills": ("supplier_invoice_no",), "payments": ("payment_no", "reference_no"), "expenses": ("expense_no",),
                   "govt_receipts": ("receipt_no", "ra_bill_no", "cheque_no"), "staff_advances": ("advance_no",), "salary_slips": ()}


async def _pending_search(company_id, text):
    """Per type: the $or that finds a waiting entry by its number, party, site, remarks or flag reason (challans/bills: the list search)."""
    import re as _re
    pattern = {"$regex": _re.escape(text), "$options": "i"}
    parties, sites = await asyncio.gather(db.parties.find({"company_id": company_id, "name": pattern}, {"_id": 0, "id": 1}).to_list(5000),
                                          db.sites.find({"company_id": company_id, "name": pattern}, {"_id": 0, "id": 1}).to_list(500))
    common = [{"remarks": pattern}, {"flag_reason": pattern}, {"party_id": {"$in": [p["id"] for p in parties]}}, {"site_id": {"$in": [s["id"] for s in sites]}}]
    out = {}
    for mod, fields in PENDING_NUMBERS.items():
        own = (await search_filter(mod, company_id, text))["$or"] if mod in ("challans", "bills") else []
        out[mod] = {"$or": own + [{f: pattern} for f in fields] + common}
    return out


@router.get("/checking/pending")
async def get_pending_entries(module: Optional[str] = None, include_legacy: bool = False, search: Optional[str] = None, light: bool = False,
                              newest: bool = False, user: dict = Depends(require_permission("checking_view"))):
    import checking_types
    company_id = user["company_id"]
    # stock_transactions excluded — derived from bills/challans, operators should NOT see separate stock check
    modules_to_check = ["challans", "bills", "payments", "expenses", "govt_receipts", "staff_advances", "salary_slips"]
    if module: modules_to_check = [module] if module in modules_to_check else []
    if include_legacy: modules_to_check = []

    import asyncio as _asyncio
    # The Step-4 entry types are read while the older modules below are read; both are joined exactly as before.
    (entries, labels, capped), (extra, legacy_total) = await _asyncio.gather(
        _pending_module_entries(user, company_id, modules_to_check, (search or "").strip(), newest),
        checking_types.pending(user, [module] if module else None, include_legacy))
    entries.extend(extra)
    entries.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    counts = {}
    for e in entries:
        row = counts.setdefault(e["_module"], {"key": e["_module"], "label": labels.get(e["_module"]) or checking_types.TYPES[e["_module"]]["label"], "count": 0})
        row["count"] += 1
    known = [{"key": k, "label": v} for k, v in labels.items()] + [{"key": k, "label": checking_types.TYPES[k]["label"]} for k in checking_types.allowed(user)]
    not_shown = sum(n - counts.get(k, {}).get("count", 0) for k, n in capped.items())
    return {"entries": [_light_entry(e) for e in entries] if light else entries, "total": len(entries) + not_shown,
            "types": [{**k, "count": capped.get(k["key"]) or counts.get(k["key"], {}).get("count", 0)} for k in known],
            "legacy_total": legacy_total, "capped": capped, "cap": PENDING_CAP}


async def _pending_module_entries(user, company_id, modules_to_check, search="", newest=False):
    import asyncio as _asyncio
    entries = []
    capped = {}
    found = await _pending_search(company_id, search) if len(search) >= 2 else {}

    # STEP 8 FIX: Pre-fetch ALL pending docs in parallel, then do ONE batch lookup
    # instead of N lookup queries per module
    async def _fetch_docs(mod):
        collection = db[mod]
        query = {"company_id": company_id, "checked_status": {"$in": ["unchecked", "flagged"]}, **site_scope(user)}
        if mod == "challans":
            query["status"] = {"$ne": "converted"}
        if mod in found:
            query["$and"] = [found[mod]]
        # Every 2nd Opinion entry is listed; waiting ones oldest first (newest first when the checker turns the order),
        # up to 500 per type; past that the real total is counted
        order, keep = (-1 if newest else 1), {"_id": 0, "line_items": 0}
        flagged, docs = await _asyncio.gather(
            collection.find({**query, "checked_status": "flagged"}, keep).sort("created_at", order).to_list(PENDING_CAP),
            collection.find({**query, "checked_status": "unchecked"}, keep).sort("created_at", order).to_list(PENDING_CAP + 1))
        if len(docs) > PENDING_CAP:
            docs = docs[:PENDING_CAP]
            capped[mod] = await collection.count_documents(query)
        docs = flagged + docs
        for d in docs:
            d["_module"] = mod
        return docs

    all_results = await _asyncio.gather(*[_fetch_docs(mod) for mod in modules_to_check])
    for mod_docs in all_results:
        entries.extend(mod_docs)

    # ONE batch lookup for all unique IDs across all modules
    all_sids = {d.get("site_id") for d in entries if d.get("site_id")}
    all_pids = {d.get("party_id") for d in entries if d.get("party_id")}
    all_uids = {d.get("created_by") for d in entries if d.get("created_by")} | {d.get("flagged_by") for d in entries if d.get("checked_status") == "flagged" and d.get("flagged_by")}

    async def _empty(): return []
    sm_task = db.sites.find({"id": {"$in": list(all_sids)}, "company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(500) if all_sids else _empty()
    pm_task = db.parties.find({"id": {"$in": list(all_pids)}, "company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(None) if all_pids else _empty()
    um_task = db.users.find({"id": {"$in": list(all_uids)}, "company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(500) if all_uids else _empty()

    sites_l, parties_l, users_l = await _asyncio.gather(sm_task, pm_task, um_task)
    sm = {s["id"]: s["name"] for s in sites_l}
    pm = {p["id"]: p["name"] for p in parties_l}
    um = {u["id"]: u["name"] for u in users_l}

    for doc in entries:
        if doc.get("site_id"): doc["site_name"] = sm.get(doc["site_id"])
        if doc.get("party_id"): doc["party_name"] = pm.get(doc["party_id"])
        if doc.get("created_by"): doc["operator_name"] = um.get(doc["created_by"], "")
        if doc.get("checked_status") == "flagged" and doc.get("flagged_by"): doc["flagged_by_name"] = doc.get("flagged_by_name") or um.get(doc["flagged_by"], "")

    # DEDUPE: If a bill has source_challan_id, remove that challan from queue (bill supersedes)
    bill_source_challans = {e.get("source_challan_id") for e in entries if e.get("_module") == "bills" and e.get("source_challan_id")}
    if bill_source_challans:
        entries = [e for e in entries if not (e.get("_module") == "challans" and e.get("id") in bill_source_challans)]

    await attach_bill_refs(company_id, [e for e in entries if e.get("_module") == "bills"])
    labels = {"challans": "Challan", "bills": "Bill", "payments": "Payment", "expenses": "Daily Kharch", "govt_receipts": "Govt receipt",
              "staff_advances": "Staff advance", "salary_slips": "Salary slip"}
    for e in entries:
        e["_label"] = labels.get(e["_module"], e["_module"])
    return entries, labels, capped


@router.get("/checking/{module}/{entry_id}/detail")
async def checking_entry_detail(module: str, entry_id: str, user: dict = Depends(require_permission("checking_view"))):
    """Full saved detail of an entry for the checker's window: a checker reads what he checks, under the checking right and his site limit."""
    import checking_types
    classic = {"challans": get_challan, "bills": get_bill, "payments": get_payment, "expenses": get_expense, "govt_receipts": get_govt_receipt}
    if module in classic:
        return await classic[module](entry_id, user)
    if module not in checking_types.TYPES:
        raise HTTPException(status_code=400, detail="Invalid module")
    return await checking_types.detail(user, module, entry_id)


# Settlement figures the system fills in on an old entry's first save under the newer bill rules: not an edit by the person.
CHANGE_BACKFILL = ("initial_payable_amount", "party_liability_amount", "withholding_amount", "retention_amount")


@router.get("/checking/{module}/{entry_id}/changes")
async def checking_entry_changes(module: str, entry_id: str, user: dict = Depends(require_permission("checking_view"))):
    """Edits made to an entry after it was saved, newest first: who, when, each field's old and new value (opening / checking marks and ids left out)."""
    from employee_activity import NOISE_FIELDS
    await checking_entry_detail(module, entry_id, user)   # same company, site and type rules as the detail
    rows = await db.audit_logs.find({"company_id": user["company_id"], "audit_version": 2, "module_name": module, "record_id": entry_id, "action": "updated"},
        {"_id": 0, "id": 1, "user_name": 1, "created_at": 1, "changed_fields": 1}).sort([("created_at", -1), ("id", -1)]).limit(40).max_time_ms(10000).to_list(40)
    edits = []
    for r in rows:
        fields = [{"field": k, "old": v.get("old"), "new": v.get("new")} for k, v in (r.get("changed_fields") or {}).items()
                  if isinstance(v, dict) and k not in NOISE_FIELDS and not k.startswith("_") and not k.endswith(("_id", "_ids", "_by", "_contract_version"))
                  and not (v.get("old") is None and k in CHANGE_BACKFILL)]
        if fields:
            edits.append({"id": r["id"], "at": r["created_at"], "by": r.get("user_name") or "Unknown", "fields": fields[:15]})
    return {"edits": edits[:20]}

@router.post("/checking/{module}/{entry_id}/open")
async def open_entry_for_review(module: str, entry_id: str, request: OpenEntryRequest = None, user: dict = Depends(require_permission("checking_view"))):
    """Track first time operator opens popup. Returns remaining_seconds for 30-sec timer.
    page_session_id: If different from stored, resets timer (page refresh detection)."""
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses, "govt_receipts": db.govt_receipts, "staff_advances": db.staff_advances, "salary_slips": db.salary_slips}
    import checking_types
    collection = module_map.get(module)
    if collection is None and module in checking_types.TYPES:
        collection = db[module]
        entry = await checking_types.load(user, module, entry_id)
        # load() keeps the page session out of what travels to the browser; the refresh rule below still needs it
        entry["page_session_id"] = (await collection.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0, "page_session_id": 1}) or {}).get("page_session_id")
    else:
        if collection is None: raise HTTPException(status_code=400, detail="Invalid module")
        entry = await collection.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
        if not entry: raise HTTPException(status_code=404, detail="Entry not found")
        if entry.get("site_id"): assert_site_access(user, entry["site_id"])

    now = datetime.now(timezone.utc)
    MIN_REVIEW = 30
    page_session_id = request.page_session_id if request else None
    stored_session = entry.get("page_session_id")
    first_opened_at = entry.get("first_opened_at")

    # Page refresh detection: if page_session_id changed, reset timer
    session_changed = page_session_id and stored_session and page_session_id != stored_session
    # Someone else opening it starts his own 30 seconds (the clock is never inherited from another person)
    session_changed = session_changed or (entry.get("opened_by") and entry["opened_by"] != user["id"])

    if not first_opened_at or session_changed:
        # First open OR page refresh — stamp new timestamp + session
        update = {"first_opened_at": now.isoformat(), "opened_by": user["id"], "open_count": 1}
        if page_session_id:
            update["page_session_id"] = page_session_id
        await collection.update_one({"id": entry_id}, {"$set": update})
        first_opened_at = now.isoformat()
    else:
        # Same session, popup close/reopen — increment open count, preserve timer
        update = {"$inc": {"open_count": 1}}
        if page_session_id and not stored_session:
            update["$set"] = {"page_session_id": page_session_id}
        await collection.update_one({"id": entry_id}, update)

    # Calculate remaining seconds
    try:
        opened_dt = datetime.fromisoformat(first_opened_at.replace("Z", "+00:00"))
        if opened_dt.tzinfo is None: opened_dt = opened_dt.replace(tzinfo=timezone.utc)
        elapsed = (now - opened_dt).total_seconds()
        remaining = max(0, int(MIN_REVIEW - elapsed))
    except Exception:
        remaining = MIN_REVIEW

    return {"first_opened_at": first_opened_at, "remaining_seconds": remaining, "min_review_seconds": MIN_REVIEW}


@router.post("/checking/{module}/{entry_id}/verify")
async def verify_entry(module: str, entry_id: str, request: CheckRequest, user: dict = Depends(require_permission("checking_verify"))):
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses, "govt_receipts": db.govt_receipts, "loans": db.loans, "interest_entries": db.interest_entries, "staff_advances": db.staff_advances, "stock_transactions": db.stock_transactions, "stock_transfers": db.stock_transfers, "salary_slips": db.salary_slips}
    import checking_types
    collection = module_map.get(module)
    if module in checking_types.TYPES:
        collection = db[module]
        entry = await checking_types.load(user, module, entry_id)
    else:
        if collection is None: raise HTTPException(status_code=400, detail="Invalid module")
        entry = await collection.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
        if not entry: raise HTTPException(status_code=404, detail="Entry not found")
        if entry.get("site_id"):
            assert_site_access(user, entry["site_id"])

    MIN_REVIEW = 30
    now = datetime.now(timezone.utc)
    request_id = request.request_id or str(uuid.uuid4())
    time_spent = 0

    # Calculate time_spent from first_opened_at
    first_opened_at = entry.get("first_opened_at")
    if first_opened_at:
        try:
            opened_dt = datetime.fromisoformat(first_opened_at.replace("Z", "+00:00"))
            if opened_dt.tzinfo is None: opened_dt = opened_dt.replace(tzinfo=timezone.utc)
            time_spent = round((now - opened_dt).total_seconds(), 1)
        except Exception:
            pass

    # Validate status
    valid_statuses = {"checked", "rejected", "flagged"}
    if request.checked_status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
    if request.checked_status in ("rejected", "flagged") and not (request.comment or "").strip():
        raise HTTPException(status_code=400, detail="Please add a reason")   # same rule as the Checking popup
    from maker_checker import assert_not_maker
    assert_not_maker(user, entry)
    import second_opinion
    stage = "second_opinion" if entry.get("checked_status") == second_opinion.WAITING else "first"
    fields, outcome = second_opinion.decide(entry, request.checked_status, user, (request.comment or "").strip() or None, now.isoformat())
    if module == "payments":
        from payment_rejects import guard_check
        guard_check(entry, request.checked_status)
        if outcome == "rejected" and entry.get("payment_purpose") == "deposit":
            from deposit_refunds import guard_refunds
            await guard_refunds(user["company_id"], entry["id"])
    if module == "expenses":
        from kharch_rejects import guard_check as kharch_guard
        kharch_guard(entry, request.checked_status)
    if module in ("payments", "expenses"):
        from rejected_cash import guard as cash_guard
        await cash_guard(user, module, entry, outcome)
    if module == "challans":
        from transfer_rejects import guard_challan
        guard_challan(entry, outcome)
    if module == "site_transfers_v2":
        from transfer_rejects import guard as transfer_guard
        await transfer_guard(user, entry, outcome)
    if module == "opening_balances":
        from opening_rejects import guard as opening_guard
        await opening_guard(user, entry, outcome)
    if module == "salary_tds_deposits":
        from salary_tds_rejects import guard as salary_tds_guard
        await salary_tds_guard(user, entry, outcome)
    if module == "roznamcha_entries":
        from wallet_entry_rejects import guard as wallet_entry_guard
        await wallet_entry_guard(user, entry, outcome)
    if module == "stock_counts":
        from stock_count_rejects import guard as stock_count_guard
        await stock_count_guard(user, entry, outcome)
    if module in ("labour_register", "trip_register", "kiraya_register"):     # a trip / kiraya entry already on a bill waits like a register entry
        from labour_rejects import guard as labour_guard
        await labour_guard(user, entry, outcome)
    if module == "loan_rate_events":
        from loan_rejects import rate_guard
        await rate_guard(user, entry, outcome)
    if module in ("bills", "challans"):
        from stock_rejects import guard as stock_guard
        await stock_guard(user, module, entry, outcome)
    if module == "stock_transactions":
        from stock_rejects import guard_entry
        await guard_entry(user, entry, outcome)
    if module == "govt_receipts":
        from govt_rejects import guard as govt_guard
        await govt_guard(user, entry, outcome)
    if module in ("p2_deals", "p2_receipts"):
        from p2_rejects import guard as p2_guard
        await p2_guard(user, module, entry, request.checked_status, outcome)
    if module == "salary_slips":
        from slip_rejects import guard as slip_guard
        await slip_guard(user, entry, outcome)
    if module in ("fd_master", "fd_cash_movements", "bg_master", "bg_charges"):
        from fdbg_rejects import guard as fdbg_guard
        await fdbg_guard(user, module, entry, request.checked_status, outcome)
    payout = line = None
    if module in ("salary_payments", "payments"):
        from salary_rejects import before_check as salary_before
        payout, line = await salary_before(user, module, entry, request.checked_status, outcome)
    loan_faces = None
    if module in ("loan_payments_v2", "loan_disbursements_v2", "payments"):
        from loan_rejects import before_check as loan_before
        loan_faces = await loan_before(user, module, entry, request.checked_status, outcome)
    advance_faces = None
    if module in ("staff_advances", "payments"):
        from advance_rejects import before_check as advance_before
        advance_faces = await advance_before(user, module, entry, request.checked_status, outcome)
        advance_faces = advance_faces if any(advance_faces) else None
    spend = None
    if module == "payments" and entry.get("source_module") == "wallet_spend":
        from wallet_spend_rejects import of_payment, before_check as spend_before
        spend = await of_payment(user["company_id"], entry)
        if spend:
            await spend_before(user, spend, request.checked_status, outcome)
    if module == "pc_entries":
        from pc_cash import guard as pc_guard
        await pc_guard(user, {**entry, "checked_status": outcome})
    if module == "roznamcha_expenses":     # Phase 2.8: wallet category kharch, the old Expense Review rules
        from wallet_spend_rejects import before_check as wallet_spend_before
        await wallet_spend_before(user, entry, request.checked_status, outcome)

    # For flagged: skip timer + checkbox enforcement (operator just wants to tag)
    if request.checked_status == "flagged":
        if not (await collection.update_one({"id": entry_id, **second_opinion.unchanged(entry)}, {"$set": fields})).matched_count:
            raise HTTPException(status_code=409, detail=second_opinion.RACE)
        if module == "payments" and entry.get("source_module") == "wallet_spend":
            from wallet_payments import sync_check
            await sync_check(user["company_id"], payment=entry, fields=fields)
        if payout:
            from salary_rejects import sync as salary_sync
            await salary_sync(user, module, payout, line, fields)
        if advance_faces:
            from advance_rejects import sync as advance_sync
            await advance_sync(user, module, *advance_faces, fields)
        if loan_faces:
            from loan_rejects import sync as loan_sync
            await loan_sync(user, module, loan_faces, fields)
        if module == "pc_entries":
            from pc_cash import settle as pc_settle
            await pc_settle(user, entry_id)
        if module == "roznamcha_entries":
            from wallet_entry_rejects import sync as wallet_entry_sync
            await wallet_entry_sync(user, entry, fields)
        if module == "roznamcha_expenses":
            from wallet_spend_rejects import checked as wallet_spend_checked
            await wallet_spend_checked(user, entry, fields, outcome)
        # Audit log for flag
        await db.verification_audit.insert_one({
            "id": str(uuid.uuid4()), "request_id": request_id,
            "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
            "module": module, "entity_id": entry_id, "action": "flag", "stage": stage, "outcome": outcome,
            "result": "success", "time_spent_seconds": time_spent,
            "comment": request.comment, "created_at": now.isoformat()
        })
        await on_source_change(user["company_id"], module, entry, {**entry, "checked_status": outcome})
        return {"message": second_opinion.said(request.checked_status, outcome), "checked_status": outcome, "request_id": request_id}

    # Timer enforcement for checked/rejected: the 30 seconds count only for the person who opened it
    if first_opened_at and entry.get("opened_by") and entry["opened_by"] != user["id"]:
        raise HTTPException(status_code=429, detail=f"Open the entry and review it for {MIN_REVIEW} seconds first.")
    if first_opened_at:
        try:
            opened_dt = datetime.fromisoformat(first_opened_at.replace("Z", "+00:00"))
            if opened_dt.tzinfo is None: opened_dt = opened_dt.replace(tzinfo=timezone.utc)
            elapsed = (now - opened_dt).total_seconds()
            if elapsed < MIN_REVIEW:
                remaining = int(MIN_REVIEW - elapsed)
                # Audit: blocked attempt (kept outside the save journal: this refusal undoes every journaled write)
                await raw_db.verification_audit.insert_one({
                    "id": str(uuid.uuid4()), "request_id": request_id,
                    "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
                    "module": module, "entity_id": entry_id, "action": request.checked_status,
                    "result": "blocked", "block_reason": "timer_not_done",
                    "time_spent_seconds": time_spent, "created_at": now.isoformat()
                })
                raise HTTPException(status_code=429, detail=f"Minimum {MIN_REVIEW} seconds review required. {remaining} seconds remaining.")
        except HTTPException:
            raise
        except Exception:
            pass
    else:
        # Never opened via /open — legacy fallback
        created_at = entry.get("created_at", "")
        if created_at:
            try:
                if created_at.endswith("Z"): created_at = created_at[:-1] + "+00:00"
                created_dt = datetime.fromisoformat(created_at)
                if created_dt.tzinfo is None: created_dt = created_dt.replace(tzinfo=timezone.utc)
                elapsed = (now - created_dt).total_seconds()
                if elapsed < MIN_REVIEW:
                    remaining = int(MIN_REVIEW - elapsed)
                    raise HTTPException(status_code=429, detail=f"Verification allowed after {remaining} seconds ({MIN_REVIEW}s required)")
            except HTTPException:
                raise
            except Exception:
                pass

    # Checkbox enforcement for checked/rejected
    if not request.checkbox_confirmed:
        await raw_db.verification_audit.insert_one({
            "id": str(uuid.uuid4()), "request_id": request_id,
            "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
            "module": module, "entity_id": entry_id, "action": request.checked_status,
            "result": "blocked", "block_reason": "checkbox_not_done",
            "time_spent_seconds": time_spent, "created_at": now.isoformat()
        })
        raise HTTPException(status_code=400, detail="You must confirm the checkbox before verifying.")

    # Execute verification (a first Reject goes to 2nd Opinion; the 2nd Opinion's decision is final)
    if not (await collection.update_one({"id": entry_id, **second_opinion.unchanged(entry)}, {"$set": fields})).matched_count:
        raise HTTPException(status_code=409, detail=second_opinion.RACE)
    if module == "payments" and entry.get("source_module") == "wallet_spend":
        from wallet_payments import sync_check
        await sync_check(user["company_id"], payment=entry, fields=fields)
    if module == "payments":
        from payment_rejects import after_check as payment_after_check
        await payment_after_check(user["company_id"], entry, outcome, user)
    if module == "expenses":
        from kharch_rejects import after_check as kharch_after_check
        await kharch_after_check(user["company_id"], entry, outcome, user)
    if module in ("payments", "expenses"):
        from rejected_cash import follow as cash_follow
        await cash_follow(user, module, entry, outcome)
    if spend:
        from wallet_spend_rejects import after_check as spend_after
        await spend_after(user, spend, outcome)
    if payout:
        from salary_rejects import sync as salary_sync, after_check as salary_after
        await salary_sync(user, module, payout, line, fields)
        await salary_after(user, module, payout, line, outcome)
    if advance_faces:
        from advance_rejects import sync as advance_sync, after_check as advance_after
        await advance_sync(user, module, *advance_faces, fields)
        await advance_after(user, module, *advance_faces, outcome)
    if loan_faces:
        from loan_rejects import sync as loan_sync, after_check as loan_after
        await loan_sync(user, module, loan_faces, fields)
        await loan_after(user, module, loan_faces, outcome)
    if module in ("bills", "challans"):
        from stock_rejects import follow as stock_follow
        await stock_follow(user, module, entry, outcome)
    if module == "stock_transactions":
        from stock_rejects import follow_entry
        await follow_entry(user, entry, outcome)
    if module == "site_transfers_v2":
        from transfer_rejects import follow as transfer_follow
        await transfer_follow(user, entry, outcome)
    if module == "opening_balances":
        from opening_rejects import follow as opening_follow
        await opening_follow(user, entry, outcome)
    if module == "salary_tds_deposits":
        from salary_tds_rejects import follow as salary_tds_follow
        await salary_tds_follow(user, entry, outcome)
    if module == "roznamcha_entries":
        from wallet_entry_rejects import follow as wallet_entry_follow, sync as wallet_entry_sync
        await wallet_entry_sync(user, entry, fields)
        await wallet_entry_follow(user, entry, outcome)
    if module == "stock_counts":
        from stock_count_rejects import follow as stock_count_follow
        await stock_count_follow(user, entry, outcome)
    if module == "govt_receipts":
        from govt_rejects import follow as govt_follow
        await govt_follow(user, entry, outcome)
    if module in ("p2_deals", "p2_receipts"):
        from p2_rejects import follow as p2_follow
        await p2_follow(user, module, entry, outcome)
    if module in ("fd_master", "fd_cash_movements", "bg_master", "bg_charges"):
        from fdbg_rejects import follow as fdbg_follow
        await fdbg_follow(user, module, entry, outcome)
    if module == "pc_entries":
        from pc_entries import after_check
        await after_check(user["company_id"], entry, outcome, user)
    if module == "roznamcha_expenses":
        from wallet_spend_rejects import checked as wallet_spend_checked
        await wallet_spend_checked(user, entry, fields, outcome)

    # Audit log: successful verification
    await db.verification_audit.insert_one({
        "id": str(uuid.uuid4()), "request_id": request_id,
        "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
        "module": module, "entity_id": entry_id, "action": request.checked_status, "stage": stage, "outcome": outcome,
        "result": "success", "time_spent_seconds": time_spent,
        "comment": request.comment, "created_at": now.isoformat()
    })

    await on_source_change(user["company_id"], module, entry, {**entry, "checked_status": outcome})
    return {"message": second_opinion.said(request.checked_status, outcome), "checked_status": outcome, "request_id": request_id}


@router.get("/checking/audit")
async def get_verification_audit(module: Optional[str] = None, entity_id: Optional[str] = None, limit: int = 50, user: dict = Depends(require_permission("checking_view"))):
    """Retrieve verification audit log entries."""
    query = {"company_id": user["company_id"]}
    if module: query["module"] = module
    if entity_id: query["entity_id"] = entity_id
    logs = await db.verification_audit.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return {"logs": logs, "total": len(logs)}


# ═══ LEDGERS ═══

@router.get("/ledgers/{party_id}")
async def get_party_ledger(party_id: str, from_date: Optional[str] = None, to_date: Optional[str] = None, site_ids: Optional[str] = None, include_links: bool = False, user: dict = Depends(require_permission("ledger_view")), page: int = 1, page_size: int = 500):
    """Party ledger with optional site filter. site_ids = comma-separated site IDs.
    include_links=true (requires FF_LEDGER_INCLUDE_LINKS ON): adds entity_id + entity_type to each entry.
    """
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party: raise HTTPException(status_code=404, detail="Party not found")
    if page < 1 or not 1 <= page_size <= 10000:
        raise HTTPException(400, "Invalid ledger page or page size")

    if party.get("party_type") == "staff":
        from staff_financials import staff_party_ledger
        return await staff_party_ledger(user, party, from_date, to_date, site_ids, limit=page_size, page=page)

    if party.get("party_type") == "lender":
        from lender_ledger import lender_ledger
        return await lender_ledger(user, party, from_date, to_date, site_ids, limit=page_size, page=page)

    # Every bills-and-payments party (supplier, labour, subcontractor, government, bank, custom) uses the dated trade statement.
    from trade_ledger import trade_ledger
    return await trade_ledger(user, party, from_date, to_date, site_ids, limit=page_size, page=page)


@router.get("/ledgers/{party_id}/export/{fmt}")
async def export_party_ledger(party_id: str, fmt: str, from_date: Optional[str] = None, to_date: Optional[str] = None, site_ids: Optional[str] = None, user: dict = Depends(require_permission("ledger_view"))):
    """Export ledger as Excel or PDF with same filters as screen."""
    from fastapi.responses import StreamingResponse
    import io

    # Reuse the ledger data
    ledger_data = await get_party_ledger(party_id, from_date, to_date, site_ids, include_links=True, user=user, page_size=10000)
    if ledger_data.get("entries_complete") is False:
        raise HTTPException(409, "Choose a shorter date range for a complete ledger export; totals are not truncated")
    from party_ledger_export import export_ledger
    return export_ledger(ledger_data, fmt)


@router.get("/ledgers/{party_id}/statement")
async def party_statement(party_id: str, from_date: Optional[str] = None, to_date: Optional[str] = None, site_ids: Optional[str] = None, position: bool = False,
                          user: dict = Depends(require_permission("ledger_view"))):
    """Shareable statement PDF: same entries/opening/closing as the /ledgers screen for these filters.
    position=true also prints where the account stands, site by site and month by month, from the same ledger rows."""
    ledger_data = await get_party_ledger(party_id, from_date, to_date, site_ids, include_links=False, user=user, page_size=10000)
    if ledger_data.get("entries_complete") is False:
        raise HTTPException(409, "Choose a shorter date range for a complete statement")
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "name": 1, "phone": 1, "address": 1, "gstin": 1}) or {}
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0, "name": 1, "party_type": 1, "phone": 1, "gstin": 1, "address": 1}) or ledger_data["party"]
    wanted = [s for s in (site_ids or "").split(",") if s.strip()]
    names = [s["name"] for s in await db.sites.find({"company_id": user["company_id"], "id": {"$in": wanted}}, {"_id": 0, "name": 1}).to_list(len(wanted))] if wanted else []
    from party_statement import position_of, statement_pdf
    stands = None
    if position:
        from datetime import date, timedelta
        prior = None
        if from_date:
            prior = await get_party_ledger(party_id, None, (date.fromisoformat(from_date) - timedelta(days=1)).isoformat(), site_ids, include_links=False, user=user, page_size=10000)
        own = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0, "assigned_site_id": 1}) or {}
        home = await db.sites.find_one({"company_id": user["company_id"], "id": own.get("assigned_site_id")}, {"_id": 0, "name": 1}) or {}
        stands = position_of(ledger_data, prior, home.get("name") or "Unassigned")
    return statement_pdf(ledger_data, company, party, ", ".join(names) or "All sites in your access", stands)


def _retired_truncated_ledger_export(ledger_data, fmt, from_date, to_date, site_ids):
    from fastapi.responses import StreamingResponse
    import io
    party = ledger_data["party"]
    entries = ledger_data["entries"]
    summary = ledger_data["summary"]
    date_label = ""
    if from_date and to_date: date_label = f"_{from_date}_to_{to_date}"
    elif from_date: date_label = f"_from_{from_date}"
    elif to_date: date_label = f"_to_{to_date}"
    safe_name = party["name"].replace(" ", "_")[:30]

    if fmt == "excel":
        import xlsxwriter
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
        ws = wb.add_worksheet("Ledger")
        title_f = wb.add_format({"bold": True, "font_size": 14, "font_color": "#1a365d"})
        sub_f = wb.add_format({"font_size": 10, "font_color": "#64748b"})
        hdr_f = wb.add_format({"bold": True, "bg_color": "#1e293b", "font_color": "white", "border": 1})
        cell_f = wb.add_format({"border": 1})
        money_f = wb.add_format({"border": 1, "num_format": "₹#,##0.00"})
        bold_f = wb.add_format({"bold": True, "border": 1})
        boldm_f = wb.add_format({"bold": True, "border": 1, "num_format": "₹#,##0.00"})

        r = 0
        ws.write(r, 0, f"Ledger: {party['name']}", title_f); r += 1
        ws.write(r, 0, f"Type: {party['party_type'].replace('_',' ').title()}", sub_f); r += 1
        if from_date or to_date:
            ws.write(r, 0, f"Period: {from_date or 'Start'} to {to_date or 'End'}", sub_f); r += 1
        site_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else []
        if site_filter:
            ws.write(r, 0, f"Sites: {len(site_filter)} selected", sub_f); r += 1
        r += 1

        cols = ["Date", "Type", "Ref No", "Site", "Description", "Debit", "Credit", "Balance"]
        for ci, c in enumerate(cols):
            ws.write(r, ci, c, hdr_f)
            ws.set_column(ci, ci, 15 if ci < 5 else 14)
        r += 1

        # Opening balance row
        ws.write(r, 0, "Opening Balance", bold_f)
        for ci in range(1, 5): ws.write(r, ci, "", cell_f)
        ws.write(r, 5, summary["opening_balance"] if summary["opening_balance"] >= 0 else 0, money_f)
        ws.write(r, 6, abs(summary["opening_balance"]) if summary["opening_balance"] < 0 else 0, money_f)
        ws.write(r, 7, summary["opening_balance"], money_f)
        r += 1

        for e in entries:
            ws.write(r, 0, e["date"], cell_f)
            ws.write(r, 1, e["type"].title(), cell_f)
            ws.write(r, 2, e["ref_no"], cell_f)
            ws.write(r, 3, e.get("site_name", ""), cell_f)
            ws.write(r, 4, e.get("description", ""), cell_f)
            ws.write(r, 5, e["debit"], money_f)
            ws.write(r, 6, e["credit"], money_f)
            ws.write(r, 7, e["balance"], money_f)
            r += 1

        # Totals
        ws.write(r, 0, "Closing Balance", bold_f)
        for ci in range(1, 5): ws.write(r, ci, "", bold_f)
        ws.write(r, 5, summary["total_debit"], boldm_f)
        ws.write(r, 6, summary["total_credit"], boldm_f)
        ws.write(r, 7, summary["closing_balance"], boldm_f)

        wb.close(); output.seek(0)
        fname = f"Ledger_{safe_name}{date_label}.xlsx"
        return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{fname}"'})

    elif fmt == "pdf":
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        output = io.BytesIO()
        doc = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=10*mm, rightMargin=10*mm, topMargin=10*mm, bottomMargin=10*mm)
        styles = getSampleStyleSheet()
        ts = ParagraphStyle("T", parent=styles["Title"], fontSize=14, textColor=colors.HexColor("#1e293b"))
        ss = ParagraphStyle("S", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#64748b"))
        cs = ParagraphStyle("C", parent=styles["Normal"], fontSize=7, leading=9)

        elements = [Paragraph(f"Ledger: {party['name']}", ts)]
        elements.append(Paragraph(f"Type: {party['party_type'].replace('_',' ').title()} | Period: {from_date or 'Start'} to {to_date or 'End'}", ss))
        elements.append(Spacer(1, 8))

        fmt_v = lambda v: f"₹{v:,.2f}" if isinstance(v, (int, float)) else str(v)
        header = ["Date", "Type", "Ref No", "Site", "Description", "Debit", "Credit", "Balance"]
        data = [header]
        data.append(["Opening", "", "", "", "", fmt_v(summary["opening_balance"]) if summary["opening_balance"] >= 0 else "-", fmt_v(abs(summary["opening_balance"])) if summary["opening_balance"] < 0 else "-", fmt_v(summary["opening_balance"])])
        for e in entries[:200]:
            data.append([e["date"][:10], e["type"].title(), e["ref_no"], e.get("site_name","")[:15], e.get("description","")[:30], fmt_v(e["debit"]) if e["debit"] else "-", fmt_v(e["credit"]) if e["credit"] else "-", fmt_v(e["balance"])])
        data.append(["Closing", "", "", "", "", fmt_v(summary["total_debit"]), fmt_v(summary["total_credit"]), fmt_v(summary["closing_balance"])])

        cw = [55, 40, 60, 70, 120, 70, 70, 70]
        t = Table(data, colWidths=cw)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, 0), 7), ("FONTSIZE", (0, 1), (-1, -1), 6.5), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f8fafc")]),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f1f5f9")), ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ]))
        elements.append(t)
        if len(entries) > 200: elements.append(Paragraph(f"Showing 200 of {len(entries)} entries", ss))
        doc.build(elements); output.seek(0)
        fname = f"Ledger_{safe_name}{date_label}.pdf"
        return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{fname}"'})
    else:
        raise HTTPException(status_code=400, detail="Format must be 'excel' or 'pdf'")


# ═══════════════════════════════════════════════════════════════════


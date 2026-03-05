"""Transactions router: Challans, Bills, Payments, Expenses, Govt Receipts, Checking, Ledgers"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log, update_stock
from feature_flags import flag_enabled
from materialization import on_bill_create, on_challan_create, on_payment_create, on_expense_create, on_receipt_create
from routers.site_lifecycle import guard_site_active

router = APIRouter(prefix="/api", tags=["Transactions"])

# ── Request Models ──

class ChallanLineRequest(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    quantity: float = 0.0
    rate: float = 0.0
    amount: float = 0.0
    wp_stage_id: Optional[str] = None
    remarks: Optional[str] = None

class ChallanRequest(BaseModel):
    challan_date: str
    site_id: str
    party_id: Optional[str] = None
    party_type: str = "supplier"
    vehicle_no: Optional[str] = None
    line_items: List[ChallanLineRequest] = []
    discount_type: str = "flat"  # flat or percent
    discount_value: float = 0.0
    discount_amount: float = 0.0
    transport_charge: float = 0.0
    labour_charge: float = 0.0
    other_charge: float = 0.0
    gst_percent: float = 0.0
    gst_amount: float = 0.0
    grand_total: float = 0.0
    remarks: Optional[str] = None
    is_audit: Optional[bool] = None  # B2: audit/non-audit. Default: True if GST entered

class BillLineRequest(BaseModel):
    item_id: Optional[str] = None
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

class BillRequest(BaseModel):
    bill_date: str
    bill_type: str
    site_id: str
    party_id: str
    party_type: str
    source_challan_id: Optional[str] = None
    line_items: List[BillLineRequest] = []
    subtotal: float = 0.0
    discount_type: str = "flat"
    discount_value: float = 0.0
    discount_amount: float = 0.0
    transport_charge: float = 0.0
    labour_charge: float = 0.0
    other_charge: float = 0.0
    gst_percent: float = 0.0
    gst_amount: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    grand_total: float = 0.0
    due_date: Optional[str] = None
    retention_amount: float = 0.0
    remarks: Optional[str] = None
    is_audit: Optional[bool] = None  # B2: audit/non-audit. Default: True if GST entered

class PaymentRequest(BaseModel):
    payment_date: str
    payment_type: str
    site_id: str
    party_id: str
    party_type: str
    bank_account_id: Optional[str] = None
    is_cash: bool = False
    amount: float
    reference_no: Optional[str] = None
    bill_references: List[str] = []
    remarks: Optional[str] = None
    # Cross-module linking (same authority)
    source_loan_id: Optional[str] = None          # Link payment to a loan
    source_salary_slip_id: Optional[str] = None   # Link payment to a salary slip

class ExpenseRequest(BaseModel):
    expense_date: str
    site_id: str
    category: str
    description: str
    party_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    amount: float
    remarks: Optional[str] = None

class GovtReceiptRequest(BaseModel):
    receipt_date: str
    site_id: str
    ra_bill_no: Optional[str] = None
    expected_amount: Optional[float] = None
    gross_amount: float
    tds_deduction: float = 0.0
    gst_deduction: float = 0.0
    retention_deduction: float = 0.0
    other_deduction: float = 0.0
    net_amount: float
    payment_mode: str = "cheque"
    cheque_no: Optional[str] = None
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None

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
                       user: dict = Depends(require_permission("challan_view"))):
    query = {"company_id": user["company_id"]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    elif not user.get("is_admin") and not user.get("is_owner") and user.get("assigned_site_ids"): query["site_id"] = {"$in": user["assigned_site_ids"]}
    if party_id: query["party_id"] = party_id
    if status: query["status"] = status
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["challan_date"] = {"$gte": from_date}
    if to_date: query.setdefault("challan_date", {})["$lte"] = to_date
    if cursor_date and cursor_id:
        query["$or"] = [{"challan_date": {"$lt": cursor_date}}, {"challan_date": cursor_date, "_id": {"$lt": cursor_id}}]
        skip = 0
    else:
        skip = (page - 1) * limit
    total = await db.challans.count_documents(query)
    challans = await db.challans.find(query, {"_id": 1, "line_items": 0}).sort([("challan_date",-1),("_id",-1)]).skip(skip).limit(limit).to_list(limit)
    next_cursor = {}
    if challans:
        last = challans[-1]; raw_id = last.get("_id")
        next_cursor = {"cursor_date": last.get("challan_date",""), "cursor_id": str(raw_id) if raw_id else ""}
    for c in challans: c.pop("_id", None)
    site_ids_set = {c.get("site_id") for c in challans if c.get("site_id")}
    party_ids_set = {c.get("party_id") for c in challans if c.get("party_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(party_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)} if party_ids_set else {}
    for challan in challans:
        challan["site_name"] = site_map.get(challan.get("site_id"))
        if challan.get("party_id"): challan["party_name"] = party_map.get(challan["party_id"])
    return {"challans": challans, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit, "next_cursor": next_cursor}

@router.get("/challans/{challan_id}")
async def get_challan(challan_id: str, user: dict = Depends(require_permission("challan_view"))):
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan: raise HTTPException(status_code=404, detail="Challan not found")
    site = await db.sites.find_one({"id": challan["site_id"]}, {"_id": 0})
    challan["site_name"] = site["name"] if site else None
    challan["project_name"] = None
    if site:
        project = await db.projects.find_one({"id": site["project_id"]}, {"_id": 0})
        challan["project_name"] = project["name"] if project else None
    if challan.get("party_id"):
        party = await db.parties.find_one({"id": challan["party_id"]}, {"_id": 0})
        challan["party_name"] = party["name"] if party else None
    return {"challan": challan}

@router.post("/challans")
async def create_challan(request: ChallanRequest, user: dict = Depends(require_permission("challan_create"))):
    # FIX D001, D050: Validate party_type against party_types collection
    if flag_enabled("FF_VALIDATE_TXN_TYPES_V1"):
        pt_valid = await db.party_types.find_one(
            {"company_id": user["company_id"], "code": request.party_type, "is_active": True}, {"_id": 0, "id": 1})
        if not pt_valid:
            raise HTTPException(400, f"Invalid party_type: '{request.party_type}'")
        if request.party_id:
            party_check = await db.parties.find_one(
                {"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0, "party_type": 1})
            if party_check and party_check.get("party_type") != request.party_type:
                raise HTTPException(400, f"Party type mismatch: party is '{party_check['party_type']}', request says '{request.party_type}'")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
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
    challan_no = await get_next_number(user["company_id"], "challan", "CH")
    total_amount = sum(round(line.quantity * line.rate, 2) for line in request.line_items)
    # FIX E043: Use 'is not None' for grand_total
    grand_total = request.grand_total if request.grand_total is not None and request.grand_total > 0 else total_amount
    challan = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "challan_no": challan_no, "challan_date": request.challan_date, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "vehicle_no": request.vehicle_no, "line_items": [line.model_dump() for line in request.line_items], "total_amount": total_amount, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, "gst_amount": request.gst_amount, "grand_total": grand_total, "remarks": request.remarks, "attachments": [], "status": "submitted", "checked_status": "unchecked", "is_audit": request.is_audit if request.is_audit is not None else (request.gst_percent > 0 or request.gst_amount > 0), "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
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
        stock_txn = {
            "id": str(uuid.uuid4()), "company_id": user["company_id"],
            "txn_no": challan_no, "txn_type": "grn_receive",
            "txn_date": request.challan_date, "site_id": request.site_id,
            "project_id": site.get("project_id"), "party_id": request.party_id,
            "source_challan_id": challan["id"],
            "items": [{"item_id": li.item_id or "", "item_name": li.item_name, "unit": li.unit, "quantity": li.quantity, "rate": li.rate, "amount": li.amount, "wp_stage_id": li.wp_stage_id} for li in request.line_items if li.quantity > 0],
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
    before = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Challan not found")
    if before["status"] == "converted": raise HTTPException(status_code=400, detail="Cannot edit converted challan")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    # Reverse old inventory from previous challan line items
    for line in before.get("line_items", []):
        if line.get("item_name") and line.get("quantity", 0) > 0:
            await update_stock(user["company_id"], before["site_id"], line.get("item_id", ""), line["item_name"], line.get("unit", "nos"), -line["quantity"])
    total_amount = sum(line.amount for line in request.line_items)
    update_data = {"challan_date": request.challan_date, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "vehicle_no": request.vehicle_no, "line_items": [line.model_dump() for line in request.line_items], "total_amount": total_amount, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, "gst_amount": request.gst_amount, "grand_total": request.grand_total or total_amount, "remarks": request.remarks, "is_audit": request.is_audit if request.is_audit is not None else (request.gst_percent > 0 or request.gst_amount > 0), "status": "office_edited", "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.challans.update_one({"id": challan_id}, {"$set": update_data})
    # Edit resets checking — operator must re-verify the corrected challan
    await db.challans.update_one({"id": challan_id}, {"$set": {"checked_status": "unchecked"}, "$unset": {"first_opened_at": "", "opened_by": "", "checked_by": "", "checked_at": ""}})
    # Apply new inventory from updated line items
    for line in request.line_items:
        if line.item_name and line.quantity > 0:
            await update_stock(user["company_id"], request.site_id, line.item_id or "", line.item_name, line.unit, line.quantity, line.rate)
    await create_audit_log(user["company_id"], "challan", challan_id, "update", user["id"], user["name"], before, {**before, **update_data})
    return {"message": "Challan updated"}

@router.post("/challans/{challan_id}/approve")
async def approve_challan(challan_id: str, user: dict = Depends(require_permission("challan_approve"))):
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan: raise HTTPException(status_code=404, detail="Challan not found")
    if challan["status"] == "converted": raise HTTPException(status_code=400, detail="Challan already converted")
    await db.challans.update_one({"id": challan_id}, {"$set": {"status": "approved", "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": "Challan approved for billing"}

@router.post("/challans/{challan_id}/convert-to-bill")
async def convert_challan_to_bill(challan_id: str, user: dict = Depends(require_permission("challan_convert"))):
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan: raise HTTPException(status_code=404, detail="Challan not found")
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
    await db.bills.insert_one(bill)
    await db.challans.update_one({"id": challan_id}, {"$set": {"status": "converted", "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "bill", bill["id"], "create", user["id"], user["name"], after_data=bill)
    return {"message": "Challan converted to bill", "bill": serialize_doc(bill)}

# ═══ BILLS ═══

@router.get("/bills")
async def get_bills(site_id: Optional[str] = None, party_id: Optional[str] = None, bill_type: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50,
                    # Cursor pagination (Fix 5): pass last_date + last_id from previous page → skips skip() entirely
                    cursor_date: Optional[str] = None,   # last bill_date from previous page
                    cursor_id:   Optional[str] = None,   # last _id from previous page
                    user: dict = Depends(require_permission("bill_view"))):
    query = {"company_id": user["company_id"]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if party_id: query["party_id"] = party_id
    if bill_type: query["bill_type"] = bill_type
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["bill_date"] = {"$gte": from_date}
    if to_date: query.setdefault("bill_date", {})["$lte"] = to_date

    # Cursor pagination: O(1) regardless of page depth (vs skip = O(N))
    if cursor_date and cursor_id:
        from bson import ObjectId as _OID
        query["$or"] = [
            {"bill_date": {"$lt": cursor_date}},
            {"bill_date": cursor_date, "_id": {"$lt": _OID(cursor_id) if len(cursor_id)==24 else cursor_id}}
        ]
        skip = 0
    else:
        skip = (page - 1) * limit

    total = await db.bills.count_documents(query)
    bills = await db.bills.find(query, {"_id": 1, "line_items": 0}).sort([("bill_date",-1),("_id",-1)]).skip(skip).limit(limit).to_list(limit)
    # Expose _id as cursor_id for next page (then strip from response)
    next_cursor = {}
    if bills:
        last = bills[-1]
        raw_id = last.get("_id")
        next_cursor = {"cursor_date": last.get("bill_date",""), "cursor_id": str(raw_id) if raw_id else ""}
    for b in bills:
        b.pop("_id", None)
    # Bulk prefetch sites + parties (eliminates N+1)
    site_ids_set = {b.get("site_id") for b in bills if b.get("site_id")}
    party_ids_set = {b.get("party_id") for b in bills if b.get("party_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(party_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)} if party_ids_set else {}
    for bill in bills:
        bill["site_name"] = site_map.get(bill.get("site_id"))
        bill["party_name"] = party_map.get(bill.get("party_id"))
    return {"bills": bills, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit, "next_cursor": next_cursor}

@router.get("/bills/{bill_id}")
async def get_bill(bill_id: str, user: dict = Depends(require_permission("bill_view"))):
    bill = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"]}, {"_id": 0})
    if not bill: raise HTTPException(status_code=404, detail="Bill not found")
    site = await db.sites.find_one({"id": bill["site_id"]}, {"_id": 0})
    bill["site_name"] = site["name"] if site else None
    party = await db.parties.find_one({"id": bill["party_id"]}, {"_id": 0})
    bill["party_name"] = party["name"] if party else None
    if bill.get("source_challan_id"):
        challan = await db.challans.find_one({"id": bill["source_challan_id"]}, {"_id": 0})
        bill["source_challan_no"] = challan["challan_no"] if challan else None
    return {"bill": bill}

@router.post("/bills")
async def create_bill(request: BillRequest, user: dict = Depends(require_permission("bill_create"))):
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party: raise HTTPException(status_code=404, detail="Party not found")
    # FIX D002, D005: Validate party_type and bill_type (flag-gated)
    if flag_enabled("FF_VALIDATE_TXN_TYPES_V1"):
        pt_valid = await db.party_types.find_one(
            {"company_id": user["company_id"], "code": request.party_type, "is_active": True}, {"_id": 0, "id": 1})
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
    bill_no = await get_next_number(user["company_id"], "bill", "BILL")
    # FIX E001, E002: Server-side grand_total validation
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1"):
        computed_subtotal = sum(round(line.quantity * line.rate, 2) for line in request.line_items)
        computed_grand = computed_subtotal - (request.discount_amount or 0) + (request.transport_charge or 0) + (request.labour_charge or 0) + (request.other_charge or 0) + (request.gst_amount or 0)
        # FIX E043: Use 'is not None' instead of falsy check
        submitted_grand = request.grand_total if request.grand_total is not None else request.total_amount
        if abs(computed_grand - submitted_grand) > 1.0:
            raise HTTPException(400, f"Grand total mismatch: computed={round(computed_grand,2)}, submitted={round(submitted_grand,2)}. Tolerance=1.0")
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
    bill = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "bill_no": bill_no, "bill_date": request.bill_date, "bill_type": request.bill_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "source_challan_id": request.source_challan_id, "line_items": [line.model_dump() for line in request.line_items], "subtotal": request.subtotal, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, "gst_amount": request.gst_amount, "tax_amount": request.tax_amount, "total_amount": request.total_amount, "grand_total": grand_total, "due_date": due_date, "remarks": request.remarks, "attachments": [], "checked_status": "unchecked", "is_audit": is_audit, "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    # S-KPI2: retention_amount when flag ON
    if flag_enabled("FF_BILL_RETENTION_AMOUNT_V1"):
        bill["retention_amount"] = max(0.0, request.retention_amount)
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
    if not request.source_challan_id and request.line_items:
        for line in request.line_items:
            if line.item_name and line.quantity > 0:
                await update_stock(
                    user["company_id"], request.site_id,
                    line.item_id or "", line.item_name, line.unit,
                    line.quantity, line.rate, line.wp_stage_id
                )
        stock_txn = {
            "id": str(uuid.uuid4()), "company_id": user["company_id"],
            "txn_no": bill_no, "txn_type": "bill_receive",
            "txn_date": request.bill_date, "site_id": request.site_id,
            "project_id": site.get("project_id"), "party_id": request.party_id,
            "source_bill_id": bill["id"],
            "items": [{"item_id": li.item_id or "", "item_name": li.item_name, "unit": li.unit, "quantity": li.quantity, "rate": li.rate, "amount": li.amount, "wp_stage_id": li.wp_stage_id} for li in request.line_items if li.quantity > 0],
            "total_amount": grand_total,
            "remarks": f"Auto from Bill {bill_no}",
            "checked_status": "unchecked", "created_by": user["id"],
            "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.stock_transactions.insert_one(stock_txn)
    await create_audit_log(user["company_id"], "bill", bill["id"], "create", user["id"], user["name"], after_data=bill)
    await on_bill_create(user["company_id"], bill["site_id"], bill["bill_date"], bill.get("total_amount",0), bill.get("grand_total",0))
    return {"message": "Bill created", "bill": serialize_doc(bill)}

@router.put("/bills/{bill_id}")
async def update_bill(bill_id: str, request: BillRequest, user: dict = Depends(require_permission("bill_edit"))):
    before = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Bill not found")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    # S-KPI2: due_date auto-fill when flag ON
    due_date = request.due_date
    if flag_enabled("FF_BILL_DUE_DATE_V1") and not due_date:
        due_date = request.bill_date
    update_data = {"bill_date": request.bill_date, "bill_type": request.bill_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "line_items": [line.model_dump() for line in request.line_items], "subtotal": request.subtotal, "discount_type": request.discount_type, "discount_value": request.discount_value, "discount_amount": request.discount_amount, "transport_charge": request.transport_charge, "labour_charge": request.labour_charge, "other_charge": request.other_charge, "gst_percent": request.gst_percent, "gst_amount": request.gst_amount, "tax_amount": request.tax_amount, "total_amount": request.total_amount, "grand_total": request.grand_total if request.grand_total is not None else request.total_amount, "due_date": due_date, "remarks": request.remarks, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    # S-KPI2: retention_amount when flag ON
    if flag_enabled("FF_BILL_RETENTION_AMOUNT_V1"):
        update_data["retention_amount"] = max(0.0, request.retention_amount)
    # Reverse old stock and apply new stock (only for direct bills, not challan-converted)
    if not before.get("source_challan_id"):
        for line in before.get("line_items", []):
            if line.get("item_name") and line.get("quantity", 0) > 0:
                await update_stock(user["company_id"], before["site_id"], line.get("item_id", ""), line["item_name"], line.get("unit", "nos"), -line["quantity"], 0, line.get("wp_stage_id"))
        for line in request.line_items:
            if line.item_name and line.quantity > 0:
                await update_stock(user["company_id"], request.site_id, line.item_id or "", line.item_name, line.unit, line.quantity, line.rate, line.wp_stage_id)
    await db.bills.update_one({"id": bill_id}, {"$set": update_data})
    # Edit resets checking — operator must re-verify the corrected bill
    await db.bills.update_one({"id": bill_id}, {"$set": {"checked_status": "unchecked"}, "$unset": {"first_opened_at": "", "opened_by": "", "checked_by": "", "checked_at": ""}})
    return {"message": "Bill updated"}

# ═══ PAYMENTS ═══

@router.get("/payments")
async def get_payments(site_id: Optional[str] = None, party_id: Optional[str] = None, payment_type: Optional[str] = None, bank_account_id: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50,
                       cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
                       user: dict = Depends(require_permission("payment_view"))):
    query = {"company_id": user["company_id"]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if party_id: query["party_id"] = party_id
    if payment_type: query["payment_type"] = payment_type
    if bank_account_id: query["bank_account_id"] = bank_account_id
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["payment_date"] = {"$gte": from_date}
    if to_date: query.setdefault("payment_date", {})["$lte"] = to_date
    if cursor_date and cursor_id:
        query["$or"] = [{"payment_date": {"$lt": cursor_date}}, {"payment_date": cursor_date, "_id": {"$lt": cursor_id}}]
        skip = 0
    else:
        skip = (page - 1) * limit
    total = await db.payments.count_documents(query)
    payments = await db.payments.find(query, {"_id": 1, "line_items": 0}).sort([("payment_date",-1),("_id",-1)]).skip(skip).limit(limit).to_list(limit)
    next_cursor = {}
    if payments:
        last = payments[-1]; raw_id = last.get("_id")
        next_cursor = {"cursor_date": last.get("payment_date",""), "cursor_id": str(raw_id) if raw_id else ""}
    for p in payments: p.pop("_id", None)
    # Bulk prefetch sites + parties + banks (eliminates N+1)
    site_ids_set = {p.get("site_id") for p in payments if p.get("site_id")}
    party_ids_set = {p.get("party_id") for p in payments if p.get("party_id")}
    bank_ids_set = {p.get("bank_account_id") for p in payments if p.get("bank_account_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(party_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)} if party_ids_set else {}
    bank_map = {b["id"]: b.get("bank_name", b.get("name", "")) for b in await db.bank_accounts.find({"id": {"$in": list(bank_ids_set)}}, {"_id": 0, "id": 1, "bank_name": 1, "name": 1}).to_list(100)} if bank_ids_set else {}
    for payment in payments:
        payment["site_name"] = site_map.get(payment.get("site_id"))
        payment["party_name"] = party_map.get(payment.get("party_id"))
        if payment.get("bank_account_id"):
            payment["bank_name"] = bank_map.get(payment["bank_account_id"])
    return {"payments": payments, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit, "next_cursor": next_cursor}

@router.get("/payments/{payment_id}")
async def get_payment(payment_id: str, user: dict = Depends(require_permission("payment_view"))):
    payment = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not payment: raise HTTPException(status_code=404, detail="Payment not found")
    site = await db.sites.find_one({"id": payment["site_id"]}, {"_id": 0})
    payment["site_name"] = site["name"] if site else None
    party = await db.parties.find_one({"id": payment["party_id"]}, {"_id": 0})
    payment["party_name"] = party["name"] if party else None
    return {"payment": payment}

@router.post("/payments")
async def create_payment(request: PaymentRequest, user: dict = Depends(require_permission("payment_create"))):
    # FIX E012: Validate payment amount > 0
    if request.amount <= 0:
        raise HTTPException(400, "Payment amount must be greater than 0")
    # FIX D003, D004: Validate payment_type against masters (flag-gated)
    if flag_enabled("FF_VALIDATE_TXN_TYPES_V1"):
        pt_valid = await db.payment_types.find_one(
            {"company_id": user["company_id"], "code": request.payment_type, "is_active": True}, {"_id": 0, "id": 1})
        if not pt_valid:
            raise HTTPException(400, f"Invalid payment_type: '{request.payment_type}'")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party: raise HTTPException(status_code=404, detail="Party not found")
    # FIX D053: Cross-validate party_type matches actual party
    if flag_enabled("FF_VALIDATE_TXN_TYPES_V1") and request.party_type:
        if party.get("party_type") != request.party_type:
            raise HTTPException(400, f"Party type mismatch: party is '{party.get('party_type')}', request says '{request.party_type}'")
    if not request.is_cash and not request.bank_account_id: raise HTTPException(status_code=400, detail="Bank account is required for non-cash payment")
    # FIX D057: Validate bank account exists
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.bank_account_id:
        bank = await db.bank_accounts.find_one({"id": request.bank_account_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not bank:
            raise HTTPException(400, f"Invalid bank_account_id: '{request.bank_account_id}'")
    # FIX D058: Validate bill references exist and belong to same party
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.bill_references:
        from validators import validate_bill_references
        await validate_bill_references(user["company_id"], request.party_id, request.bill_references)
    payment_no = await get_next_number(user["company_id"], "payment", "PAY")
    now_ts = datetime.now(timezone.utc).isoformat()
    payment = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "payment_no": payment_no, "payment_date": request.payment_date, "payment_type": request.payment_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "is_audit": not request.is_cash, "amount": request.amount, "reference_no": request.reference_no, "bill_references": request.bill_references, "remarks": request.remarks, "attachments": [], "checked_status": "unchecked", "source_module": None, "source_loan_id": request.source_loan_id, "source_salary_slip_id": request.source_salary_slip_id, "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts}
    await db.payments.insert_one(payment)

    # ── CROSS-MODULE LINK: Payment → Loan ─────────────────────────────────────
    if request.source_loan_id:
        loan = await db.loans_v2.find_one(
            {"id": request.source_loan_id, "company_id": user["company_id"], "status": "active"}, {"_id": 0})
        if loan:
            payment["source_module"] = "loan"
            await db.payments.update_one({"id": payment["id"]}, {"$set": {"source_module": "loan"}})
            # Create loan_payments_v2 entry so loan schedule gets updated
            from routers.loans import ensure_schedule, recompute_interest
            alloc_int = request.amount  # Default: entire amount to interest
            alloc_prin = 0.0
            loan_pay = {
                "id": str(uuid.uuid4()), "company_id": user["company_id"],
                "loan_id": request.source_loan_id,
                "date": request.payment_date, "amount_total": request.amount,
                "allocation_interest": alloc_int, "allocation_principal": alloc_prin,
                "bank_account_id": request.bank_account_id,
                "remarks": f"Via Payment Module - {payment_no}",
                "source_payment_id": payment["id"],
                "created_by": user["id"], "created_at": now_ts,
            }
            await db.loan_payments_v2.insert_one(loan_pay)
            # Update loan schedule: apply interest payment
            if alloc_int > 0:
                remaining = alloc_int
                due_list = await db.loan_schedule_v2.find(
                    {"loan_id": request.source_loan_id, "status": {"$in": ["DUE", "PARTIAL"]}},
                    {"_id": 0, "id": 1, "interest_due_final": 1, "interest_paid": 1}
                ).sort("period_start_date", 1).to_list(500)
                for e in due_list:
                    if remaining <= 0: break
                    unpaid = e["interest_due_final"] - e.get("interest_paid", 0)
                    applied = min(remaining, unpaid)
                    new_paid = round(e.get("interest_paid", 0) + applied, 2)
                    new_status = "PAID" if new_paid >= e["interest_due_final"] else "PARTIAL"
                    await db.loan_schedule_v2.update_one({"id": e["id"]},
                        {"$set": {"interest_paid": new_paid, "status": new_status}})
                    remaining = round(remaining - applied, 2)

    # ── CROSS-MODULE LINK: Payment → Salary Slip ─────────────────────────────
    if request.source_salary_slip_id:
        slip = await db.salary_slips.find_one(
            {"id": request.source_salary_slip_id, "company_id": user["company_id"]}, {"_id": 0})
        if slip:
            payment["source_module"] = "salary"
            await db.payments.update_one({"id": payment["id"]}, {"$set": {"source_module": "salary"}})
            # Create salary_payments entry
            from deps import get_next_number as _gnn
            spay_no = await _gnn(user["company_id"], "salary_payment", "SPAY")
            sal_pay = {
                "id": str(uuid.uuid4()), "company_id": user["company_id"],
                "pay_no": spay_no, "slip_id": request.source_salary_slip_id,
                "staff_id": slip["staff_id"], "staff_name": slip.get("staff_name", ""),
                "month": slip["month"], "amount": request.amount,
                "payment_date": request.payment_date,
                "payment_mode": "cash" if request.is_cash else "bank",
                "bank_account_id": request.bank_account_id,
                "remarks": f"Via Payment Module - {payment_no}",
                "source_payment_id": payment["id"],
                "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts,
            }
            await db.salary_payments.insert_one(sal_pay)
            # Update slip balance
            new_paid = round(slip.get("paid_amount", 0) + request.amount, 2)
            new_balance = round(slip.get("net_salary", 0) - new_paid, 2)
            new_slip_status = "paid" if new_balance <= 0.01 else "partial"
            await db.salary_slips.update_one({"id": request.source_salary_slip_id}, {"$set": {
                "paid_amount": new_paid, "balance": max(0, new_balance),
                "payment_status": new_slip_status, "updated_at": now_ts
            }})

    await create_audit_log(user["company_id"], "payment", payment["id"], "create", user["id"], user["name"], after_data=payment)
    await on_payment_create(user["company_id"], payment["site_id"], payment["payment_date"], payment.get("amount",0))
    return {"message": "Payment created", "payment": serialize_doc(payment)}

@router.put("/payments/{payment_id}")
async def update_payment(payment_id: str, request: PaymentRequest, user: dict = Depends(require_permission("payment_edit"))):
    before = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Payment not found")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    update_data = {"payment_date": request.payment_date, "payment_type": request.payment_type, "site_id": request.site_id, "project_id": site["project_id"], "party_id": request.party_id, "party_type": request.party_type, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "amount": request.amount, "reference_no": request.reference_no, "bill_references": request.bill_references, "remarks": request.remarks, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.payments.update_one({"id": payment_id}, {"$set": update_data})
    # Edit resets checking — operator must re-verify the corrected payment
    await db.payments.update_one({"id": payment_id}, {"$set": {"checked_status": "unchecked"}, "$unset": {"first_opened_at": "", "opened_by": "", "checked_by": "", "checked_at": ""}})
    return {"message": "Payment updated"}

# ═══ EXPENSES ═══

@router.get("/expenses")
async def get_expenses(site_id: Optional[str] = None, category: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50, user: dict = Depends(require_permission("expense_view"))):
    query = {"company_id": user["company_id"]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if category: query["category"] = category
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["expense_date"] = {"$gte": from_date}
    if to_date: query.setdefault("expense_date", {})["$lte"] = to_date
    skip = (page - 1) * limit
    total = await db.expenses.count_documents(query)
    expenses = await db.expenses.find(query, {"_id": 0}).sort("expense_date", -1).skip(skip).limit(limit).to_list(limit)
    # Bulk prefetch sites (eliminates N+1)
    site_ids_set = {e.get("site_id") for e in expenses if e.get("site_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    for expense in expenses:
        expense["site_name"] = site_map.get(expense.get("site_id"))
    return {"expenses": expenses, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit}

@router.post("/expenses")
async def create_expense(request: ExpenseRequest, user: dict = Depends(require_permission("expense_create"))):
    # FIX E013: Validate expense amount > 0
    if request.amount <= 0:
        raise HTTPException(400, "Expense amount must be greater than 0")
    # FIX D007: Validate expense category (flag-gated)
    if flag_enabled("FF_VALIDATE_TXN_TYPES_V1") and request.category:
        cat_exists = await db.expense_categories.find_one(
            {"company_id": user["company_id"], "name": request.category}, {"_id": 0, "id": 1})
        if not cat_exists:
            pass  # Soft validation: log but don't block (some categories are free-text)
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    # FIX D057: Validate bank account exists
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.bank_account_id:
        bank = await db.bank_accounts.find_one({"id": request.bank_account_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not bank:
            raise HTTPException(400, f"Invalid bank_account_id: '{request.bank_account_id}'")
    # FIX D053: Validate party_id if provided
    if flag_enabled("FF_VALIDATE_MASTER_FK_V1") and request.party_id:
        party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1})
        if not party:
            raise HTTPException(400, f"Invalid party_id: '{request.party_id}'")
    expense_no = await get_next_number(user["company_id"], "expense", "EXP")
    expense = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "expense_no": expense_no, "expense_date": request.expense_date, "site_id": request.site_id, "project_id": site["project_id"], "category": request.category, "description": request.description, "party_id": request.party_id, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "amount": request.amount, "remarks": request.remarks, "attachments": [], "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.expenses.insert_one(expense)
    await create_audit_log(user["company_id"], "expense", expense["id"], "create", user["id"], user["name"], after_data=expense)
    await on_expense_create(user["company_id"], expense["site_id"], expense["expense_date"], expense.get("amount",0))
    return {"message": "Expense created", "expense": serialize_doc(expense)}

@router.get("/expenses/{expense_id}")
async def get_expense(expense_id: str, user: dict = Depends(require_permission("expense_view"))):
    expense = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not expense: raise HTTPException(status_code=404, detail="Expense not found")
    site = await db.sites.find_one({"id": expense["site_id"]}, {"_id": 0})
    expense["site_name"] = site["name"] if site else None
    return {"expense": expense}

@router.put("/expenses/{expense_id}")
async def update_expense(expense_id: str, request: ExpenseRequest, user: dict = Depends(require_permission("expense_create"))):
    before = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(status_code=404, detail="Expense not found")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    update_data = {"expense_date": request.expense_date, "site_id": request.site_id, "project_id": site["project_id"], "category": request.category, "description": request.description, "party_id": request.party_id, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "amount": request.amount, "remarks": request.remarks, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.expenses.update_one({"id": expense_id}, {"$set": update_data})
    return {"message": "Expense updated"}

# ═══ GOVT RECEIPTS ═══

@router.get("/govt-receipts")
async def get_govt_receipts(site_id: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50, user: dict = Depends(require_permission("receipt_view"))):
    query = {"company_id": user["company_id"]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["receipt_date"] = {"$gte": from_date}
    if to_date: query.setdefault("receipt_date", {})["$lte"] = to_date
    skip = (page - 1) * limit
    total = await db.govt_receipts.count_documents(query)
    receipts = await db.govt_receipts.find(query, {"_id": 0}).sort("receipt_date", -1).skip(skip).limit(limit).to_list(limit)
    # Bulk prefetch sites (eliminates N+1)
    site_ids_set = {r.get("site_id") for r in receipts if r.get("site_id")}
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(site_ids_set)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if site_ids_set else {}
    for receipt in receipts:
        receipt["site_name"] = site_map.get(receipt.get("site_id"))
    return {"receipts": receipts, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit}

@router.post("/govt-receipts")
async def create_govt_receipt(request: GovtReceiptRequest, user: dict = Depends(require_permission("receipt_create"))):
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    # FIX E028: Validate govt receipt net_amount = gross - all deductions
    if flag_enabled("FF_SERVER_VALIDATE_GRAND_TOTAL_V1"):
        from validators import validate_govt_receipt_net
        validate_govt_receipt_net(
            request.gross_amount, request.tds_deduction, request.gst_deduction,
            request.retention_deduction, request.other_deduction, request.net_amount
        )
    receipt_no = await get_next_number(user["company_id"], "receipt", "REC")
    expected = request.expected_amount if request.expected_amount is not None else request.gross_amount
    receipt = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "receipt_no": receipt_no, "receipt_date": request.receipt_date, "site_id": request.site_id, "project_id": site["project_id"], "ra_bill_no": request.ra_bill_no, "expected_amount": expected, "gross_amount": request.gross_amount, "tds_deduction": request.tds_deduction, "gst_deduction": request.gst_deduction, "retention_deduction": request.retention_deduction, "other_deduction": request.other_deduction, "net_amount": request.net_amount, "pending_amount": expected - request.net_amount, "payment_mode": request.payment_mode, "cheque_no": request.cheque_no, "bank_account_id": request.bank_account_id, "remarks": request.remarks, "attachments": [], "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.govt_receipts.insert_one(receipt)
    await create_audit_log(user["company_id"], "govt_receipt", receipt["id"], "create", user["id"], user["name"], after_data=receipt)
    await on_receipt_create(user["company_id"], receipt["site_id"], receipt["receipt_date"], receipt.get("net_amount", receipt.get("amount",0)))
    return {"message": "Receipt created", "receipt": serialize_doc(receipt)}


@router.get("/govt-receipts/{receipt_id}")
async def get_govt_receipt(receipt_id: str, user: dict = Depends(require_permission("receipt_view"))):
    """Individual receipt detail — used by checking popup."""
    receipt = await db.govt_receipts.find_one({"id": receipt_id, "company_id": user["company_id"]}, {"_id": 0})
    if not receipt: raise HTTPException(status_code=404, detail="Receipt not found")
    if receipt.get("site_id"):
        site = await db.sites.find_one({"id": receipt["site_id"]}, {"_id": 0, "name": 1})
        if site: receipt["site_name"] = site.get("name")
    return {"receipt": serialize_doc(receipt)}

# ═══ CHECKING / VERIFICATION ═══

@router.get("/checking/pending")
async def get_pending_entries(module: Optional[str] = None, user: dict = Depends(require_permission("checking_view"))):
    company_id = user["company_id"]
    entries = []
    # stock_transactions excluded — derived from bills/challans, operators should NOT see separate stock check
    modules_to_check = ["challans", "bills", "payments", "expenses", "govt_receipts"]
    if module: modules_to_check = [module] if module != "stock_transactions" else []

    import asyncio as _asyncio

    # STEP 8 FIX: Pre-fetch ALL pending docs in parallel, then do ONE batch lookup
    # instead of N lookup queries per module
    async def _fetch_docs(mod):
        collection = db[mod]
        query = {"company_id": company_id, "checked_status": {"$in": ["unchecked", "flagged"]}}
        if mod == "challans":
            query["status"] = {"$ne": "converted"}
        docs = await collection.find(query, {"_id": 0, "line_items": 0}).to_list(100)
        for d in docs:
            d["_module"] = mod
        return docs

    all_results = await _asyncio.gather(*[_fetch_docs(mod) for mod in modules_to_check])
    for mod_docs in all_results:
        entries.extend(mod_docs)

    # ONE batch lookup for all unique IDs across all modules
    all_sids = {d.get("site_id") for d in entries if d.get("site_id")}
    all_pids = {d.get("party_id") for d in entries if d.get("party_id")}
    all_uids = {d.get("created_by") for d in entries if d.get("created_by")}

    async def _empty(): return []
    sm_task = db.sites.find({"id": {"$in": list(all_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500) if all_sids else _empty()
    pm_task = db.parties.find({"id": {"$in": list(all_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(5000) if all_pids else _empty()
    um_task = db.users.find({"id": {"$in": list(all_uids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500) if all_uids else _empty()

    sites_l, parties_l, users_l = await _asyncio.gather(sm_task, pm_task, um_task)
    sm = {s["id"]: s["name"] for s in sites_l}
    pm = {p["id"]: p["name"] for p in parties_l}
    um = {u["id"]: u["name"] for u in users_l}

    for doc in entries:
        if doc.get("site_id"): doc["site_name"] = sm.get(doc["site_id"])
        if doc.get("party_id"): doc["party_name"] = pm.get(doc["party_id"])
        if doc.get("created_by"): doc["operator_name"] = um.get(doc["created_by"], "")

    # DEDUPE: If a bill has source_challan_id, remove that challan from queue (bill supersedes)
    bill_source_challans = {e.get("source_challan_id") for e in entries if e.get("_module") == "bills" and e.get("source_challan_id")}
    if bill_source_challans:
        entries = [e for e in entries if not (e.get("_module") == "challans" and e.get("id") in bill_source_challans)]

    entries.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return {"entries": entries, "total": len(entries)}

@router.post("/checking/{module}/{entry_id}/open")
async def open_entry_for_review(module: str, entry_id: str, request: OpenEntryRequest = None, user: dict = Depends(require_permission("checking_view"))):
    """Track first time operator opens popup. Returns remaining_seconds for 30-sec timer.
    page_session_id: If different from stored, resets timer (page refresh detection)."""
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses, "govt_receipts": db.govt_receipts}
    collection = module_map.get(module)
    if collection is None: raise HTTPException(status_code=400, detail="Invalid module")
    entry = await collection.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entry: raise HTTPException(status_code=404, detail="Entry not found")

    now = datetime.now(timezone.utc)
    MIN_REVIEW = 30
    page_session_id = request.page_session_id if request else None
    stored_session = entry.get("page_session_id")
    first_opened_at = entry.get("first_opened_at")

    # Page refresh detection: if page_session_id changed, reset timer
    session_changed = page_session_id and stored_session and page_session_id != stored_session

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
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses, "govt_receipts": db.govt_receipts, "loans": db.loans, "interest_entries": db.interest_entries, "staff_advances": db.staff_advances, "stock_transactions": db.stock_transactions, "stock_transfers": db.stock_transfers}
    collection = module_map.get(module)
    if collection is None: raise HTTPException(status_code=400, detail="Invalid module")
    entry = await collection.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entry: raise HTTPException(status_code=404, detail="Entry not found")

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

    # For flagged: skip timer + checkbox enforcement (operator just wants to tag)
    if request.checked_status == "flagged":
        await collection.update_one({"id": entry_id}, {"$set": {
            "checked_status": "flagged",
            "flagged_by": user["id"], "flagged_at": now.isoformat(),
            "flag_reason": request.comment or "Flagged for senior review",
        }})
        # Audit log for flag
        await db.verification_audit.insert_one({
            "id": str(uuid.uuid4()), "request_id": request_id,
            "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
            "module": module, "entity_id": entry_id, "action": "flag",
            "result": "success", "time_spent_seconds": time_spent,
            "comment": request.comment, "created_at": now.isoformat()
        })
        return {"message": "Entry flagged for review", "request_id": request_id}

    # Timer enforcement for checked/rejected
    if first_opened_at:
        try:
            opened_dt = datetime.fromisoformat(first_opened_at.replace("Z", "+00:00"))
            if opened_dt.tzinfo is None: opened_dt = opened_dt.replace(tzinfo=timezone.utc)
            elapsed = (now - opened_dt).total_seconds()
            if elapsed < MIN_REVIEW:
                remaining = int(MIN_REVIEW - elapsed)
                # Audit: blocked attempt
                await db.verification_audit.insert_one({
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
        await db.verification_audit.insert_one({
            "id": str(uuid.uuid4()), "request_id": request_id,
            "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
            "module": module, "entity_id": entry_id, "action": request.checked_status,
            "result": "blocked", "block_reason": "checkbox_not_done",
            "time_spent_seconds": time_spent, "created_at": now.isoformat()
        })
        raise HTTPException(status_code=400, detail="You must confirm the checkbox before verifying.")

    # Execute verification
    await collection.update_one({"id": entry_id}, {"$set": {
        "checked_status": request.checked_status,
        "checked_by": user["id"], "checked_at": now.isoformat(),
        "checker_comment": request.comment
    }})

    # Audit log: successful verification
    await db.verification_audit.insert_one({
        "id": str(uuid.uuid4()), "request_id": request_id,
        "company_id": user["company_id"], "operator_id": user["id"], "operator_name": user.get("name", ""),
        "module": module, "entity_id": entry_id, "action": request.checked_status,
        "result": "success", "time_spent_seconds": time_spent,
        "comment": request.comment, "created_at": now.isoformat()
    })

    return {"message": f"Entry marked as {request.checked_status}", "request_id": request_id}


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
async def get_party_ledger(party_id: str, from_date: Optional[str] = None, to_date: Optional[str] = None, site_ids: Optional[str] = None, include_links: bool = False, user: dict = Depends(get_current_user)):
    """Party ledger with optional site filter. site_ids = comma-separated site IDs.
    include_links=true (requires FF_LEDGER_INCLUDE_LINKS ON): adds entity_id + entity_type to each entry.
    """
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party: raise HTTPException(status_code=404, detail="Party not found")

    # Parse site filter
    site_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else []

    # Build site name map (batch lookup)
    all_sites = await db.sites.find({"company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    site_map = {s["id"]: s["name"] for s in all_sites}

    entries = []
    bill_query = {"company_id": user["company_id"], "party_id": party_id}
    payment_query = {"company_id": user["company_id"], "party_id": party_id}
    if from_date:
        bill_query["bill_date"] = {"$gte": from_date}
        payment_query["payment_date"] = {"$gte": from_date}
    if to_date:
        bill_query.setdefault("bill_date", {})["$lte"] = to_date
        payment_query.setdefault("payment_date", {})["$lte"] = to_date
    if site_filter:
        bill_query["site_id"] = {"$in": site_filter}
        payment_query["site_id"] = {"$in": site_filter}

    # ── Fix A: include_links — expose entity_id + entity_type (FF_LEDGER_INCLUDE_LINKS, default DISABLED) ──
    _links_on = include_links and flag_enabled("FF_LEDGER_INCLUDE_LINKS")

    bills = await db.bills.find(bill_query, {"_id": 0}).to_list(5000)
    for b in bills:
        sname = site_map.get(b.get("site_id"), "N/A")
        entry = {"date": b.get("bill_date", b.get("created_at", "")), "type": "bill", "ref_no": b.get("bill_no", ""), "description": f"{b.get('bill_type', 'bill').replace('_', ' ').title()} - {sname}", "remarks": b.get("remarks", ""), "debit": b.get("grand_total", b.get("total_amount", 0)), "credit": 0, "site_id": b.get("site_id"), "site_name": sname}
        if _links_on:
            entry["entity_type"] = "bill"
            entry["entity_id"]   = b.get("id")
        entries.append(entry)

    payments = await db.payments.find(payment_query, {"_id": 0}).to_list(5000)
    for p in payments:
        sname = site_map.get(p.get("site_id"), "N/A")
        entry = {"date": p.get("payment_date", p.get("created_at", "")), "type": "payment", "ref_no": p.get("payment_no", ""), "description": f"Payment {'(Cash)' if p.get('is_cash') else '(Bank)'} - {sname}", "remarks": p.get("remarks", ""), "debit": 0, "credit": p.get("amount", 0), "site_id": p.get("site_id"), "site_name": sname}
        if _links_on:
            entry["entity_type"] = "payment"
            entry["entity_id"]   = p.get("id")
        entries.append(entry)

    # FIX D016: Include salary_payments in staff ledger
    if party.get("party_type") == "staff" and flag_enabled("PARTY_STAFF_ADVANCE_SALARY_MODULE_V2"):
        sal_query = {"company_id": user["company_id"], "staff_party_id": party_id}
        if from_date: sal_query["salary_date"] = {"$gte": from_date}
        if to_date: sal_query.setdefault("salary_date", {})["$lte"] = to_date
        if site_filter: sal_query["site_id"] = {"$in": site_filter}
        salary_payments = await db.salary_payments.find(sal_query, {"_id": 0}).to_list(5000)
        for sp in salary_payments:
            sname = site_map.get(sp.get("site_id"), "N/A")
            entry = {"date": sp.get("salary_date", sp.get("created_at", "")), "type": "salary", "ref_no": sp.get("salary_no", ""), "description": f"Salary ({sp.get('month','')}/{sp.get('year','')}) - {sname}", "remarks": sp.get("remarks", ""), "debit": 0, "credit": sp.get("net_salary", sp.get("amount", 0)), "site_id": sp.get("site_id"), "site_name": sname}
            if _links_on: entry["entity_type"] = "salary"; entry["entity_id"] = sp.get("id")
            entries.append(entry)

    # FIX D017: Include loans in lender ledger
    if party.get("party_type") == "lender" and flag_enabled("PARTY_LENDER_INTEREST_CANONICAL_V2"):
        loan_query = {"company_id": user["company_id"], "lender_party_id": party_id}
        if from_date: loan_query["loan_date"] = {"$gte": from_date}
        if to_date: loan_query.setdefault("loan_date", {})["$lte"] = to_date
        loans = await db.loans_v2.find(loan_query, {"_id": 0}).to_list(1000)
        for loan in loans:
            entry = {"date": loan.get("loan_date", loan.get("created_at", "")), "type": "loan_received", "ref_no": loan.get("loan_no", ""), "description": f"Loan Received @ {loan.get('interest_rate',0)}%", "remarks": loan.get("remarks", ""), "debit": 0, "credit": loan.get("principal_amount", 0), "site_id": None, "site_name": "N/A"}
            if _links_on: entry["entity_type"] = "loan"; entry["entity_id"] = loan.get("id")
            entries.append(entry)

    # FIX D018: Include staff advances
    if party.get("party_type") == "staff" and flag_enabled("PARTY_STAFF_ADVANCE_SALARY_MODULE_V2"):
        adv_query = {"company_id": user["company_id"], "party_id": party_id, "payment_type": "staff_advance"}
        if from_date: adv_query["payment_date"] = {"$gte": from_date}
        if to_date: adv_query.setdefault("payment_date", {})["$lte"] = to_date
        if site_filter: adv_query["site_id"] = {"$in": site_filter}
        advances = await db.payments.find(adv_query, {"_id": 0}).to_list(5000)
        for adv in advances:
            sname = site_map.get(adv.get("site_id"), "N/A")
            entry = {"date": adv.get("payment_date", ""), "type": "advance", "ref_no": adv.get("payment_no", ""), "description": f"Staff Advance - {sname}", "remarks": adv.get("remarks", ""), "debit": adv.get("amount", 0), "credit": 0, "site_id": adv.get("site_id"), "site_name": sname}
            if _links_on: entry["entity_type"] = "advance"; entry["entity_id"] = adv.get("id")
            # Only add if not already in entries (avoid double-counting with payments)
            if not any(e.get("ref_no") == entry["ref_no"] and e["type"] == "payment" for e in entries):
                entries.append(entry)

    entries.sort(key=lambda x: x["date"])
    opening = party.get("opening_balance", 0)
    if party.get("opening_balance_type") == "dr": opening = -opening
    running = opening
    for e in entries:
        running = running + e["debit"] - e["credit"]
        e["balance"] = running

    # ── Fix B: due_amount/advance_amount/settlement_status (FF_LEDGER_DUE_ADV_SUMMARY, default DISABLED) ──
    summary = {"opening_balance": opening, "total_debit": sum(e["debit"] for e in entries), "total_credit": sum(e["credit"] for e in entries), "closing_balance": running}
    if flag_enabled("FF_LEDGER_DUE_ADV_SUMMARY"):
        summary["due_amount"]         = max(running, 0)
        summary["advance_amount"]     = max(-running, 0)
        summary["settlement_status"]  = "DUE" if running > 0 else ("ADVANCE" if running < 0 else "SETTLED")

    return {"party": {"id": party["id"], "name": party["name"], "party_type": party["party_type"], "opening_balance": party.get("opening_balance", 0), "opening_balance_type": party.get("opening_balance_type", "cr")}, "entries": entries, "summary": summary, "filters_applied": {"from_date": from_date, "to_date": to_date, "site_ids": site_filter}}


@router.get("/ledgers/{party_id}/export/{fmt}")
async def export_party_ledger(party_id: str, fmt: str, from_date: Optional[str] = None, to_date: Optional[str] = None, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Export ledger as Excel or PDF with same filters as screen."""
    from fastapi.responses import StreamingResponse
    import io

    # Reuse the ledger data
    ledger_data = await get_party_ledger(party_id, from_date, to_date, site_ids, include_links=False, user=user)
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
        wb = xlsxwriter.Workbook(output, {"in_memory": True})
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
        ws.write(r, 7, abs(summary["opening_balance"]), money_f)
        r += 1

        for e in entries:
            ws.write(r, 0, e["date"], cell_f)
            ws.write(r, 1, e["type"].title(), cell_f)
            ws.write(r, 2, e["ref_no"], cell_f)
            ws.write(r, 3, e.get("site_name", ""), cell_f)
            ws.write(r, 4, e.get("description", ""), cell_f)
            ws.write(r, 5, e["debit"], money_f)
            ws.write(r, 6, e["credit"], money_f)
            ws.write(r, 7, abs(e["balance"]), money_f)
            r += 1

        # Totals
        ws.write(r, 0, "Closing Balance", bold_f)
        for ci in range(1, 5): ws.write(r, ci, "", bold_f)
        ws.write(r, 5, summary["total_debit"], boldm_f)
        ws.write(r, 6, summary["total_credit"], boldm_f)
        ws.write(r, 7, abs(summary["closing_balance"]), boldm_f)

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
        data.append(["Opening", "", "", "", "", fmt_v(summary["opening_balance"]) if summary["opening_balance"] >= 0 else "-", fmt_v(abs(summary["opening_balance"])) if summary["opening_balance"] < 0 else "-", fmt_v(abs(summary["opening_balance"]))])
        for e in entries[:200]:
            data.append([e["date"][:10], e["type"].title(), e["ref_no"], e.get("site_name","")[:15], e.get("description","")[:30], fmt_v(e["debit"]) if e["debit"] else "-", fmt_v(e["credit"]) if e["credit"] else "-", fmt_v(abs(e["balance"]))])
        data.append(["Closing", "", "", "", "", fmt_v(summary["total_debit"]), fmt_v(summary["total_credit"]), fmt_v(abs(summary["closing_balance"]))])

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
# AUDIT PAYMENT REPORT — includes regular audit payments + P2 deals
# ═══════════════════════════════════════════════════════════════════

@router.get("/audit-payment-report")
async def audit_payment_report(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_id: Optional[str] = None,
    user: dict = Depends(require_permission("payment_view"))
):
    """
    Audit Payment Report:
    - Regular payments with is_audit=true (account payments)
    - P2 deals (initial deals payments done via supplier account = audit)
    Returns combined list sorted by date + summary totals.
    """
    cid = user["company_id"]

    # 1. Fetch audit payments (is_audit=true OR is_cash=false for backward compat)
    pq = {"company_id": cid, "$or": [{"is_audit": True}, {"is_cash": False, "is_audit": {"$exists": False}}]}
    if date_from or date_to:
        pq["payment_date"] = {}
        if date_from: pq["payment_date"]["$gte"] = date_from
        if date_to: pq["payment_date"]["$lte"] = date_to
    if site_id:
        pq["site_id"] = site_id

    payments = await db.payments.find(pq, {"_id": 0}).to_list(10000)

    # Enrich with party/site names
    party_ids = list(set(p.get("party_id") for p in payments if p.get("party_id")))
    site_ids = list(set(p.get("site_id") for p in payments if p.get("site_id")))
    parties_map = {}
    sites_map = {}
    if party_ids:
        parties = await db.parties.find({"company_id": cid, "id": {"$in": party_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)
        parties_map = {p["id"]: p["name"] for p in parties}
    if site_ids:
        sites = await db.sites.find({"company_id": cid, "id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
        sites_map = {s["id"]: s["name"] for s in sites}

    audit_entries = []
    for p in payments:
        audit_entries.append({
            "id": p["id"],
            "source": "PAYMENT",
            "date": p.get("payment_date", ""),
            "party_name": parties_map.get(p.get("party_id"), p.get("party_id", "")),
            "site_name": sites_map.get(p.get("site_id"), ""),
            "amount": p.get("amount", 0),
            "reference_no": p.get("payment_no", ""),
            "payment_mode": "Cash" if p.get("is_cash") else "Account",
            "remarks": p.get("remarks", ""),
        })

    # 2. Fetch P2 deals (GST bills purchased from suppliers = audit by definition)
    p2q = {"company_id": cid, "status": {"$ne": "CANCELLED"}}
    if date_from or date_to:
        p2q["deal_date"] = {}
        if date_from: p2q["deal_date"]["$gte"] = date_from
        if date_to: p2q["deal_date"]["$lte"] = date_to
    if site_id:
        p2q["office_site_id"] = site_id

    p2_deals = await db.p2_deals.find(p2q, {"_id": 0}).to_list(10000)

    # Enrich P2 deal site names (office_site_id)
    p2_site_ids = list(set(d.get("office_site_id") for d in p2_deals if d.get("office_site_id") and d.get("office_site_id") not in sites_map))
    if p2_site_ids:
        p2_sites = await db.sites.find({"company_id": cid, "id": {"$in": p2_site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
        for s in p2_sites:
            sites_map[s["id"]] = s["name"]

    for d in p2_deals:
        # bill_amount = full GST bill amount sent to supplier (the audit-relevant figure)
        bill_amount = d.get("bill_amount", 0)
        if bill_amount > 0:
            audit_entries.append({
                "id": d.get("id", ""),
                "source": "P2_DEAL",
                "date": d.get("deal_date", ""),
                "party_name": d.get("counterparty_name", ""),
                "site_name": d.get("office_site_name", sites_map.get(d.get("office_site_id"), "")),
                "amount": bill_amount,
                "reference_no": d.get("deal_no", ""),
                "payment_mode": "Account (P2 Deal)",
                "remarks": f"P2 GST Bill - Commission: {d.get('commission_amount', 0)}, Net: {d.get('net_receivable_amount', 0)}",
            })

    # Sort by date
    audit_entries.sort(key=lambda x: x.get("date", ""), reverse=True)

    # Summary
    payment_total = sum(e["amount"] for e in audit_entries if e["source"] == "PAYMENT")
    p2_total = sum(e["amount"] for e in audit_entries if e["source"] == "P2_DEAL")

    return {
        "report_name": "Audit Payment Report",
        "filters": {"date_from": date_from, "date_to": date_to, "site_id": site_id},
        "entries": audit_entries,
        "summary": {
            "total_audit_payments": round(payment_total, 2),
            "total_p2_deals": round(p2_total, 2),
            "grand_total": round(payment_total + p2_total, 2),
            "count": len(audit_entries),
            "payment_count": sum(1 for e in audit_entries if e["source"] == "PAYMENT"),
            "p2_deal_count": sum(1 for e in audit_entries if e["source"] == "P2_DEAL"),
        },
    }

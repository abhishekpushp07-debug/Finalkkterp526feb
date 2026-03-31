"""
Site-to-Site Transfer Engine — Orbital mechanics for materials.
Source site loses mass (stock), gains energy (income).
Destination site gains mass (stock), loses energy (expense).
Company-level: conservation of energy — net zero.

Flow: Create Transfer → Approve → Dispatch (stock OUT source) → Receive (stock IN dest) → Close
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log, update_stock

router = APIRouter(prefix="/api/site-transfers", tags=["Site Transfers"])


class TransferLineItem(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    quantity: float = 0
    base_rate: float = 0
    adjustment_type: str = "none"  # none | depreciation | appreciation
    adjustment_pct: float = 0
    final_rate: float = 0
    amount: float = 0
    wp_stage_id: Optional[str] = None
    base_rate_source: Optional[str] = None
    final_rate_source: str = "auto_adjusted"  # auto_adjusted | manual_override
    # Legacy compat
    rate: float = 0


class SiteTransferRequest(BaseModel):
    transfer_date: str
    source_site_id: str
    destination_site_id: str
    line_items: List[TransferLineItem] = []
    remarks: Optional[str] = None
    vehicle_no: Optional[str] = None


# ── CREATE TRANSFER ──

@router.post("")
async def create_site_transfer(request: SiteTransferRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if request.source_site_id == request.destination_site_id:
        raise HTTPException(status_code=400, detail="Source and destination cannot be the same site")

    src = await db.sites.find_one({"id": request.source_site_id, "company_id": cid}, {"_id": 0})
    dst = await db.sites.find_one({"id": request.destination_site_id, "company_id": cid}, {"_id": 0})
    if not src:
        raise HTTPException(status_code=404, detail="Source site not found")
    if not dst:
        raise HTTPException(status_code=404, detail="Destination site not found")
    if not request.line_items:
        raise HTTPException(status_code=400, detail="At least one item required")

    # VALIDATE: Check source site has enough stock for each item
    # Bulk prefetch all stock at source site
    _all_stock = await db.inventory_stock.find(
        {"company_id": cid, "site_id": request.source_site_id}, {"_id": 0}
    ).to_list(None)
    _stock_by_name = {s.get("item_name", ""): s for s in _all_stock}
    _stock_by_id = {s.get("item_id", ""): s for s in _all_stock if s.get("item_id")}

    stock_errors = []
    for li in request.line_items:
        if li.quantity <= 0:
            stock_errors.append(f"{li.item_name}: quantity must be > 0")
            continue
        stock_record = _stock_by_name.get(li.item_name)
        if not stock_record and li.item_id:
            stock_record = _stock_by_id.get(li.item_id)
        available = stock_record.get("quantity", 0) if stock_record else 0
        if li.quantity > available:
            stock_errors.append(f"{li.item_name}: requested {li.quantity} {li.unit} but only {available} available at {src['name']}")

    if stock_errors:
        raise HTTPException(status_code=400, detail="Insufficient stock at source site: " + "; ".join(stock_errors))

    transfer_no = await get_next_number(cid, "site_transfer", "ST")

    # Compute final rates for each line item
    processed_items = []
    for li in request.line_items:
        # Use final_rate if set, otherwise compute from base_rate + adjustment
        effective_rate = li.final_rate if li.final_rate > 0 else li.rate if li.rate > 0 else li.base_rate
        if effective_rate > 0 and li.adjustment_type != "none" and li.adjustment_pct > 0:
            if li.adjustment_type == "depreciation":
                effective_rate = li.base_rate * (1 - li.adjustment_pct / 100)
            elif li.adjustment_type == "appreciation":
                effective_rate = li.base_rate * (1 + li.adjustment_pct / 100)
        if li.final_rate > 0:
            effective_rate = li.final_rate  # Manual override takes priority
        line_amount = round(li.quantity * effective_rate, 2)
        processed_items.append({
            "item_id": li.item_id, "item_name": li.item_name, "unit": li.unit,
            "quantity": li.quantity,
            "base_rate": li.base_rate or li.rate or effective_rate,
            "adjustment_type": li.adjustment_type, "adjustment_pct": li.adjustment_pct,
            "final_rate": round(effective_rate, 2), "amount": line_amount,
            "base_rate_source": li.base_rate_source or "company_latest_bill",
            "final_rate_source": li.final_rate_source,
            "wp_stage_id": li.wp_stage_id,
        })

    total = sum(li["amount"] for li in processed_items)

    transfer = {
        "id": str(uuid.uuid4()),
        "company_id": cid,
        "transfer_no": transfer_no,
        "transfer_date": request.transfer_date,
        "document_type": "site_to_site",
        "source_site_id": request.source_site_id,
        "source_site_name": src["name"],
        "destination_site_id": request.destination_site_id,
        "destination_site_name": dst["name"],
        "line_items": processed_items,
        "total_amount": total,
        "vehicle_no": request.vehicle_no,
        "remarks": request.remarks,
        "status": "requested",  # requested → approved → dispatched → received → closed
        "challan_id": None,
        "bill_id": None,
        "dispatched_at": None,
        "received_at": None,
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.site_transfers_v2.insert_one(transfer)
    await create_audit_log(cid, "site_transfer", transfer["id"], "create", user["id"], user["name"], after_data={"transfer_no": transfer_no, "source": src["name"], "destination": dst["name"], "total": total})
    return {"message": "Transfer request created", "transfer": serialize_doc(transfer)}


# ── APPROVE ──

@router.post("/{transfer_id}/approve")
async def approve_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    t = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": user["company_id"]}, {"_id": 0})
    if not t:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if t["status"] != "requested":
        raise HTTPException(status_code=400, detail=f"Cannot approve transfer in '{t['status']}' status")

    await db.site_transfers_v2.update_one({"id": transfer_id}, {"$set": {"status": "approved", "approved_by": user["id"], "approved_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "site_transfer", transfer_id, "approve", user["id"], user["name"])
    return {"message": "Transfer approved"}


# ── DISPATCH (Stock OUT from source + create Challan) ──

@router.post("/{transfer_id}/dispatch")
async def dispatch_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    t = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": cid}, {"_id": 0})
    if not t:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if t["status"] not in ("approved", "requested"):
        raise HTTPException(status_code=400, detail=f"Cannot dispatch transfer in '{t['status']}' status")

    # 1. Stock OUT from source site — DO NOT use wp_stage_id (that's destination stage)
    for li in t.get("line_items", []):
        if li.get("item_name") and li.get("quantity", 0) > 0:
            await update_stock(cid, t["source_site_id"], li.get("item_id", ""), li["item_name"], li.get("unit", "nos"), -li["quantity"], 0, None)

    # 2. Create stock transaction (transfer_out)
    txn_no = await get_next_number(cid, "transfer_out", "ST-OUT")
    out_txn = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "txn_no": txn_no, "txn_type": "transfer_out",
        "txn_date": t["transfer_date"],
        "site_id": t["source_site_id"],
        "transfer_id": transfer_id,
        "items": t["line_items"],
        "total_amount": t["total_amount"],
        "remarks": f"Site transfer to {t['destination_site_name']}",
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.stock_transactions.insert_one(out_txn)

    # 3. Create internal Challan (document_type = site_to_site)
    challan_no = await get_next_number(cid, "challan", "CH")
    src_site = await db.sites.find_one({"id": t["source_site_id"]}, {"_id": 0})
    challan = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "challan_no": challan_no,
        "challan_date": t["transfer_date"],
        "document_type": "site_to_site",
        "site_id": t["destination_site_id"],  # Challan belongs to receiving site
        "project_id": None,
        "source_site_id": t["source_site_id"],
        "destination_site_id": t["destination_site_id"],
        "party_id": None, "party_type": "internal",
        "vehicle_no": t.get("vehicle_no"),
        "line_items": t["line_items"],
        "total_amount": t["total_amount"],
        "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
        "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
        "gst_percent": 0, "gst_amount": 0,
        "grand_total": t["total_amount"],
        "remarks": f"Site transfer from {t['source_site_name']} | {t.get('remarks', '')}",
        "transfer_id": transfer_id,
        "attachments": [],
        "status": "submitted",
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.challans.insert_one(challan)

    await db.site_transfers_v2.update_one({"id": transfer_id}, {"$set": {
        "status": "dispatched",
        "challan_id": challan["id"],
        "dispatched_at": datetime.now(timezone.utc).isoformat(),
        "dispatched_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }})
    await create_audit_log(cid, "site_transfer", transfer_id, "dispatch", user["id"], user["name"], after_data={"challan_no": challan_no})
    return {"message": "Transfer dispatched, stock removed from source", "challan_no": challan_no}


# ── RECEIVE (Stock IN to destination + create Bill) ──

@router.post("/{transfer_id}/receive")
async def receive_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    t = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": cid}, {"_id": 0})
    if not t:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if t["status"] != "dispatched":
        raise HTTPException(status_code=400, detail=f"Cannot receive transfer in '{t['status']}' status")

    # 1. Stock IN to destination site
    for li in t.get("line_items", []):
        if li.get("item_name") and li.get("quantity", 0) > 0:
            await update_stock(cid, t["destination_site_id"], li.get("item_id", ""), li["item_name"], li.get("unit", "nos"), li["quantity"], li.get("final_rate", li.get("rate", 0)), li.get("wp_stage_id"))

    # 2. Create stock transaction (transfer_in)
    txn_no = await get_next_number(cid, "transfer_in", "ST-IN")
    in_txn = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "txn_no": txn_no, "txn_type": "transfer_in",
        "txn_date": t["transfer_date"],
        "site_id": t["destination_site_id"],
        "transfer_id": transfer_id,
        "items": t["line_items"],
        "total_amount": t["total_amount"],
        "remarks": f"Site transfer from {t['source_site_name']}",
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.stock_transactions.insert_one(in_txn)

    # 3. Create internal Bill (document_type = site_to_site)
    #    This bill = EXPENSE for destination site (accrual)
    #    This bill = INCOME for source site (accrual)
    bill_no = await get_next_number(cid, "bill", "BILL")
    bill_lines = [{"item_id": li.get("item_id"), "item_name": li["item_name"], "unit": li.get("unit", "nos"), "quantity": li.get("quantity", 0), "rate": li.get("rate", 0), "amount": li.get("amount", 0), "tax_percent": 0, "tax_amount": 0, "total_amount": li.get("amount", 0)} for li in t["line_items"]]
    bill = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "bill_no": bill_no,
        "bill_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "document_type": "site_to_site",
        "bill_type": "site_transfer_bill",
        "site_id": t["destination_site_id"],  # Bill belongs to receiving site (expense)
        "project_id": None,
        "source_site_id": t["source_site_id"],
        "destination_site_id": t["destination_site_id"],
        "party_id": None, "party_type": "internal",
        "source_challan_id": t.get("challan_id"),
        "transfer_id": transfer_id,
        "line_items": bill_lines,
        "subtotal": t["total_amount"],
        "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
        "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
        "gst_percent": 0, "gst_amount": 0, "tax_amount": 0,
        "total_amount": t["total_amount"],
        "grand_total": t["total_amount"],
        "remarks": f"Site transfer from {t['source_site_name']} | Transfer #{t['transfer_no']}",
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.bills.insert_one(bill)

    # 4. Create accounting entries: INCOME for source, COST for destination
    transfer_value = t["total_amount"]
    # Source site INCOME (Income from Other Sources)
    income_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_type": "income_from_transfer",
        "entry_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "site_id": t["source_site_id"], "site_name": t.get("source_site_name", ""),
        "counterpart_site_id": t["destination_site_id"], "counterpart_site_name": t.get("destination_site_name", ""),
        "transfer_id": transfer_id, "transfer_no": t.get("transfer_no", ""),
        "amount": transfer_value,
        "description": f"Income from material transfer to {t.get('destination_site_name', 'destination')}",
        "line_items": [{"item_name": li["item_name"], "quantity": li.get("quantity", 0), "rate": li.get("rate", 0), "amount": li.get("amount", 0)} for li in t["line_items"]],
        "category": "income_from_other_sources",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.transfer_accounting.insert_one(income_entry)

    # Destination site COST (already captured as bill above, but also log accounting entry)
    cost_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_type": "cost_from_transfer",
        "entry_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "site_id": t["destination_site_id"], "site_name": t.get("destination_site_name", ""),
        "counterpart_site_id": t["source_site_id"], "counterpart_site_name": t.get("source_site_name", ""),
        "transfer_id": transfer_id, "transfer_no": t.get("transfer_no", ""),
        "amount": transfer_value,
        "description": f"Cost from material received from {t.get('source_site_name', 'source')}",
        "line_items": [{"item_name": li["item_name"], "quantity": li.get("quantity", 0), "rate": li.get("rate", 0), "amount": li.get("amount", 0)} for li in t["line_items"]],
        "category": "cost_from_transfer",
        "bill_id": bill["id"],
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.transfer_accounting.insert_one(cost_entry)

    # 5. Mark challan as converted
    if t.get("challan_id"):
        await db.challans.update_one({"id": t["challan_id"]}, {"$set": {"status": "converted"}})

    await db.site_transfers_v2.update_one({"id": transfer_id}, {"$set": {
        "status": "received",
        "bill_id": bill["id"],
        "received_at": datetime.now(timezone.utc).isoformat(),
        "received_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }})
    await create_audit_log(cid, "site_transfer", transfer_id, "receive", user["id"], user["name"], after_data={"bill_no": bill_no})
    return {"message": "Transfer received, stock added to destination, bill created", "bill_no": bill_no}


# ── CLOSE ──

@router.post("/{transfer_id}/close")
async def close_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    t = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": user["company_id"]}, {"_id": 0})
    if not t:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if t["status"] != "received":
        raise HTTPException(status_code=400, detail=f"Cannot close transfer in '{t['status']}' status")
    await db.site_transfers_v2.update_one({"id": transfer_id}, {"$set": {"status": "closed", "closed_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": "Transfer closed"}


@router.post("/{transfer_id}/quick-complete")
async def quick_complete_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    """2-Step workflow: Atomically dispatch + receive + bill + close in one action.
    Called from Checking Dashboard after verification."""
    cid = user["company_id"]
    t = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": cid}, {"_id": 0})
    if not t:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if t["status"] not in ("requested", "approved"):
        raise HTTPException(status_code=400, detail=f"Cannot quick-complete in '{t['status']}' status. Must be 'requested' or 'approved'.")

    now = datetime.now(timezone.utc).isoformat()
    src_site = await db.sites.find_one({"id": t["source_site_id"]}, {"_id": 0})

    # Step 1: Stock OUT from source — DO NOT use wp_stage_id (that's destination stage)
    for li in t.get("line_items", []):
        if li.get("item_name") and li.get("quantity", 0) > 0:
            await update_stock(cid, t["source_site_id"], li.get("item_id", ""), li["item_name"], li.get("unit", "nos"), -li["quantity"], 0, None)

    out_no = await get_next_number(cid, "transfer_out", "ST-OUT")
    await db.stock_transactions.insert_one({
        "id": str(uuid.uuid4()), "company_id": cid, "txn_no": out_no, "txn_type": "transfer_out",
        "txn_date": t["transfer_date"], "site_id": t["source_site_id"], "transfer_id": transfer_id,
        "items": t["line_items"], "total_amount": t["total_amount"],
        "remarks": f"Quick transfer to {t['destination_site_name']}",
        "checked_status": "checked", "created_by": user["id"], "created_at": now, "updated_at": now,
    })

    # Step 2: Stock IN to destination — USE wp_stage_id (destination stage) and final_rate
    for li in t.get("line_items", []):
        if li.get("item_name") and li.get("quantity", 0) > 0:
            await update_stock(cid, t["destination_site_id"], li.get("item_id", ""), li["item_name"], li.get("unit", "nos"), li["quantity"], li.get("final_rate", li.get("rate", 0)), li.get("wp_stage_id"))

    in_no = await get_next_number(cid, "transfer_in", "ST-IN")
    await db.stock_transactions.insert_one({
        "id": str(uuid.uuid4()), "company_id": cid, "txn_no": in_no, "txn_type": "transfer_in",
        "txn_date": t["transfer_date"], "site_id": t["destination_site_id"], "transfer_id": transfer_id,
        "items": t["line_items"], "total_amount": t["total_amount"],
        "remarks": f"Quick transfer from {t['source_site_name']}",
        "checked_status": "checked", "created_by": user["id"], "created_at": now, "updated_at": now,
    })

    # Step 3: Create Bill (site_to_site)
    bill_no = await get_next_number(cid, "bill", "BILL")
    bill_lines = [{"item_id": li.get("item_id"), "item_name": li["item_name"], "unit": li.get("unit", "nos"),
                    "quantity": li.get("quantity", 0), "rate": li.get("final_rate", li.get("rate", 0)), "amount": li.get("amount", 0),
                    "tax_percent": 0, "tax_amount": 0, "total_amount": li.get("amount", 0)} for li in t["line_items"]]
    bill = {
        "id": str(uuid.uuid4()), "company_id": cid, "bill_no": bill_no,
        "bill_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "document_type": "site_to_site", "bill_type": "site_transfer_bill",
        "site_id": t["destination_site_id"], "project_id": None,
        "source_site_id": t["source_site_id"], "destination_site_id": t["destination_site_id"],
        "party_id": None, "party_type": "internal", "transfer_id": transfer_id,
        "line_items": bill_lines, "subtotal": t["total_amount"],
        "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
        "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
        "gst_percent": 0, "gst_amount": 0, "tax_amount": 0,
        "total_amount": t["total_amount"], "grand_total": t["total_amount"],
        "remarks": f"Site transfer from {t['source_site_name']} | Quick-complete #{t['transfer_no']}",
        "attachments": [], "checked_status": "checked",
        "created_by": user["id"], "created_at": now, "updated_at": now,
    }
    await db.bills.insert_one(bill)

    # Step 4: Create accounting entries (income for source, cost for destination)
    transfer_value = t["total_amount"]
    income_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_type": "income_from_transfer",
        "entry_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "site_id": t["source_site_id"], "site_name": t.get("source_site_name", ""),
        "counterpart_site_id": t["destination_site_id"], "counterpart_site_name": t.get("destination_site_name", ""),
        "transfer_id": transfer_id, "transfer_no": t.get("transfer_no", ""),
        "amount": transfer_value,
        "description": f"Income from material transfer to {t.get('destination_site_name', 'destination')}",
        "line_items": [{"item_name": li["item_name"], "quantity": li.get("quantity", 0), "rate": li.get("final_rate", li.get("rate", 0)), "amount": li.get("amount", 0)} for li in t["line_items"]],
        "category": "income_from_other_sources",
        "created_by": user["id"], "created_at": now,
    }
    await db.transfer_accounting.insert_one(income_entry)

    cost_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_type": "cost_from_transfer",
        "entry_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "site_id": t["destination_site_id"], "site_name": t.get("destination_site_name", ""),
        "counterpart_site_id": t["source_site_id"], "counterpart_site_name": t.get("source_site_name", ""),
        "transfer_id": transfer_id, "transfer_no": t.get("transfer_no", ""),
        "amount": transfer_value,
        "description": f"Cost from material received from {t.get('source_site_name', 'source')}",
        "line_items": [{"item_name": li["item_name"], "quantity": li.get("quantity", 0), "rate": li.get("final_rate", li.get("rate", 0)), "amount": li.get("amount", 0)} for li in t["line_items"]],
        "category": "cost_from_transfer",
        "bill_id": bill["id"],
        "created_by": user["id"], "created_at": now,
    }
    await db.transfer_accounting.insert_one(cost_entry)

    # Step 5: Update transfer status to closed
    await db.site_transfers_v2.update_one({"id": transfer_id}, {"$set": {
        "status": "closed", "bill_id": bill["id"],
        "dispatched_at": now, "dispatched_by": user["id"],
        "received_at": now, "received_by": user["id"],
        "closed_at": now,
        "updated_at": now,
    }})

    await create_audit_log(cid, "site_transfer", transfer_id, "quick_complete", user["id"], user["name"],
                           after_data={"bill_no": bill_no, "method": "2-step"})
    return {"message": "Transfer completed (2-step): stock moved, bill created, closed", "bill_no": bill_no}


# ── LIST / GET ──

@router.get("")
async def list_transfers(
    status: Optional[str] = None,
    source_site_id: Optional[str] = None,
    destination_site_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = 1, limit: int = 50,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    if status: q["status"] = status
    if source_site_id: q["source_site_id"] = source_site_id
    if destination_site_id: q["destination_site_id"] = destination_site_id
    if date_from: q["transfer_date"] = {"$gte": date_from}
    if date_to: q.setdefault("transfer_date", {})["$lte"] = date_to
    total = await db.site_transfers_v2.count_documents(q)
    docs = await db.site_transfers_v2.find(q, {"_id": 0}).sort("transfer_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    return {"transfers": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/available-stock/{site_id}")
async def get_site_available_stock(site_id: str, user: dict = Depends(get_current_user)):
    """Get all stock items available at a site for transfers. Returns item, unit, quantity, avg_rate."""
    cid = user["company_id"]
    site = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    stocks = await db.inventory_stock.find(
        {"company_id": cid, "site_id": site_id, "quantity": {"$gt": 0}},
        {"_id": 0}
    ).to_list(None)
    return {
        "site_id": site_id,
        "site_name": site["name"],
        "items": [
            {
                "item_id": s.get("item_id", ""),
                "item_name": s.get("item_name", ""),
                "unit": s.get("unit", "nos"),
                "available_quantity": round(s.get("quantity", 0), 3),
                "avg_rate": round(s.get("avg_rate", 0), 2),
                "value": round(s.get("value", 0), 2),
            }
            for s in stocks
        ],
        "total_items": len(stocks),
    }


@router.get("/latest-purchase-rate/{item_id}")
async def get_latest_purchase_rate(item_id: str, source_site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get the most recent purchase rate for an item. COMPANY-WIDE latest bill (not site-based)."""
    cid = user["company_id"]

    # Company-wide latest bill containing this item (ANY site)
    pipeline = [
        {"$match": {"company_id": cid}},
        {"$sort": {"bill_date": -1, "created_at": -1}},
        {"$unwind": "$line_items"},
        {"$match": {"$or": [{"line_items.item_id": item_id}, {"line_items.item_name": item_id}]}},
        {"$limit": 1},
        {"$project": {"_id": 0, "rate": "$line_items.rate", "bill_date": 1, "bill_no": 1, "site_id": 1}}
    ]
    results = await db.bills.aggregate(pipeline).to_list(1)
    if results:
        site = await db.sites.find_one({"id": results[0].get("site_id")}, {"_id": 0, "name": 1})
        return {"item_id": item_id, "latest_rate": results[0].get("rate", 0),
                "latest_purchase_date": results[0].get("bill_date", ""), "bill_no": results[0].get("bill_no", ""),
                "site_name": site["name"] if site else "", "site_id": results[0].get("site_id", ""),
                "rate_source": "company_latest_bill", "found": True}

    item = await db.items.find_one({"id": item_id, "company_id": cid}, {"_id": 0})
    return {"item_id": item_id, "latest_rate": 0, "found": False, "rate_source": "none",
            "message": "No purchase found", "unit": item.get("unit", "nos") if item else "nos"}


@router.get("/{transfer_id}")
async def get_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    t = await db.site_transfers_v2.find_one({"id": transfer_id, "company_id": user["company_id"]}, {"_id": 0})
    if not t:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return {"transfer": t}


# ═══ TRANSFER ACCOUNTING REPORTS ═══

@router.get("/accounting/income-from-transfers")
async def income_from_transfers(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Income from Other Sources — site transfers where this site was the sender."""
    cid = user["company_id"]
    q = {"company_id": cid, "entry_type": "income_from_transfer"}
    if site_id: q["site_id"] = site_id
    if date_from: q["entry_date"] = {"$gte": date_from}
    if date_to: q.setdefault("entry_date", {})["$lte"] = date_to
    entries = await db.transfer_accounting.find(q, {"_id": 0}).sort("entry_date", -1).to_list(1000)
    total = sum(e.get("amount", 0) for e in entries)
    return {"entries": entries, "total": len(entries), "total_amount": total, "report_name": "Income from Other Sources (Transfers)"}


@router.get("/accounting/cost-from-transfers")
async def cost_from_transfers(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Cost from transfers — site transfers where this site was the receiver."""
    cid = user["company_id"]
    q = {"company_id": cid, "entry_type": "cost_from_transfer"}
    if site_id: q["site_id"] = site_id
    if date_from: q["entry_date"] = {"$gte": date_from}
    if date_to: q.setdefault("entry_date", {})["$lte"] = date_to
    entries = await db.transfer_accounting.find(q, {"_id": 0}).sort("entry_date", -1).to_list(1000)
    total = sum(e.get("amount", 0) for e in entries)
    return {"entries": entries, "total": len(entries), "total_amount": total, "report_name": "Cost from Transfers (Received)"}


@router.get("/accounting/transfer-summary")
async def transfer_accounting_summary(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Cross-site transfer summary — income and cost per site."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if date_from: q["entry_date"] = {"$gte": date_from}
    if date_to: q.setdefault("entry_date", {})["$lte"] = date_to
    entries = await db.transfer_accounting.find(q, {"_id": 0}).to_list(None)

    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    site_map = {s["id"]: s["name"] for s in sites}

    summary = {}
    for e in entries:
        sid = e["site_id"]
        if sid not in summary:
            summary[sid] = {"site_name": site_map.get(sid, sid), "income": 0, "cost": 0, "transfers": 0}
        if e["entry_type"] == "income_from_transfer":
            summary[sid]["income"] += e.get("amount", 0)
        else:
            summary[sid]["cost"] += e.get("amount", 0)
        summary[sid]["transfers"] += 1

    rows = sorted(summary.values(), key=lambda x: -(x["income"] + x["cost"]))
    for r in rows:
        r["net"] = r["income"] - r["cost"]
    return {"data": rows, "report_name": "Cross-Site Transfer Accounting Summary"}


@router.get("/accounting/valuation-report")
async def transfer_valuation_report(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Transfer Valuation Report — shows base_rate, adjustment, final_rate for each transfer line."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if site_id: q["$or"] = [{"source_site_id": site_id}, {"destination_site_id": site_id}]
    if date_from: q["transfer_date"] = {"$gte": date_from}
    if date_to: q.setdefault("transfer_date", {})["$lte"] = date_to
    transfers = await db.site_transfers_v2.find(q, {"_id": 0}).sort("transfer_date", -1).to_list(500)
    rows = []
    for t in transfers:
        for li in t.get("line_items", []):
            rows.append({
                "transfer_no": t.get("transfer_no", ""),
                "transfer_date": t.get("transfer_date", ""),
                "source_site": t.get("source_site_name", ""),
                "dest_site": t.get("destination_site_name", ""),
                "item_name": li.get("item_name", ""),
                "quantity": li.get("quantity", 0),
                "base_rate": li.get("base_rate", li.get("rate", 0)),
                "adjustment_type": li.get("adjustment_type", "none"),
                "adjustment_pct": li.get("adjustment_pct", 0),
                "final_rate": li.get("final_rate", li.get("rate", 0)),
                "final_rate_source": li.get("final_rate_source", "auto"),
                "amount": li.get("amount", 0),
            })
    return {"data": rows, "total": len(rows), "report_name": "Site Transfer Valuation Report"}


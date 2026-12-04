"""Quantitative invoice fulfilment of an already received challan."""
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log, get_next_number, serialize_doc
from materialization import on_bill_create
from supplier_settlement import money
from transaction_queries import assert_site_access
from transaction_validation import charge_gst
from rejected_rule import REJECTED_CHALLAN, counts


async def invoice_challan(challan_id, request, user):
    cid = user["company_id"]
    challan = await db.challans.find_one({"id": challan_id, "company_id": cid}, {"_id": 0})
    if not challan:
        raise HTTPException(404, "Challan not found")
    assert_site_access(user, challan["site_id"])
    if challan.get("document_type") == "site_to_site":
        raise HTTPException(409, "An internal transfer is not a supplier purchase invoice")
    if challan.get("status") not in ("approved", "partially_invoiced"):
        raise HTTPException(400, "Only approved or partially invoiced receipts can be invoiced")
    if not counts(challan):
        raise HTTPException(409, REJECTED_CHALLAN)
    source_lines = challan.get("line_items", [])
    if not source_lines or len(source_lines) > 100:
        raise HTTPException(409, "Receipt requires a valid bounded set of source lines")
    prior = await db.bills.find({"company_id": cid, "source_challan_id": challan_id,
                                "status": {"$ne": "cancelled"}}, {"_id": 0}).limit(101).to_list(101)
    if len(prior) >= 100:
        raise HTTPException(409, "Receipt invoice limit reached; use a reviewed adjustment")
    used = [0.0] * len(source_lines)
    for old in prior:
        refs = old.get("source_challan_lines")
        if not refs:
            raise HTTPException(409, "This receipt already has a legacy full invoice")
        for line in refs:
            used[line["line_index"]] += line["quantity"]
    remaining = [round(float(line.get("quantity", 0)) - used[i], 4) for i, line in enumerate(source_lines)]
    wanted = ([q.model_dump() for q in request.quantities] if request and request.quantities is not None
              else [{"line_index": i, "quantity": q} for i, q in enumerate(remaining) if q > 0])
    if not wanted:
        raise HTTPException(400, "Is challan me bill banane layak koi matra nahi bachi (0 quantity)")
    if len({x["line_index"] for x in wanted}) != len(wanted):
        raise HTTPException(400, "Choose distinct receipt lines with a remaining quantity")
    lines = []
    for item in wanted:
        idx, quantity = item["line_index"], round(item["quantity"], 4)
        if idx >= len(source_lines) or quantity <= 0 or quantity > remaining[idx]:
            raise HTTPException(409, "Invoiced quantity exceeds the receipt remainder")
        original = source_lines[idx]
        ratio = quantity / original["quantity"]
        line = {**original, "quantity": quantity}
        for field in ("amount", "tax_amount", "total_amount"):
            if field in original:
                line[field] = money(original[field] * ratio)
        lines.append(line)
    used_after = list(used)
    for item in wanted:
        used_after[item["line_index"]] += item["quantity"]
    base = sum(float(line.get("amount", line.get("quantity", 0) * line.get("rate", 0))) for line in source_lines)
    # a challan line left empty (0 quantity) carries no weight; it never blocks the lines that have material
    weights = [float(line.get("amount", 0)) / line["quantity"] if line.get("quantity") else 0.0 for line in source_lines]
    if not base:
        base = sum(line["quantity"] for line in source_lines)
        weights = [1 if line.get("quantity") else 0 for line in source_lines]
    completed = all(round(line["quantity"] - used_after[i], 4) == 0 for i, line in enumerate(source_lines))
    fraction = 1.0 if completed else sum(used_after[i] * weights[i] for i in range(len(weights))) / base
    fields = ("total_amount", "grand_total", "discount_amount", "transport_charge", "labour_charge", "other_charge", "gst_amount")
    amounts = {field: money(money(challan.get(field, challan.get("total_amount", 0) if field == "grand_total" else 0)) * fraction
                            - sum(money(b.get(field)) for b in prior)) for field in fields}
    now = datetime.now(timezone.utc).isoformat()
    bill_date = request.bill_date if request else now[:10]
    bill = {"id": str(uuid.uuid4()), "company_id": cid,
        "bill_no": await get_next_number(cid, "bill", "BILL"), "bill_date": bill_date,
        "due_date": (request.due_date if request else None) or bill_date,
        "bill_type": {"supplier": "supplier_bill", "subcontractor": "subcontractor_bill", "labour_contractor": "labour_bill"}.get(challan["party_type"], "supplier_bill"), "site_id": challan["site_id"],
        "project_id": challan.get("project_id"), "party_id": challan["party_id"],
        "party_type": challan["party_type"], "source_challan_id": challan_id,
        "source_challan_lines": wanted, "document_type": "external_purchase",
        "line_items": lines, **amounts, "subtotal": amounts["total_amount"],
        "tax_amount": amounts["gst_amount"], "gst_percent": challan.get("gst_percent", 0), **charge_gst(challan),
        "discount_type": "flat", "discount_value": amounts["discount_amount"],
        "remarks": challan.get("remarks"), "attachments": list(challan.get("attachments", [])),
        **({"is_audit": True} if challan.get("is_audit") is True else {}),   # the challan's Audit switch stays on its bill
        "checked_status": "unchecked", "created_by": user["id"], "created_at": now, "updated_at": now}
    from challan_numbers import conversion_refs
    bill["challan_refs"] = conversion_refs(challan, request)
    bill["rounding_adjustment"] = money(bill["grand_total"] - (
        bill["total_amount"] - bill["discount_amount"] + bill["transport_charge"]
        + bill["labour_charge"] + bill["other_charge"] + bill["gst_amount"]))
    await db.bills.insert_one(dict(bill))
    await db.challans.update_one({"id": challan_id, "company_id": cid}, {"$set": {
        "status": "converted" if completed else "partially_invoiced", "invoiced_quantities": used_after,
        "updated_by": user["id"], "updated_at": now}, "$addToSet": {"bill_ids": bill["id"]}})
    await create_audit_log(cid, "challan", challan_id, "invoice", user["id"], user["name"],
                           after_data={"bill_id": bill["id"], "bill_date": bill_date, "quantities": wanted})
    await on_bill_create(cid, bill["site_id"], bill_date, bill["total_amount"], bill["grand_total"])
    return {"message": "Receipt invoiced without a second stock receipt", "bill": serialize_doc(bill),
            "remaining_quantities": [round(line["quantity"] - used_after[i], 4) for i, line in enumerate(source_lines)]}
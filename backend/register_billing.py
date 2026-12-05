"""Pocket 5 (guideline 2026-11-26): one or many un-billed Labour Register entries of one contractor at one site -> one bill.
The bill is the contractor's dues record (bill_type subcontractor_bill / labour_bill); its amount comes only from the entries,
so its lines, amount, site and party are locked on the bill (corrections.protect_linked_invoice). Entries are claimed
first (race-safe), the bill number is taken only after the claim succeeds, and a failed save releases the claim."""
from uuid import uuid4

from fastapi import HTTPException

from deps import db, create_audit_log, get_next_number, serialize_doc
from labour_register import DAY_TYPES, PUBLIC, can, clean, contractor, rights, stamp, valid_date
from materialization import on_bill_create
from rejected_rule import counting
from supplier_settlement import money

MAX_ENTRIES = 200
BILL_TYPE = {"labour_contractor": "labour_bill"}


def bill_lines(entries):
    """Charged side of every entry, grouped by service, day kind / unit and rate."""
    groups = {}
    for entry in entries:
        charged = entry.get("charge_on") or "attendance"
        for side, line in ((s, l) for s in (("attendance", "work") if charged == "both" else (charged,)) for l in entry.get(s) or []):
            if not line.get("amount"):
                continue
            if side == "attendance":
                name, unit = f"{line['item_name']} · {line.get('day_label') or ''}".strip(" ·"), "din"
                quantity = float(line.get("count") or 0) * DAY_TYPES.get(line.get("day_type"), ("", 1.0))[1]
            else:
                name, unit, quantity = line["item_name"], line.get("unit") or "", float(line.get("quantity") or 0)
            group = groups.setdefault((line.get("item_id"), name, unit, line["rate"]), {
                "item_id": line.get("item_id"), "item_name": name, "unit": unit, "rate": line["rate"], "quantity": 0.0, "amount": 0.0})
            group["quantity"] += quantity
            group["amount"] += line["amount"]
    return [{**g, "quantity": round(g["quantity"], 4), "amount": money(g["amount"]), "description": "Labour Register",
             "tax_percent": 0.0, "tax_amount": 0.0, "total_amount": money(g["amount"]), "track_inventory": False}
            for g in groups.values()]


async def release(cid, bill_id):
    await db.labour_register.update_many({"company_id": cid, "bill_id": bill_id},
                                         {"$set": {"bill_id": None, "bill_no": None}, "$unset": {"billed_at": "", "bill_date": ""}})


async def make_bill(user, body):
    from material_movements import valid_site
    cid = user["company_id"]
    if not can(user, "view"):
        raise HTTPException(403, "Labour Register dekhne ki permission chahiye")
    if not rights(user)["bill"]:
        raise HTTPException(403, "Bill banane ki permission chahiye")
    ids = list(dict.fromkeys(body.entry_ids))
    if not ids or len(ids) > MAX_ENTRIES:
        raise HTTPException(400, f"1 se {MAX_ENTRIES} entries chuniye")
    bill_date = valid_date(body.bill_date)
    site = await valid_site(user, body.site_id)
    party = await contractor(cid, body.party_id)
    gst_percent = float(body.gst_percent or 0)
    if not 0 <= gst_percent <= 28:
        raise HTTPException(400, "GST 0 se 28% tak")
    bill_id, now = str(uuid4()), stamp()
    claim = await db.labour_register.update_many(
        counting({"company_id": cid, "id": {"$in": ids}, "status": "active", "bill_id": {"$in": [None, ""]}, "fixed_deal": {"$ne": True}, "sc_record": {"$ne": True},
                  "site_id": site["id"], "party_id": party["id"], "entry_date": {"$lte": bill_date}}),
        {"$set": {"bill_id": bill_id, "billed_at": now, "bill_date": bill_date}})
    if claim.modified_count != len(ids):
        await release(cid, bill_id)
        raise HTTPException(409, "Kuch entries ka bill ban chuka hai, cancel ya Rejected hain, Fixed deal ki hain, is site/contractor ki nahi hain ya bill ki tareekh ke baad ki hain. List dobara kholiye.")
    try:
        entries = await db.labour_register.find({"company_id": cid, "bill_id": bill_id}, PUBLIC).sort([("entry_date", 1), ("created_at", 1)]).to_list(MAX_ENTRIES)
        lines = bill_lines(entries)
        subtotal = money(sum(e.get("total_amount") or 0 for e in entries))
        if subtotal <= 0 or not lines:
            raise HTTPException(400, "Chuni hui entries ki rakam 0 hai; bill nahi banta")
        gst = money(subtotal * gst_percent / 100)
        refs = [{"entry_id": e["id"], "entry_no": e["entry_no"], "entry_date": e["entry_date"], "amount": e.get("total_amount") or 0} for e in entries]
        bill_no = await get_next_number(cid, "bill", "BILL")
        remarks = clean(body.remarks, 500, "Remarks")
        bill = {"id": bill_id, "company_id": cid, "bill_no": bill_no, "bill_date": bill_date, "due_date": body.due_date or bill_date,
                "bill_type": BILL_TYPE.get(party["party_type"], "subcontractor_bill"), "site_id": site["id"], "project_id": site.get("project_id"),
                "party_id": party["id"], "party_type": party["party_type"], "source_challan_id": None, "document_type": "external_purchase",
                "source": "labour_register", "register_entry_ids": [e["id"] for e in entries], "register_refs": refs,
                "line_items": lines, "subtotal": subtotal, "total_amount": subtotal, "grand_total": money(subtotal + gst),
                "discount_type": "flat", "discount_value": 0.0, "discount_amount": 0.0, "transport_charge": 0.0, "labour_charge": 0.0,
                "other_charge": 0.0, "gst_percent": gst_percent, "gst_amount": gst, "tax_amount": gst,
                "rounding_adjustment": money(subtotal - sum(l["amount"] for l in lines)),
                "supplier_invoice_no": clean(body.contractor_bill_no, 60, "Contractor ka bill no") or None,
                "remarks": remarks or f"Labour Register: {', '.join(r['entry_no'] for r in refs[:20])}{' …' if len(refs) > 20 else ''}",
                "attachments": [], "challan_refs": [], "checked_status": "unchecked", "is_audit": gst > 0,
                "physical_receipt_date": bill_date, "created_by": user["id"], "created_at": now, "updated_at": now}
        await db.bills.insert_one(dict(bill))
    except BaseException:
        await release(cid, bill_id)
        raise
    await db.labour_register.update_many({"company_id": cid, "bill_id": bill_id}, {"$set": {"bill_no": bill_no}})
    await create_audit_log(cid, "bill", bill_id, "create_from_register", user["id"], user.get("name", ""), after_data=bill)
    await on_bill_create(cid, site["id"], bill_date, bill["total_amount"], bill["grand_total"])
    return serialize_doc(bill)

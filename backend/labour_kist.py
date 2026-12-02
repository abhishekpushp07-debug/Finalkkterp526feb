"""'Fixed deal ki kist' (owner plan 2026-11-29): an installment bill of a Fixed part of a Labour Register deal.
It is a register bill like any other (Checking, GST, Individual TDS, Audit switch, payment, ledger). All installments of a part
together never pass its Fixed amount: the save runs alone in its company, and the deal's turn + hold is a second lock."""
from uuid import uuid4

from fastapi import HTTPException

from deps import create_audit_log, db, get_next_number, serialize_doc
from labour_deals import load_deal, not_frozen, part_in, usage_of
from labour_register import can, clean, contractor, number, rights, stamp, valid_date
from materialization import on_bill_create
from register_billing import BILL_TYPE
from supplier_settlement import money


async def make_kist_bill(user, body):
    from material_movements import valid_site
    cid = user["company_id"]
    not_frozen()
    if not can(user, "view"):
        raise HTTPException(403, "Labour Register dekhne ki permission chahiye")
    if not rights(user)["bill"]:
        raise HTTPException(403, "Bill banane ki permission chahiye")
    bill_date = valid_date(body.bill_date)
    deal = await load_deal(user, body.deal_id)
    part = part_in(deal, body.part_id)
    if part["method"] != "fixed":
        raise HTTPException(400, "Kist sirf Fixed amount wale hisse ki banti hai")
    if part.get("status") == "closed":
        raise HTTPException(409, f"Hissa '{part['name']}' band hai; isme nayi kist nahi banti")
    site = await valid_site(user, deal["site_id"])
    party = await contractor(cid, deal["party_id"])
    amount = money(number(body.amount, "Kist ki rakam"))
    gst_percent = float(body.gst_percent or 0)
    if amount <= 0 or not 0 <= gst_percent <= 28:
        raise HTTPException(400, "Kist ki rakam zero se zyada ho aur GST 0 se 28% tak")
    hold = deal.get("kist_hold") or {}
    billed = (await usage_of(cid, [part["id"]]))[part["id"]]["billed"]
    left = money(part["fixed_amount"] - billed - (hold.get("amount") or 0 if hold.get("part_id") == part["id"] else 0))
    if amount > left:
        raise HTTPException(409, f"Is hisse ki baaki rakam {left:,.2f} hai (Fixed {part['fixed_amount']:,.2f}, bill bana {billed:,.2f}); kist isse zyada nahi ho sakti")
    bill_id, now = str(uuid4()), stamp()
    turn = await db.labour_deals.update_one({"company_id": cid, "id": deal["id"], "kist_turn": deal.get("kist_turn", 0)},
                                            {"$inc": {"kist_turn": 1}, "$set": {"kist_hold": {"part_id": part["id"], "amount": amount, "bill_id": bill_id}}})
    if turn.modified_count != 1:
        raise HTTPException(409, "Is deal ki ek aur kist abhi ban rahi thi. List dobara kholiye.")
    try:
        gst = money(amount * gst_percent / 100)
        bill_no = await get_next_number(cid, "bill", "BILL")
        line = {"item_id": None, "item_name": f"Fixed deal ki kist · {part['name']}", "unit": "kist", "rate": amount, "quantity": 1.0, "amount": amount,
                "description": "Labour Register", "tax_percent": 0.0, "tax_amount": 0.0, "total_amount": amount, "track_inventory": False}
        bill = {"id": bill_id, "company_id": cid, "bill_no": bill_no, "bill_date": bill_date, "due_date": body.due_date or bill_date,
                "bill_type": BILL_TYPE.get(party["party_type"], "subcontractor_bill"), "site_id": site["id"], "project_id": site.get("project_id"),
                "party_id": party["id"], "party_type": party["party_type"], "source_challan_id": None, "document_type": "external_purchase",
                "source": "labour_register", "register_entry_ids": [], "register_refs": [],
                "deal_id": deal["id"], "deal_part_id": part["id"], "deal_part_name": part["name"],
                "line_items": [line], "subtotal": amount, "total_amount": amount, "grand_total": money(amount + gst),
                "discount_type": "flat", "discount_value": 0.0, "discount_amount": 0.0, "transport_charge": 0.0, "labour_charge": 0.0,
                "other_charge": 0.0, "gst_percent": gst_percent, "gst_amount": gst, "tax_amount": gst, "rounding_adjustment": 0.0,
                "supplier_invoice_no": clean(body.contractor_bill_no, 60, "Contractor ka bill no") or None,
                "remarks": clean(body.remarks, 500, "Remarks") or f"Fixed deal ki kist: {part['name']}",
                "attachments": [], "challan_refs": [], "checked_status": "unchecked", "is_audit": gst > 0,
                "physical_receipt_date": bill_date, "created_by": user["id"], "created_at": now, "updated_at": now}
        await db.bills.insert_one(dict(bill))
    finally:
        await db.labour_deals.update_one({"company_id": cid, "id": deal["id"], "kist_hold.bill_id": bill_id}, {"$unset": {"kist_hold": ""}})
    await create_audit_log(cid, "bill", bill_id, "create_fixed_deal_kist", user["id"], user.get("name", ""), after_data=bill)
    await on_bill_create(cid, site["id"], bill_date, bill["total_amount"], bill["grand_total"])
    return serialize_doc(bill) | {"kist": {"fixed_amount": part["fixed_amount"], "billed": money(billed + amount), "balance": money(left - amount)}}

from fastapi import HTTPException
from deps import db
from rejected_rule import counting


def correction_reason(before, request):
    reason = (getattr(request, "correction_reason", None) or "").strip()
    if before.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    return reason or None


def protect_invoiced_receipt(before):
    if before.get("document_type") == "site_to_site":
        raise HTTPException(409, "Correct dispatch documents through their transfer journey")
    if before.get("status") in ("converted", "partially_invoiced"):
        raise HTTPException(409, "This receipt has linked invoices. Use a reviewed linked adjustment instead of rewriting received quantities.")


def protect_linked_invoice(before, request):
    if before.get("agreement_id"):     # Phase 2.4b: a month of an agreement changes only by its own Edit (with a reason)
        raise HTTPException(409, f"Agreement {before.get('agreement_no') or ''} ka mahina: rakam Agreement screen ke 'Edit' se badliye (wajah ke saath)")
    if before.get("source") == "fee_entry":     # Phase 2.5a: a fee entry is its own bill; it changes on the Fee Register (with a reason)
        raise HTTPException(409, "Fee entry: badlaav Fee Register me 'Edit' se kariye (wajah ke saath)")
    if before.get("source") == "govt_demand":     # Phase 2.6: a govt demand is its own bill; it changes on Govt Demand (with a reason)
        raise HTTPException(409, "Govt demand: badlaav Govt Demand screen me 'Edit' se kariye (wajah ke saath)")
    if before.get("subcontract_bill"):     # owner rule 2026-12-03: a Subcontract bill is edited only from its own screen (with a reason)
        raise HTTPException(409, "Subcontract bill: badlaav Labour Register > Subcontract me 'Bill badlo' se kariye")
    if before.get("document_type") == "site_to_site" or before.get("bill_type") == "site_transfer_bill":
        raise HTTPException(409, "Correct internal transfer documents through their physical transfer journey")
    from usage_register import usage_bill
    usage = usage_bill(before)
    from_register = before.get("register_entry_ids") or before.get("deal_part_id") or usage     # register entries / trips / kiraya, or a Fixed deal installment
    if not before.get("source_challan_id") and not from_register:
        return
    def physical(line):
        return (line.get("item_id") or None, float(line.get("quantity", 0)),
                float(line.get("rate", 0)), line.get("wp_stage_id") or None)
    changed = (request.site_id != before.get("site_id") or request.party_id != before.get("party_id")
        or request.grand_total != before.get("grand_total")
        or [physical(line.model_dump()) for line in request.line_items] != [physical(line) for line in before.get("line_items", [])])
    if usage:     # katauti (discount), GST and charges also come from the register entries
        changed = changed or any(float(getattr(request, k, 0) or 0) != float(before.get(k) or 0)
                                 for k in ("discount_amount", "gst_percent", "other_charge", "transport_charge", "labour_charge"))
    if changed and usage:
        raise HTTPException(409, f"{usage[1]} se bana bill: site, {usage[2]}, line aur rakam {usage[3]} se aate hain, yahan nahi badalte.")
    if changed and from_register:
        raise HTTPException(409, "Labour Register se bana bill: site, contractor, line aur rakam register se aate hain, yahan nahi badalte.")
    if changed:
        raise HTTPException(409, "Linked receipt quantities/value cannot be silently rewritten. A linked cost or quantity adjustment is required.")


async def protect_used_receipt(before, request):
    if before.get("source_challan_id"):
        return
    def physical(lines):
        return [(line.get("item_id"), line.get("wp_stage_id"), float(line.get("quantity", 0)), float(line.get("rate", 0))) for line in lines]
    date_changed = hasattr(request, "challan_date") and request.challan_date != before.get("challan_date")
    if (not date_changed and request.site_id == before.get("site_id") and
            physical(before.get("line_items", [])) == physical([line.model_dump() for line in request.line_items])):
        return
    ids = [line.get("item_id") for line in before.get("line_items", []) if line.get("item_id")]
    used = await db.stock_transactions.find_one(counting({"company_id": before["company_id"], "site_id": before["site_id"],
        "txn_type": {"$in": ["consumption", "transfer_out", "return_out", "adjustment_minus", "issue"]},
        "items.item_id": {"$in": ids}, "created_at": {"$gte": before.get("created_at", "")}}), {"_id": 1})
    if used:
        raise HTTPException(409, "Material has downstream use. Add a linked receipt adjustment instead of rewriting historical cost/quantity.")
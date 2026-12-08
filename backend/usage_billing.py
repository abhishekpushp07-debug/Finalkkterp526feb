"""'Register se bill' for usage registers (owner 2026-12-07 M3 'Trip se bill', M4a Kiraya): tick many un-billed entries of one party ->
his bill. An entry's amount is that site's dues, so entries of several sites make one bill per site under the same party bill no.
Katauti stays the bill's discount (his baaki goes down; our diesel was already kharcha). Entries are claimed first (race-safe); a failed
save releases them. Lines, amount, katauti and GST are locked on the bill (corrections.protect_linked_invoice)."""
import re
from datetime import date
from uuid import uuid4

from fastapi import HTTPException

import usage_register as ur
from deps import (
    create_audit_log,
    db,
    get_bill_type_for_party,
    get_next_number,
    serialize_doc,
)
from labour_register import PUBLIC, clean, stamp, valid_date
from materialization import on_bill_create
from rejected_rule import counting
from supplier_settlement import money

MAX_ENTRIES = 200


def real_date(value):
    """Due date may be ahead of today; it only has to be a real YYYY-MM-DD date."""
    try:
        return date.fromisoformat(value).isoformat() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else None
    except ValueError:
        return None


def bill_lines(book, entries):
    groups = {}
    for entry in entries:
        for line in entry.get("lines") or []:
            group = groups.setdefault((line.get("item_id"), line.get("unit") or "", line["rate"]), {
                "item_id": line.get("item_id"), "item_name": line["item_name"], "unit": line.get("unit") or "", "rate": line["rate"],
                "quantity": 0.0, "amount": 0.0})
            group["quantity"] += float(line.get("quantity") or 0)
            group["amount"] += line["amount"]
    return [{**g, "quantity": round(g["quantity"], 4), "amount": money(g["amount"]), "description": book.name,
             "tax_percent": 0.0, "tax_amount": 0.0, "total_amount": money(g["amount"]), "track_inventory": False} for g in groups.values()]


async def release(book, cid, bill_ids):
    await db[book.key].update_many({"company_id": cid, "bill_id": {"$in": bill_ids}},
                                   {"$set": {"bill_id": None, "bill_no": None}, "$unset": {"billed_at": "", "bill_date": ""}})


def site_bill(book, user, site, party, entries, head):
    gross = money(sum(e.get("gross_amount") or 0 for e in entries))
    cut = money(sum(e.get("cut_amount") or 0 for e in entries))
    lines = bill_lines(book, entries)
    gst = money((gross - cut) * head["gst_percent"] / 100)
    refs = [{"entry_id": e["id"], "entry_no": e["entry_no"], "entry_date": e["entry_date"], "amount": e.get("total_amount") or 0,
             **book.ref_extra(e)} for e in entries]
    cuts = [c["label"] for e in entries for c in e.get("cuts") or []]
    note = f"{book.name}: {', '.join(r['entry_no'] for r in refs[:20])}{' …' if len(refs) > 20 else ''}"
    return {"id": entries[0]["bill_id"], "company_id": user["company_id"], "bill_date": head["bill_date"], "due_date": head["due_date"],
            "bill_type": head["bill_type"], "site_id": site["id"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_type": party["party_type"], "source_challan_id": None, "document_type": "external_purchase",
            "source": book.key, f"{book.ref}_entry_ids": [e["id"] for e in entries], f"{book.ref}_refs": refs, f"{book.ref}_group_id": head["group"],
            "line_items": lines, "subtotal": gross, "total_amount": gross, "discount_type": "flat", "discount_value": cut, "discount_amount": cut,
            "transport_charge": 0.0, "labour_charge": 0.0, "other_charge": 0.0, "gst_percent": head["gst_percent"], "gst_amount": gst, "tax_amount": gst,
            "grand_total": money(gross - cut + gst), "rounding_adjustment": money(gross - sum(line["amount"] for line in lines)),
            "supplier_invoice_no": head["invoice_no"], "remarks": head["remarks"] or (f"{note} · Katauti: {', '.join(sorted(set(cuts)))}" if cuts else note),
            "attachments": [], "challan_refs": [], "checked_status": "unchecked", "is_audit": gst > 0, "physical_receipt_date": head["bill_date"],
            "created_by": user["id"], "created_at": head["now"], "updated_at": head["now"]}


async def checked_sites(book, user, cid, ids):
    from material_movements import valid_site
    site_ids = sorted({e["site_id"] for e in await db[book.key].find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "site_id": 1}).to_list(MAX_ENTRIES)})
    return {s: await valid_site(user, s) for s in site_ids}


async def bill_head(book, cid, party, body, invoice_no):
    head = {"bill_date": valid_date(body.bill_date), "gst_percent": float(body.gst_percent or 0), "group": str(uuid4()), "now": stamp(),
            "invoice_no": clean(invoice_no, 60, f"{book.who} ka bill no") or None, "remarks": clean(body.remarks, 500, "Remarks"),
            "bill_type": await get_bill_type_for_party(cid, party["party_type"])}
    head["due_date"] = real_date(body.due_date) if body.due_date else head["bill_date"]
    if not head["due_date"]:
        raise HTTPException(400, "Due date sahi nahi hai")
    if head["due_date"] < head["bill_date"]:
        raise HTTPException(400, "Due date bill ki tareekh se pehle nahi")
    return head


async def make_bill(book, user, body, invoice_no):
    cid = user["company_id"]
    if not ur.can(book, user, "view"):
        raise HTTPException(403, f"{book.name} dekhne ki permission chahiye")
    if not ur.rights(book, user)["bill"]:
        raise HTTPException(403, "Bill banane ki permission chahiye")
    ids = list(dict.fromkeys(body.entry_ids))
    if not ids or len(ids) > MAX_ENTRIES:
        raise HTTPException(400, f"1 se {MAX_ENTRIES} {book.one} chuniye")
    party = await ur.party_of(book, cid, body.party_id)
    sites = await checked_sites(book, user, cid, ids)
    head = await bill_head(book, cid, party, body, invoice_no)
    group = head["group"]
    claim = await db[book.key].update_many(
        counting({"company_id": cid, "id": {"$in": ids}, "status": "active", "bill_id": {"$in": [None, ""]}, "party_id": party["id"],
                  "site_id": {"$in": list(sites)}, "entry_date": {"$lte": head["bill_date"]}}),
        {"$set": {"bill_id": group, "billed_at": head["now"], "bill_date": head["bill_date"]}})
    if claim.modified_count != len(ids):
        await release(book, cid, [group])
        raise HTTPException(409, f"Kuch {book.one} ka bill ban chuka hai, cancel ya Rejected hain, is {book.who.lower()} ki nahi hain ya bill ki tareekh ke baad ki hain. List dobara kholiye.")
    bill_ids = {s: str(uuid4()) for s in sites}
    saved, bills = set(), []
    try:
        for site_id, site in sites.items():
            await db[book.key].update_many({"company_id": cid, "bill_id": group, "site_id": site_id}, {"$set": {"bill_id": bill_ids[site_id]}})
            entries = await db[book.key].find({"company_id": cid, "bill_id": bill_ids[site_id]}, PUBLIC).sort([("entry_date", 1), ("created_at", 1)]).to_list(MAX_ENTRIES)
            bill = site_bill(book, user, site, party, entries, head)
            if bill["grand_total"] <= 0 or not bill["line_items"]:
                raise HTTPException(400, f"{site['name']}: chuni {book.one} ki rakam 0 hai; bill nahi banta")
            bills.append(bill)
        for bill in bills:
            bill["bill_no"] = await get_next_number(cid, "bill", "BILL")
            await db.bills.insert_one(dict(bill))
            saved.add(bill["id"])
    except BaseException:
        await release(book, cid, [group, *(b for b in bill_ids.values() if b not in saved)])     # a bill already saved keeps its own entries
        await finish(book, user, cid, [b for b in bills if b["id"] in saved])
        raise
    await finish(book, user, cid, bills)
    return [serialize_doc(b) for b in bills]


async def finish(book, user, cid, bills):
    for bill in bills:
        await db[book.key].update_many({"company_id": cid, "bill_id": bill["id"]}, {"$set": {"bill_no": bill["bill_no"]}})
        await create_audit_log(cid, "bill", bill["id"], f"create_from_{book.key}", user["id"], user.get("name", ""), after_data=bill)
        await on_bill_create(cid, bill["site_id"], bill["bill_date"], bill["total_amount"], bill["grand_total"])

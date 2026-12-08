"""Phase 2.3 (M3 'Trip se bill'): tick many un-billed trips of one transporter -> his bill. A trip's amount is that site's dues, so
trips of several sites make one bill per site under the same transporter bill no. Katauti stays the bill's discount (his baaki goes
down; our diesel was already kharcha). Trips are claimed first (race-safe); a failed save releases them. Lines are locked on the bill."""
from uuid import uuid4

from fastapi import HTTPException

from deps import (
    create_audit_log,
    db,
    get_bill_type_for_party,
    get_next_number,
    serialize_doc,
)
from materialization import on_bill_create
from rejected_rule import counting
from supplier_settlement import money
from trip_register import PUBLIC, can, clean, rights, stamp, transporter, valid_date

MAX_TRIPS = 200


def bill_lines(trips):
    groups = {}
    for trip in trips:
        for line in trip.get("lines") or []:
            group = groups.setdefault((line.get("item_id"), line.get("unit") or "", line["rate"]), {
                "item_id": line.get("item_id"), "item_name": line["item_name"], "unit": line.get("unit") or "", "rate": line["rate"],
                "quantity": 0.0, "amount": 0.0})
            group["quantity"] += float(line.get("quantity") or 0)
            group["amount"] += line["amount"]
    return [{**g, "quantity": round(g["quantity"], 4), "amount": money(g["amount"]), "description": "Trip Register",
             "tax_percent": 0.0, "tax_amount": 0.0, "total_amount": money(g["amount"]), "track_inventory": False} for g in groups.values()]


async def release(cid, bill_ids):
    await db.trip_register.update_many({"company_id": cid, "bill_id": {"$in": bill_ids}},
                                       {"$set": {"bill_id": None, "bill_no": None}, "$unset": {"billed_at": "", "bill_date": ""}})


def site_bill(user, site, party, trips, head):
    gross = money(sum(t.get("gross_amount") or 0 for t in trips))
    cut = money(sum(t.get("cut_amount") or 0 for t in trips))
    lines = bill_lines(trips)
    gst = money((gross - cut) * head["gst_percent"] / 100)
    refs = [{"entry_id": t["id"], "entry_no": t["entry_no"], "entry_date": t["entry_date"], "amount": t.get("total_amount") or 0,
             "vehicle_no": t.get("vehicle_no"), "route": " → ".join(p for p in (t.get("from_place"), t.get("to_place")) if p)} for t in trips]
    cuts = [c["label"] for t in trips for c in t.get("cuts") or []]
    note = f"Trip Register: {', '.join(r['entry_no'] for r in refs[:20])}{' …' if len(refs) > 20 else ''}"
    return {"id": trips[0]["bill_id"], "company_id": user["company_id"], "bill_date": head["bill_date"], "due_date": head["due_date"],
            "bill_type": head["bill_type"], "site_id": site["id"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_type": party["party_type"], "source_challan_id": None, "document_type": "external_purchase",
            "source": "trip_register", "trip_entry_ids": [t["id"] for t in trips], "trip_refs": refs, "trip_group_id": head["group"],
            "line_items": lines, "subtotal": gross, "total_amount": gross, "discount_type": "flat", "discount_value": cut, "discount_amount": cut,
            "transport_charge": 0.0, "labour_charge": 0.0, "other_charge": 0.0, "gst_percent": head["gst_percent"], "gst_amount": gst, "tax_amount": gst,
            "grand_total": money(gross - cut + gst), "rounding_adjustment": money(gross - sum(line["amount"] for line in lines)),
            "supplier_invoice_no": head["invoice_no"], "remarks": head["remarks"] or (f"{note} · Katauti: {', '.join(sorted(set(cuts)))}" if cuts else note),
            "attachments": [], "challan_refs": [], "checked_status": "unchecked", "is_audit": gst > 0, "physical_receipt_date": head["bill_date"],
            "created_by": user["id"], "created_at": head["now"], "updated_at": head["now"]}


async def checked_sites(user, cid, ids):
    from material_movements import valid_site
    site_ids = sorted({t["site_id"] for t in await db.trip_register.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "site_id": 1}).to_list(MAX_TRIPS)})
    return {s: await valid_site(user, s) for s in site_ids}


async def make_bill(user, body):
    cid = user["company_id"]
    if not can(user, "view"):
        raise HTTPException(403, "Trip Register dekhne ki permission chahiye")
    if not rights(user)["bill"]:
        raise HTTPException(403, "Bill banane ki permission chahiye")
    ids = list(dict.fromkeys(body.entry_ids))
    if not ids or len(ids) > MAX_TRIPS:
        raise HTTPException(400, f"1 se {MAX_TRIPS} trips chuniye")
    party = await transporter(cid, body.party_id)
    sites = await checked_sites(user, cid, ids)
    now, group = stamp(), str(uuid4())
    head = {"bill_date": valid_date(body.bill_date), "gst_percent": float(body.gst_percent or 0), "group": group, "now": now,
            "invoice_no": clean(body.transporter_bill_no, 60, "Transporter ka bill no") or None, "remarks": clean(body.remarks, 500, "Remarks"),
            "bill_type": await get_bill_type_for_party(cid, party["party_type"])}
    head["due_date"] = body.due_date or head["bill_date"]
    if head["due_date"] < head["bill_date"]:
        raise HTTPException(400, "Due date bill ki tareekh se pehle nahi")
    claim = await db.trip_register.update_many(
        counting({"company_id": cid, "id": {"$in": ids}, "status": "active", "bill_id": {"$in": [None, ""]}, "party_id": party["id"],
                  "site_id": {"$in": list(sites)}, "entry_date": {"$lte": head["bill_date"]}}),
        {"$set": {"bill_id": group, "billed_at": now, "bill_date": head["bill_date"]}})
    if claim.modified_count != len(ids):
        await release(cid, [group])
        raise HTTPException(409, "Kuch trips ka bill ban chuka hai, cancel ya Rejected hain, is transporter ki nahi hain ya bill ki tareekh ke baad ki hain. List dobara kholiye.")
    bill_ids = {s: str(uuid4()) for s in sites}
    saved = set()
    try:
        bills = []
        for site_id, site in sites.items():
            await db.trip_register.update_many({"company_id": cid, "bill_id": group, "site_id": site_id}, {"$set": {"bill_id": bill_ids[site_id]}})
            trips = await db.trip_register.find({"company_id": cid, "bill_id": bill_ids[site_id]}, PUBLIC).sort([("entry_date", 1), ("created_at", 1)]).to_list(MAX_TRIPS)
            bill = site_bill(user, site, party, trips, head)
            if bill["grand_total"] <= 0 or not bill["line_items"]:
                raise HTTPException(400, f"{site['name']}: chuni trips ki rakam 0 hai; bill nahi banta")
            bills.append(bill)
        for bill in bills:
            bill["bill_no"] = await get_next_number(cid, "bill", "BILL")
            await db.bills.insert_one(dict(bill))
            saved.add(bill["id"])
    except BaseException:
        await release(cid, [group, *(b for b in bill_ids.values() if b not in saved)])     # a bill already saved keeps its own trips
        bills = [b for b in bills if b["id"] in saved]
        await finish(user, cid, bills)
        raise
    await finish(user, cid, bills)
    return [serialize_doc(b) for b in bills]


async def finish(user, cid, bills):
    for bill in bills:
        await db.trip_register.update_many({"company_id": cid, "bill_id": bill["id"]}, {"$set": {"bill_no": bill["bill_no"]}})
        await create_audit_log(cid, "bill", bill["id"], "create_from_trips", user["id"], user.get("name", ""), after_data=bill)
        await on_bill_create(cid, bill["site_id"], bill["bill_date"], bill["total_amount"], bill["grand_total"])

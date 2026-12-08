"""Phase 2.5a Fees (owner 2026-12-07, Kharcha ka Ek Niyam M5a): a fee entry is itself the consultant's bill — tareekh, site,
kaam / stage / visit, rakam, GST, TDS. It goes to Checking like every bill; it changes only here, with a reason (back to Checking).
TDS is noted on the entry and cut at payment ('Payment + TDS'), so the dues stay the full bill and kharcha stays the payment."""
from fastapi import HTTPException

import usage_register as ur
from agreements import amounts, gst_in, money_in, one_line_bill, rewrite_bill
from deps import (
    create_audit_log,
    db,
    get_bill_type_for_party,
    get_next_number,
    serialize_doc,
)
from labour_register import PUBLIC, clean, site_ids_of, stamp, valid_date
from materialization import on_bill_create
from supplier_settlement import money

SOURCE = "fee_entry"
UNIT = "fees"


async def no_extra(cid, body):
    return {}, []


FEES = ur.Book(key="fee_register", model="fees", prefix="FE", name="Fee Register", who="Consultant", one="fee entry",
               lines_hint="", ref="fee", extra=no_extra)
AGREEMENT = {"prefix": "FA", "name": "Fee agreement", "item": "Kis kaam ki fees"}


def tds_in(value):
    tds = float(value or 0)
    if not 0 <= tds <= 30:
        raise HTTPException(400, "TDS 0 se 30% tak")
    return tds


async def fields(user, body):
    """Checked fields of a fee entry: the bill's head and money part."""
    from material_movements import valid_site
    cid = user["company_id"]
    day = valid_date(body.entry_date)
    party = await ur.party_of(FEES, cid, body.party_id)
    site = await valid_site(user, body.site_id) if body.site_id else None
    if not site:
        raise HTTPException(400, "Site chuniye")
    work = clean(body.work, 120, "Kaam")
    if not work:
        raise HTTPException(400, "Kaam / stage / visit likhiye")
    amount, gst, tds = money_in(body.amount, "Fees ki rakam"), gst_in(body.gst_percent), tds_in(body.tds_percent)
    head = {"bill_date": day, "due_date": day, "physical_receipt_date": day, "site_id": site["id"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_type": party["party_type"], "fee_work": work, "fee_tds_percent": tds,
            "fee_tds_expected": money(amount * tds / 100), "supplier_invoice_no": clean(body.party_bill_no, 40, "Consultant ka bill no") or None,
            "remarks": clean(body.remarks, 500, "Remarks")}
    return head, amounts(amount, gst, work, UNIT, "Fee entry")


async def create(user, body):
    ur.allowed(FEES, user, "create")
    if not ur.rights(FEES, user)["bill"]:
        raise HTTPException(403, "Fee entry khud bill hai: bill banane ki permission chahiye")
    cid = user["company_id"]
    head, part = await fields(user, body)
    bill = one_line_bill({"company_id": cid, "source": SOURCE, **head}, head["bill_date"], await get_bill_type_for_party(cid, head["party_type"]),
                         user, stamp(), part)
    bill["bill_no"] = await get_next_number(cid, "bill", "BILL")
    await db.bills.insert_one(dict(bill))
    await create_audit_log(cid, "bill", bill["id"], "create_fee_entry", user["id"], user.get("name", ""), after_data=bill)
    await on_bill_create(cid, bill["site_id"], bill["bill_date"], bill["total_amount"], bill["grand_total"])
    return await load(user, bill["id"])


async def own(user, bill_id):
    from transaction_queries import assert_site_access
    doc = await db.bills.find_one({"company_id": user["company_id"], "id": bill_id, "source": SOURCE}, PUBLIC)
    if not doc:
        raise HTTPException(404, "Fee entry nahi mili")
    assert_site_access(user, doc["site_id"])
    return doc


async def named(cid, rows):
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid, "id": {"$in": list({r["site_id"] for r in rows})}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    parties = {p["id"]: p["name"] for p in await db.parties.find({"company_id": cid, "id": {"$in": list({r["party_id"] for r in rows})}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    return [serialize_doc({**r, "site_name": sites.get(r["site_id"], ""), "party_name": parties.get(r["party_id"], "")}) for r in rows]


async def load(user, bill_id):
    return (await named(user["company_id"], [await own(user, bill_id)]))[0]


async def edit(user, bill_id, body):
    ur.allowed(FEES, user, "edit")
    if not ur.rights(FEES, user)["bill"]:
        raise HTTPException(403, "Fee entry khud bill hai: bill badalne ke liye bill ki permission chahiye")
    before = await own(user, bill_id)
    reason = ur.reason_of(body.reason)
    head, part = await fields(user, body)
    change = {**head, **part}
    if all(before.get(k) == v for k, v in change.items() if k != "line_items") and before.get("checked_status") != "rejected":
        raise HTTPException(409, "Kuch badla nahi hai")
    if change["party_type"] != before["party_type"]:
        change["bill_type"] = await get_bill_type_for_party(user["company_id"], change["party_type"])
    await rewrite_bill(user, before, change, reason)
    return await load(user, bill_id)


async def listing(user, date_from=None, date_to=None, site_ids=None, party_id=None):
    q = {"company_id": user["company_id"], "source": SOURCE}
    scope, wanted = site_ids_of(user), [s for s in (site_ids or "").split(",") if s]
    if scope or wanted:
        q["site_id"] = {"$in": [s for s in wanted if not scope or s in scope] if wanted else scope}
    if date_from or date_to:
        q["bill_date"] = {k: v for k, v in (("$gte", date_from), ("$lte", date_to)) if v}
    if party_id:
        q["party_id"] = party_id
    rows = await named(user["company_id"], await db.bills.find(q, {**PUBLIC, "line_items": 0}).sort([("bill_date", -1), ("created_at", -1)]).to_list(2000))
    live = [r for r in rows if r.get("checked_status") != "rejected"]
    total = {"entries": len(rows), "amount": money(sum(r["subtotal"] for r in live)), "gst": money(sum(r.get("gst_amount") or 0 for r in live)),
             "grand_total": money(sum(r["grand_total"] for r in live)), "tds": money(sum(r.get("fee_tds_expected") or 0 for r in live))}
    return {"entries": rows, "totals": total}


async def ensure_indexes():
    await db.bills.create_index([("company_id", 1), ("source", 1), ("bill_date", -1)], name="bill_source_date")

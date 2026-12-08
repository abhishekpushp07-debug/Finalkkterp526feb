"""Bills that are their own source (owner 2026-12-07, Kharcha ka Ek Niyam: 'Fee entry aur Govt demand khud hi bill hain'): one dated
line on one site for one party of the book's hisaab model. Made and changed only on their own screen (Edit with a reason, back to
Checking); a wrong one is Rejected in Checking like every bill. Dues only; kharcha is the payment."""
from fastapi import HTTPException

import usage_register as ur
from agreements import one_line_bill, rewrite_bill
from deps import (
    create_audit_log,
    db,
    get_bill_type_for_party,
    get_next_number,
    serialize_doc,
)
from labour_register import PUBLIC, site_ids_of, stamp
from materialization import on_bill_create


async def no_extra(cid, body):
    return {}, []


def can_write(book, user, action):
    ur.allowed(book, user, action)
    if not ur.rights(book, user)["bill"]:
        raise HTTPException(403, f"{book.name} ki entry khud bill hai: bill ki permission chahiye")


async def party_and_site(book, user, body):
    from material_movements import valid_site
    party = await ur.party_of(book, user["company_id"], body.party_id)
    site = await valid_site(user, body.site_id) if body.site_id else None
    if not site:
        raise HTTPException(400, "Site chuniye")
    return party, site


async def create(book, source, user, head, part):
    can_write(book, user, "create")
    cid = user["company_id"]
    bill = one_line_bill({"company_id": cid, "source": source, **head}, head["bill_date"], await get_bill_type_for_party(cid, head["party_type"]),
                         user, stamp(), part)
    bill["bill_no"] = await get_next_number(cid, "bill", "BILL")
    await db.bills.insert_one(dict(bill))
    await create_audit_log(cid, "bill", bill["id"], f"create_{source}", user["id"], user.get("name", ""), after_data=bill)
    await on_bill_create(cid, bill["site_id"], bill["bill_date"], bill["total_amount"], bill["grand_total"])
    return await load(user, source, bill["id"])


async def own(user, source, bill_id):
    from transaction_queries import assert_site_access
    doc = await db.bills.find_one({"company_id": user["company_id"], "id": bill_id, "source": source}, PUBLIC)
    if not doc:
        raise HTTPException(404, "Entry nahi mili")
    assert_site_access(user, doc["site_id"])
    return doc


async def named(cid, rows):
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid, "id": {"$in": list({r["site_id"] for r in rows})}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    parties = {p["id"]: p["name"] for p in await db.parties.find({"company_id": cid, "id": {"$in": list({r["party_id"] for r in rows})}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    return [serialize_doc({**r, "site_name": sites.get(r["site_id"], ""), "party_name": parties.get(r["party_id"], "")}) for r in rows]


async def load(user, source, bill_id):
    return (await named(user["company_id"], [await own(user, source, bill_id)]))[0]


async def edit(book, source, user, before, head, part, reason):
    can_write(book, user, "edit")
    change = {**head, **part}
    if all(before.get(k) == v for k, v in change.items() if k != "line_items") and before.get("checked_status") != "rejected":
        raise HTTPException(409, "Kuch badla nahi hai")
    if change["party_type"] != before["party_type"]:
        change["bill_type"] = await get_bill_type_for_party(user["company_id"], change["party_type"])
    await rewrite_bill(user, before, change, reason)
    return await load(user, source, before["id"])


async def find(user, source, date_from=None, date_to=None, site_ids=None, party_id=None):
    q = {"company_id": user["company_id"], "source": source}
    scope, wanted = site_ids_of(user), [s for s in (site_ids or "").split(",") if s]
    if scope or wanted:
        q["site_id"] = {"$in": [s for s in wanted if not scope or s in scope] if wanted else scope}
    if date_from or date_to:
        q["bill_date"] = {k: v for k, v in (("$gte", date_from), ("$lte", date_to)) if v}
    if party_id:
        q["party_id"] = party_id
    return await named(user["company_id"], await db.bills.find(q, {**PUBLIC, "line_items": 0}).sort([("bill_date", -1), ("created_at", -1)]).to_list(2000))


async def ensure_indexes():
    await db.bills.create_index([("company_id", 1), ("source", 1), ("bill_date", -1)], name="bill_source_date")

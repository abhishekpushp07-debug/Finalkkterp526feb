"""Phase 2.3 Transporter (owner 2026-12-07, Kharcha ka Ek Niyam M3): one trip = one date, one site, one transporter, the gaadi,
kahan se -> kahan, kya maal, the transporter's rate-list lines (trip / ton / km / din / ghanta) and any katauti (diesel ya maal humne
diya, nuksaan). A trip only makes the transporter's 'dena hai' through its bill; kharcha is the payment. Checking, Edit with a
reason, Cancel with a reason; never deleted; locked once billed."""
from uuid import uuid4

from fastapi import HTTPException

from deps import create_audit_log, db, get_next_number
from labour_register import (
    PUBLIC,
    UNCHECK,
    clean,
    lines_of,
    number,
    services_of,
    site_ids_of,
    stamp,
    valid_date,
)
from party_models import model_of
from rejected_rule import COUNTS, counting, counts
from supplier_settlement import money

ACTIONS = ("view", "create", "edit", "export")
MAX_CUTS = 10


def can(user, action):
    return bool(user and (user.get("is_owner") or user.get("is_super_admin")
                          or f"operations.trip_register.{action}" in (user.get("permission_keys") or [])))


def rights(user):
    return {a: can(user, a) for a in ACTIONS} | {"bill": bool(user.get("is_owner") or user.get("is_super_admin")
                                                            or "finance.bill.create" in (user.get("permission_keys") or []))}


async def trip_types(cid):
    types = await db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1, "label": 1, "hisaab_model": 1}).to_list(200)
    return [t["code"] for t in types if model_of(t) == "trip"]


async def transporter(cid, party_id):
    party = await db.parties.find_one({"company_id": cid, "id": party_id}, PUBLIC) if party_id else None
    if not party or party.get("party_type") not in await trip_types(cid):
        raise HTTPException(400, "Transporter chuniye (jis party type ka hisaab 'Trip' hai)")
    if party.get("status", "active") != "active":
        raise HTTPException(409, f"{party['name']} band hai; pehle Parties me chalu kariye")
    return party


async def transporters(user):
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid, "status": "active", "party_type": {"$in": await trip_types(cid)}},
                                    {"_id": 0, "id": 1, "name": 1, "party_type": 1, "item_category_ids": 1}).sort("name", 1).to_list(5000)
    services = await services_of(cid, parties)
    return [{"id": p["id"], "name": p["name"], "party_type": p["party_type"], "services": services[p["id"]]} for p in parties]


async def save_rate(user, body):
    from labour_register import save_rate as save
    await transporter(user["company_id"], body.party_id)
    return await save(user, body)


def cuts_of(rows):
    out = [{"label": clean(r.label, 80, "Katauti"), "amount": money(number(r.amount, "Katauti"))} for r in rows or []]
    out = [c for c in out if c["amount"]]
    if any(not c["label"] for c in out):
        raise HTTPException(400, "Har katauti ka naam likhiye (jaise: Diesel humne diya)")
    if len(out) > MAX_CUTS:
        raise HTTPException(400, f"Ek trip me {MAX_CUTS} se zyada katauti nahi")
    return out


async def double_fare(cid, challan_no):
    """Dohra bhaada: the supplier challan named on the trip already carries a transport charge."""
    if not challan_no:
        return []
    rows = await db.challans.find(counting({"company_id": cid, "party_type": "supplier", "transport_charge": {"$gt": 0},
                                            "$or": [{"challan_no": challan_no}, {"company_challan_no": challan_no}]}),
                                  {"_id": 0, "challan_no": 1, "challan_date": 1, "transport_charge": 1}).to_list(3)
    return [f"Dohra bhaada? Challan {c['challan_no']} ({c.get('challan_date', '')}) me pehle se transport charge Rs {c['transport_charge']:,.2f} hai. "
            "Supplier ko bhaada diya ho to yahan dobara na gine." for c in rows]


async def entry_fields(user, body):
    from material_movements import valid_site
    cid = user["company_id"]
    if not body.site_id:
        raise HTTPException(400, "Site chuniye")
    site = await valid_site(user, body.site_id)
    party = await transporter(cid, body.party_id)
    services = {s["item_id"]: s for s in (await services_of(cid, [party]))[party["id"]]}
    lines = [line for line in lines_of(body.lines, services, "work") if line["quantity"]]
    if not lines:
        raise HTTPException(400, "Kam se kam ek line me matra bhariye (trip, ton, km, din ya ghanta)")
    vehicle = clean(body.vehicle_no, 20, "Gaadi no").upper()
    if not vehicle:
        raise HTTPException(400, "Gaadi no likhiye")
    cuts = cuts_of(body.cuts)
    gross, cut = money(sum(line["amount"] for line in lines)), money(sum(c["amount"] for c in cuts))
    if cut > gross:
        raise HTTPException(400, "Katauti bhaade se zyada nahi ho sakti")
    return {"entry_date": valid_date(body.entry_date), "site_id": site["id"], "site_name": site["name"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_name": party["name"], "party_type": party["party_type"], "vehicle_no": vehicle,
            "from_place": clean(body.from_place, 80, "Kahan se"), "to_place": clean(body.to_place, 80, "Kahan tak"),
            "material": clean(body.material, 80, "Maal"), "supplier_challan_no": clean(body.supplier_challan_no, 40, "Supplier challan no"),
            "lines": lines, "cuts": cuts, "gross_amount": gross, "cut_amount": cut, "total_amount": money(gross - cut),
            "remarks": clean(body.remarks, 500, "Remarks")}


async def create_entry(user, body):
    cid = user["company_id"]
    fields = await entry_fields(user, body)
    now = stamp()
    doc = {"id": str(uuid4()), "company_id": cid, "entry_no": await get_next_number(cid, "trip_register", "TR"), **fields,
           "status": "active", "bill_id": None, "checked_status": "unchecked", "created_by": user["id"],
           "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    await db.trip_register.insert_one(dict(doc))
    await create_audit_log(cid, "trip_register", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    return {**doc, "warnings": await double_fare(cid, fields["supplier_challan_no"])}


async def load_entry(user, entry_id):
    from transaction_queries import assert_site_access
    doc = await db.trip_register.find_one({"company_id": user["company_id"], "id": entry_id}, PUBLIC)
    if not doc:
        raise HTTPException(404, "Trip nahi mili")
    assert_site_access(user, doc["site_id"])
    return doc


def editable(doc):
    if doc.get("status") == "cancelled":
        raise HTTPException(409, "Cancel hui trip badli nahi jaati")
    if doc.get("bill_id"):
        raise HTTPException(409, f"Is trip ka bill ({doc.get('bill_no') or 'ban chuka'}) ban gaya hai; ab yeh badal ya cancel nahi hoti")


def reason_of(text):
    reason = clean(text, 300, "Wajah")
    if len(reason) < 3:
        raise HTTPException(400, "Wajah likhiye (kam se kam 3 akshar)")
    return reason


async def edit_entry(user, entry_id, body):
    before = await load_entry(user, entry_id)
    editable(before)
    reason = reason_of(body.reason)
    fields = await entry_fields(user, body)
    changed = sorted(k for k in fields if before.get(k) != fields[k] and k not in ("site_name", "party_name", "project_id", "party_type"))
    if not changed and before.get("checked_status") != "rejected":     # a Rejected trip may be sent back unchanged (Edit = correction)
        raise HTTPException(409, "Kuch badla nahi hai")
    now = stamp()
    edit = {"at": now, "by": user["id"], "by_name": user.get("name", ""), "reason": reason, "changes": changed,
            "was_status": before.get("checked_status") or "unchecked"}
    result = await db.trip_register.update_one(
        {"company_id": user["company_id"], "id": entry_id, "status": "active", "bill_id": {"$in": [None, ""]}},
        {"$set": {**fields, "checked_status": "unchecked", "updated_at": now, "updated_by": user["id"]}, "$unset": UNCHECK, "$push": {"edits": edit}})
    if not result.modified_count:
        raise HTTPException(409, "Trip abhi badal nahi sakti (bill ban gaya ya cancel ho gayi)")
    after = await load_entry(user, entry_id)
    await create_audit_log(user["company_id"], "trip_register", entry_id, "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return {**after, "warnings": await double_fare(user["company_id"], fields["supplier_challan_no"])}


async def cancel_entry(user, entry_id, reason):
    before = await load_entry(user, entry_id)
    editable(before)
    reason = reason_of(reason)
    now = stamp()
    result = await db.trip_register.update_one(
        {"company_id": user["company_id"], "id": entry_id, "status": "active", "bill_id": {"$in": [None, ""]}},
        {"$set": {"status": "cancelled", "cancel_reason": reason, "cancelled_at": now, "cancelled_by": user["id"],
                  "cancelled_by_name": user.get("name", ""), "updated_at": now}})
    if not result.modified_count:
        raise HTTPException(409, "Trip abhi cancel nahi ho sakti")
    after = await load_entry(user, entry_id)
    await create_audit_log(user["company_id"], "trip_register", entry_id, "cancel", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return after


def query_of(user, date_from=None, date_to=None, site_ids=None, party_id=None, status=None, billed=None, vehicle_no=None):
    q = {"company_id": user["company_id"]}
    scope = site_ids_of(user, site_ids)
    if scope:
        q["site_id"] = {"$in": scope}
    if date_from or date_to:
        q["entry_date"] = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    if party_id:
        q["party_id"] = party_id
    if status in ("active", "cancelled"):
        q["status"] = status
    if vehicle_no:
        q["vehicle_no"] = vehicle_no.strip().upper()
    if billed is not None:
        q["bill_id"] = {"$nin": [None, ""]} if billed else {"$in": [None, ""]}
        if not billed:
            q.update(COUNTS)                    # a final Rejected trip is never "Bill baaki" (fixed by Edit)
    return q


async def find_entries(user, limit=2000, **filters):
    return await db.trip_register.find(query_of(user, **filters), PUBLIC).sort([("entry_date", -1), ("created_at", -1)]).to_list(limit)


def totals_of(rows):
    live = [r for r in rows if r.get("status") != "cancelled" and counts(r)]
    total = lambda pick: money(sum(r.get("total_amount") or 0 for r in live if pick(r)))
    return {"trips": len(live), "amount": total(lambda r: True), "cuts": money(sum(r.get("cut_amount") or 0 for r in live)),
            "billed": total(lambda r: r.get("bill_id")), "unbilled": total(lambda r: not r.get("bill_id")),
            "cancelled": len([r for r in rows if r.get("status") == "cancelled"]),
            "rejected": len([r for r in rows if r.get("status") != "cancelled" and not counts(r)])}


async def ensure_indexes():
    await db.trip_register.create_index([("company_id", 1), ("id", 1)], unique=True, name="tr_entry_id")
    await db.trip_register.create_index([("company_id", 1), ("site_id", 1), ("entry_date", -1)], name="tr_site_date")
    await db.trip_register.create_index([("company_id", 1), ("party_id", 1), ("entry_date", -1)], name="tr_party_date")
    await db.trip_register.create_index([("company_id", 1), ("checked_status", 1), ("created_at", -1)], name="tr_checking")

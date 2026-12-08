"""Usage registers (owner 2026-12-07, Kharcha ka Ek Niyam M3 Trip, M4a Kiraya): one entry = one date, one site, one party whose type
keeps this book's hisaab, the party's rate-list lines and any katauti (diesel ya maal humne diya, nuksaan). An entry only makes the
party's 'dena hai' through its bill; kharcha is the payment. Checking, Edit with a reason, Cancel with a reason; never deleted; locked
once billed. Each book adds its own fields (Book.extra) and keeps its own collection, numbers, permission and wording."""
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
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
from rejected_rule import COUNTS, counts
from supplier_settlement import money

ACTIONS = ("view", "create", "edit")
MAX_CUTS = 10
NAMES = ("site_name", "party_name", "project_id", "party_type")
BILLS = {"trip_register": ("trip", "Trip Register", "transporter", "trips"), "kiraya_register": ("kiraya", "Kiraya Register", "kiraya party", "entries")}


def usage_bill(bill):
    """(ref, name, who, ones) for a bill made from a usage register, else None."""
    book = BILLS.get(bill.get("source"))
    return book if book and bill.get(f"{book[0]}_entry_ids") else None


@dataclass(frozen=True)
class Book:
    key: str            # collection, Checking module, audit entity, bill source
    model: str          # the party type's hisaab model
    prefix: str         # entry number prefix
    name: str           # 'Trip Register'
    who: str            # 'Transporter'
    one: str            # 'trip' / 'entry'
    lines_hint: str     # what a line's matra is
    ref: str            # bill fields <ref>_entry_ids / <ref>_refs / <ref>_group_id
    extra: Callable[[str, object], Awaitable[tuple[dict, list]]]   # (cid, body) -> (own fields, warnings)
    ref_extra: Callable[[dict], dict] = lambda entry: {}           # what the bill's list of entries shows beside each number


def can(book, user, action):
    return bool(user and (user.get("is_owner") or user.get("is_super_admin")
                          or f"operations.{book.key}.{action}" in (user.get("permission_keys") or [])))


def rights(book, user):
    return {a: can(book, user, a) for a in ACTIONS} | {"bill": bool(user.get("is_owner") or user.get("is_super_admin")
                                                                  or "finance.bill.create" in (user.get("permission_keys") or []))}


def allowed(book, user, action):
    if not can(book, user, action):
        raise HTTPException(403, f"{book.name} {'entry' if action == 'create' else 'badalne'} ki permission chahiye")


async def book_types(book, cid):
    types = await db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1, "label": 1, "hisaab_model": 1}).to_list(200)
    return [t["code"] for t in types if model_of(t) == book.model]


async def party_of(book, cid, party_id):
    party = await db.parties.find_one({"company_id": cid, "id": party_id}, PUBLIC) if party_id else None
    if not party or party.get("party_type") not in await book_types(book, cid):
        raise HTTPException(400, f"{book.who} chuniye (jis party type ka hisaab '{book.model.title()}' hai)")
    if party.get("status", "active") != "active":
        raise HTTPException(409, f"{party['name']} band hai; pehle Parties me chalu kariye")
    return party


async def open_entries(book, cid, party_type):
    return await db[book.key].count_documents({"company_id": cid, "party_type": party_type, "status": "active", "bill_id": {"$in": [None, ""]}})


async def parties(book, user):
    cid = user["company_id"]
    rows = await db.parties.find({"company_id": cid, "status": "active", "party_type": {"$in": await book_types(book, cid)}},
                                 {"_id": 0, "id": 1, "name": 1, "party_type": 1, "item_category_ids": 1}).sort("name", 1).to_list(5000)
    services = await services_of(cid, rows)
    return [{"id": p["id"], "name": p["name"], "party_type": p["party_type"], "services": services[p["id"]]} for p in rows]


async def save_rate(book, user, body):
    from labour_register import save_rate as save
    await party_of(book, user["company_id"], body.party_id)
    return await save(user, body)


def cuts_of(rows):
    out = [{"label": clean(r.label, 80, "Katauti"), "amount": money(number(r.amount, "Katauti"))} for r in rows or []]
    out = [c for c in out if c["amount"]]
    if any(not c["label"] for c in out):
        raise HTTPException(400, "Har katauti ka naam likhiye (jaise: Diesel humne diya)")
    if len(out) > MAX_CUTS:
        raise HTTPException(400, f"Ek entry me {MAX_CUTS} se zyada katauti nahi")
    return out


async def entry_fields(book, user, body):
    from material_movements import valid_site
    cid = user["company_id"]
    if not body.site_id:
        raise HTTPException(400, "Site chuniye")
    site = await valid_site(user, body.site_id)
    party = await party_of(book, cid, body.party_id)
    services = {s["item_id"]: s for s in (await services_of(cid, [party]))[party["id"]]}
    lines = [line for line in lines_of(body.lines, services, "work") if line["quantity"]]
    if not lines:
        raise HTTPException(400, f"Kam se kam ek line me matra bhariye ({book.lines_hint})")
    own, warnings = await book.extra(cid, body)
    cuts = cuts_of(body.cuts)
    gross, cut = money(sum(line["amount"] for line in lines)), money(sum(c["amount"] for c in cuts))
    if cut > gross:
        raise HTTPException(400, "Katauti rakam se zyada nahi ho sakti")
    return {"entry_date": valid_date(body.entry_date), "site_id": site["id"], "site_name": site["name"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_name": party["name"], "party_type": party["party_type"], **own,
            "lines": lines, "cuts": cuts, "gross_amount": gross, "cut_amount": cut, "total_amount": money(gross - cut),
            "remarks": clean(body.remarks, 500, "Remarks")}, warnings


async def create_entry(book, user, body):
    allowed(book, user, "create")
    cid = user["company_id"]
    fields, warnings = await entry_fields(book, user, body)
    now = stamp()
    doc = {"id": str(uuid4()), "company_id": cid, "entry_no": await get_next_number(cid, book.key, book.prefix), **fields,
           "status": "active", "bill_id": None, "checked_status": "unchecked", "created_by": user["id"],
           "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    await db[book.key].insert_one(dict(doc))
    await create_audit_log(cid, book.key, doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    return {**doc, "warnings": warnings}


async def load_entry(book, user, entry_id):
    from transaction_queries import assert_site_access
    doc = await db[book.key].find_one({"company_id": user["company_id"], "id": entry_id}, PUBLIC)
    if not doc:
        raise HTTPException(404, f"{book.one.title()} nahi mili")
    assert_site_access(user, doc["site_id"])
    return doc


def editable(book, doc):
    if doc.get("status") == "cancelled":
        raise HTTPException(409, f"Cancel hui {book.one} badli nahi jaati")
    if doc.get("bill_id"):
        raise HTTPException(409, f"Is {book.one} ka bill ({doc.get('bill_no') or 'ban chuka'}) ban gaya hai; ab yeh badal ya cancel nahi hoti")


def reason_of(text):
    reason = clean(text, 300, "Wajah")
    if len(reason) < 3:
        raise HTTPException(400, "Wajah likhiye (kam se kam 3 akshar)")
    return reason


async def edit_entry(book, user, entry_id, body):
    allowed(book, user, "edit")
    before = await load_entry(book, user, entry_id)
    editable(book, before)
    reason = reason_of(body.reason)
    fields, warnings = await entry_fields(book, user, body)
    changed = sorted(k for k in fields if before.get(k) != fields[k] and k not in NAMES)
    if not changed and before.get("checked_status") != "rejected":     # a Rejected entry may be sent back unchanged (Edit = correction)
        raise HTTPException(409, "Kuch badla nahi hai")
    now = stamp()
    edit = {"at": now, "by": user["id"], "by_name": user.get("name", ""), "reason": reason, "changes": changed,
            "was_status": before.get("checked_status") or "unchecked"}
    result = await db[book.key].update_one(
        {"company_id": user["company_id"], "id": entry_id, "status": "active", "bill_id": {"$in": [None, ""]}},
        {"$set": {**fields, "checked_status": "unchecked", "updated_at": now, "updated_by": user["id"]}, "$unset": UNCHECK, "$push": {"edits": edit}})
    if not result.modified_count:
        raise HTTPException(409, f"{book.one.title()} abhi badal nahi sakti (bill ban gaya ya cancel ho gayi)")
    after = await load_entry(book, user, entry_id)
    await create_audit_log(user["company_id"], book.key, entry_id, "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return {**after, "warnings": warnings}


async def cancel_entry(book, user, entry_id, reason):
    allowed(book, user, "edit")
    before = await load_entry(book, user, entry_id)
    editable(book, before)
    reason = reason_of(reason)
    now = stamp()
    result = await db[book.key].update_one(
        {"company_id": user["company_id"], "id": entry_id, "status": "active", "bill_id": {"$in": [None, ""]}},
        {"$set": {"status": "cancelled", "cancel_reason": reason, "cancelled_at": now, "cancelled_by": user["id"],
                  "cancelled_by_name": user.get("name", ""), "updated_at": now}})
    if not result.modified_count:
        raise HTTPException(409, f"{book.one.title()} abhi cancel nahi ho sakti")
    after = await load_entry(book, user, entry_id)
    await create_audit_log(user["company_id"], book.key, entry_id, "cancel", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return after


def query_of(user, date_from=None, date_to=None, site_ids=None, party_id=None, status=None, billed=None, extra=None):
    q = {"company_id": user["company_id"], **(extra or {})}
    scope = site_ids_of(user, site_ids)
    if scope:
        q["site_id"] = {"$in": scope}
    if date_from or date_to:
        q["entry_date"] = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    if party_id:
        q["party_id"] = party_id
    if status in ("active", "cancelled"):
        q["status"] = status
    if billed is not None:
        q["bill_id"] = {"$nin": [None, ""]} if billed else {"$in": [None, ""]}
        if not billed:
            q.update(COUNTS)                    # a final Rejected entry is never "Bill baaki" (fixed by Edit)
    return q


async def find_entries(book, user, limit=2000, **filters):
    return await db[book.key].find(query_of(user, **filters), PUBLIC).sort([("entry_date", -1), ("created_at", -1)]).to_list(limit)


def totals_of(rows):
    live = [r for r in rows if r.get("status") != "cancelled" and counts(r)]
    total = lambda pick: money(sum(r.get("total_amount") or 0 for r in live if pick(r)))
    return {"trips": len(live), "entries": len(live), "amount": total(lambda r: True), "cuts": money(sum(r.get("cut_amount") or 0 for r in live)),
            "billed": total(lambda r: r.get("bill_id")), "unbilled": total(lambda r: not r.get("bill_id")),
            "cancelled": len([r for r in rows if r.get("status") == "cancelled"]),
            "rejected": len([r for r in rows if r.get("status") != "cancelled" and not counts(r)])}


async def ensure_indexes(book, short):
    await db[book.key].create_index([("company_id", 1), ("id", 1)], unique=True, name=f"{short}_entry_id")
    await db[book.key].create_index([("company_id", 1), ("site_id", 1), ("entry_date", -1)], name=f"{short}_site_date")
    await db[book.key].create_index([("company_id", 1), ("party_id", 1), ("entry_date", -1)], name=f"{short}_party_date")
    await db[book.key].create_index([("company_id", 1), ("checked_status", 1), ("created_at", -1)], name=f"{short}_checking")

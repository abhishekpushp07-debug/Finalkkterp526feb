"""Data Masters Delete (owner rule 2026-12-01): the record stays (status "deleted"), leaves every list and every new
entry; old entries keep the name they were saved with. Blocked while another master still uses it."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log

GONE = {"$ne": "deleted"}

# (shown as, other collection, its field, this master's field, name shown) — "other.field" holds "this.field".
CHECKS = {
    "units": (("Item Categories", "item_categories", "id", "item_category_ids", "name"),
              ("Units (as base unit)", "units", "base_unit_id", "id", "symbol"),
              ("Site Works", "site_works", "unit_id", "id", "name")),
    "item_categories": (("Items / Services", "items", "category_id", "id", "name"),
                        ("Parties", "parties", "item_category_ids", "id", "name"),
                        ("Sub-categories", "item_categories", "parent_id", "id", "name")),
    "expense_categories": (("Sub-categories", "expense_categories", "parent_id", "id", "name"),),
    "hsn_codes": (("Items", "items", "hsn_code", "code", "name"),),
    "site_works": (("Subcontract thekas", "subcontracts", "work_id", "id", "party_name"),),
}


async def live(collection, cid, record_id, label):
    doc = await db[collection].find_one({"company_id": cid, "id": record_id, "status": GONE}, {"_id": 0})
    if not doc:
        raise HTTPException(404, f"{label} not found")
    return doc


def _names(names):
    shown = ", ".join(str(n or "—") for n in names[:5])
    return shown + (f" and {len(names) - 5} more" if len(names) > 5 else "")


async def uses(collection, cid, docs):
    """{record id: ["Item Categories: A, B", ...]}: where each master is still used by another live master, in one read per check."""
    found = {d["id"]: [] for d in docs}
    for label, other, field, own, key in CHECKS.get(collection, ()):
        owners = {}
        for d in docs:
            value = d.get(own)
            for v in value if isinstance(value, list) else [value]:
                if v not in (None, ""):
                    owners.setdefault(v, []).append(d["id"])
        if not owners:
            continue
        wanted = {field: {"$in": list(owners)}}
        groups = await db[other].aggregate([
            {"$match": {"company_id": cid, "status": GONE, **wanted}},
            {"$unwind": f"${field}"},
            {"$match": wanted},
            {"$group": {"_id": f"${field}", "names": {"$push": f"${key}"}}},
        ]).to_list(None)
        names = {}
        for g in groups:
            for record_id in owners.get(g["_id"], []):
                names.setdefault(record_id, []).extend(g["names"])
        for record_id, shown in names.items():
            if shown:
                found[record_id].append(f"{label}: {_names(sorted(shown, key=lambda n: str(n).lower()))}")
    return found


def in_use_text(label, found):
    return f"{label} is still in use — {'; '.join(found)}. Remove it there first, then delete."


async def in_use_map(collection, label, cid, match=None):
    """Every live master of this kind that cannot be deleted now, with the same words the Delete would answer."""
    fields = {"_id": 0, "id": 1, **{own: 1 for *_, own, _ in CHECKS.get(collection, ())}}
    docs = await db[collection].find({"company_id": cid, "status": GONE, **(match or {})}, fields).to_list(5000)
    found = await uses(collection, cid, docs)
    return {"in_use": {record_id: in_use_text(label, rows) for record_id, rows in found.items() if rows}}


async def blockers(collection, cid, doc):
    """Where this master is still used by another master, in words."""
    return (await uses(collection, cid, [doc]))[doc["id"]]


async def delete_master(collection, entity, label, cid, record_id, user, protected=None):
    doc = await live(collection, cid, record_id, label)
    if protected and protected(doc):
        raise HTTPException(409, protected(doc))
    found = await blockers(collection, cid, doc)
    if found:
        raise HTTPException(409, in_use_text(label, found))
    now = datetime.now(timezone.utc).isoformat()
    change = {"status": "deleted", "deleted_at": now, "deleted_by": user["id"], "deleted_by_name": user.get("name"), "updated_at": now}
    await db[collection].update_one({"company_id": cid, "id": record_id}, {"$set": change})
    await create_audit_log(cid, entity, record_id, "delete", user["id"], user.get("name", ""), before_data=doc, after_data={**doc, **change})
    return {"message": f"{label} deleted"}

"""Data Masters Delete (owner rule 2026-12-01): the record stays (status "deleted"), leaves every list and every new
entry; old entries keep the name they were saved with. Blocked while another master still uses it."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log

GONE = {"$ne": "deleted"}


async def live(collection, cid, record_id, label):
    doc = await db[collection].find_one({"company_id": cid, "id": record_id, "status": GONE}, {"_id": 0})
    if not doc:
        raise HTTPException(404, f"{label} not found")
    return doc


def _names(rows, key="name"):
    shown = ", ".join(str(r.get(key) or "—") for r in rows[:5])
    return shown + (f" and {len(rows) - 5} more" if len(rows) > 5 else "")


async def _uses(collection, query, key="name"):
    return await db[collection].find({**query, "status": GONE}, {"_id": 0, key: 1}).limit(50).to_list(50)


async def blockers(collection, cid, doc):
    """Where this master is still used by another master, in words."""
    company, found = {"company_id": cid}, []
    checks = {
        "units": [("Item Categories", "item_categories", {"id": {"$in": doc.get("item_category_ids") or []}}, "name"),
                  ("Units (as base unit)", "units", {"base_unit_id": doc["id"]}, "symbol")],
        "item_categories": [("Items / Services", "items", {"category_id": doc["id"]}, "name"),
                            ("Parties", "parties", {"item_category_ids": doc["id"]}, "name"),
                            ("Sub-categories", "item_categories", {"parent_id": doc["id"]}, "name")],
        "expense_categories": [("Sub-categories", "expense_categories", {"parent_id": doc["id"]}, "name")],
        "hsn_codes": [("Items", "items", {"hsn_code": doc.get("code")}, "name")],
    }.get(collection, [])
    for label, other, query, key in checks:
        rows = await _uses(other, {**company, **query}, key)
        if rows:
            found.append(f"{label}: {_names(rows, key)}")
    return found


async def delete_master(collection, entity, label, cid, record_id, user, protected=None):
    doc = await live(collection, cid, record_id, label)
    if protected and protected(doc):
        raise HTTPException(409, protected(doc))
    found = await blockers(collection, cid, doc)
    if found:
        raise HTTPException(409, f"{label} is still in use — {'; '.join(found)}. Remove it there first, then delete.")
    now = datetime.now(timezone.utc).isoformat()
    change = {"status": "deleted", "deleted_at": now, "deleted_by": user["id"], "deleted_by_name": user.get("name"), "updated_at": now}
    await db[collection].update_one({"company_id": cid, "id": record_id}, {"$set": change})
    await create_audit_log(cid, entity, record_id, "delete", user["id"], user.get("name", ""), before_data=doc, after_data={**doc, **change})
    return {"message": f"{label} deleted"}

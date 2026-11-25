"""The company's own usual chapter order: one saved list per company. The builder opens with it and the automatic monthly book is printed in it.
Only this package's own collection (universal_book_settings) is written: one record per company, kept under the company's id."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import raw_db

SETTINGS = raw_db.universal_book_settings
NONE = {"order": [], "saved_by": "", "saved_at": ""}


async def read(company_id, known):
    """The saved order without any chapter that no longer exists; an empty order means none is saved."""
    row = await SETTINGS.find_one({"_id": company_id}, {"_id": 0, "order": 1, "saved_by": 1, "saved_at": 1}) or {}
    order = [key for key in row.get("order") or [] if key in known]
    return {"order": order, "saved_by": row.get("saved_by") or "", "saved_at": row.get("saved_at") or ""} if order else dict(NONE)


async def save(user, order, known):
    """Keep this order as the company's usual one. An empty list, or the book's built-in order, removes the saved one."""
    order = list(dict.fromkeys(order))
    if set(order) - set(known):
        raise HTTPException(400, "A chosen chapter no longer exists. Open the builder again and retry.")
    if [*order, *(key for key in known if key not in order)] == list(known):
        order = []
    await SETTINGS.update_one({"_id": user["company_id"]},
                              {"$set": {"order": order, "saved_by": user.get("name") or "", "saved_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    return await read(user["company_id"], known)

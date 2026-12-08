"""Bounded transaction pages with stable BSON cursors and optional exact counts."""
import asyncio

from bson import ObjectId
from fastapi import HTTPException


def site_scope(user: dict, requested: str | None = None) -> dict:
    ids = list(dict.fromkeys(s.strip() for s in (requested or "").split(",") if s.strip()))
    allowed = user.get("assigned_site_ids", [])
    restricted = allowed and not (user.get("is_owner") or user.get("is_admin"))
    if requested is not None and not ids:
        raise HTTPException(400, "site_id cannot be empty")
    if restricted and ids and not set(ids).issubset(allowed):
        raise HTTPException(403, "You don't have access to this site")
    selected = ids or (allowed if restricted else [])
    return {"site_id": {"$in": selected}} if selected else {}


def assert_site_access(user: dict, site_id: str):
    site_scope(user, site_id)


async def transaction_page(collection, query, date_field, page, limit,
                           cursor_date=None, cursor_id=None, include_total=True, projection=None, oldest=False):
    """Newest first; oldest=True (the screen's Recent First turned off) walks the same rows from the oldest."""
    if page < 1 or limit < 1:
        raise HTTPException(400, "page and limit must be positive")
    limit = min(limit, 200)
    if bool(cursor_date) != bool(cursor_id):
        raise HTTPException(400, "Both cursor_date and cursor_id are required")
    filtered = dict(query)
    if cursor_id:
        if not ObjectId.is_valid(cursor_id):
            raise HTTPException(400, "Invalid cursor_id")
        past = "$gt" if oldest else "$lt"
        boundary = {"$or": [
            {date_field: {past: cursor_date}},
            {date_field: cursor_date, "_id": {past: ObjectId(cursor_id)}},
        ]}
        filtered = {"$and": [filtered, boundary]}
    skip = 0 if cursor_id else (page - 1) * limit
    if skip > 10000:
        raise HTTPException(400, "Use cursor pagination beyond 10,000 records")
    cursor = (collection.find(filtered, projection or {"line_items": 0})
              .sort([(date_field, 1 if oldest else -1), ("_id", 1 if oldest else -1)])
              .skip(skip).limit(limit + 1).max_time_ms(10000))
    if include_total:
        docs, total = await asyncio.gather(cursor.to_list(limit + 1), collection.count_documents(query, maxTimeMS=10000))
    else:
        docs, total = await cursor.to_list(limit + 1), None
    has_more = len(docs) > limit
    docs = docs[:limit]
    next_cursor = {}
    if has_more and docs:
        next_cursor = {"cursor_date": docs[-1].get(date_field, ""), "cursor_id": str(docs[-1]["_id"])}
    for doc in docs:
        doc.pop("_id", None)
    return docs, {"total": total, "page": page, "limit": limit,
                  "pages": (total + limit - 1) // limit if total is not None else None,
                  "has_more": has_more, "next_cursor": next_cursor}
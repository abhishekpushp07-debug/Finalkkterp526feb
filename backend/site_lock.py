"""Inactive site = view only (owner rule 2026-11-22): no new entry and no change on its entries.
Reading, export and checking stay open. One lock for the whole app: it sits in the save wrapper every entry write passes through."""
import time

from fastapi import HTTPException

SITE_FIELDS = ("site_id", "source_site_id", "destination_site_id", "office_site_id", "from_site_id", "to_site_id")
# Marks a reader or a checker leaves on an entry: they move no account, so they stay open.
OPEN_FIELDS = {"first_opened_at", "opened_by", "open_count", "page_session_id", "last_opened_at", "checked_status", "checked_at", "checked_by",
               "checked_by_name", "checker_comment", "flag_reason", "flagged_at", "flagged_by", "flagged_by_name", "flag_cleared_at", "flag_cleared_by",
               "updated_at"}
# The site status door itself, backup restore / company reset, scheduled jobs and the platform panel are not entries.
FREE_PATHS = ("/api/site-inactive/", "/api/admin/", "/api/cron/", "/api/ceo/")
TTL_SECONDS = 5
_cache = {}
_entries = None


def message(name):
    return f"{name or 'Yeh'} site inactive hai — sirf dekhne ke liye. Nayi entry ya badlaav nahi ho sakta. Owner site ko dobara active kare to entry khulegi."


def entry_collections():
    global _entries
    if _entries is None:
        from checking_types import TYPES
        from site_inactive_facts import ENTRY_TYPES
        _entries = (set(ENTRY_TYPES) | set(TYPES) | {"stock_transfers", "interest_entries", "other_expenses", "p2_deals"}) - {"inventory_stock"}
    return _entries


def forget(company_id):
    _cache.pop(company_id, None)


async def inactive_sites(database, company_id):
    hit = _cache.get(company_id)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    rows = await database.sites.find({"company_id": company_id, "status": "inactive"}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)
    names = {row["id"]: row.get("name") for row in rows}
    _cache[company_id] = (time.monotonic() + TTL_SECONDS, names)
    return names


def written(value):
    """The field sets an update, a pipeline or a replacement writes."""
    if isinstance(value, list):
        return [stage.get(key) for stage in value for key in ("$set", "$addFields", "$replaceWith") if isinstance(stage.get(key), dict)]
    if not isinstance(value, dict):
        return []
    if any(key.startswith("$") for key in value):
        return [value.get(key) for key in ("$set", "$setOnInsert") if isinstance(value.get(key), dict)]
    return [value]


def only_marks(update):
    """True when an update touches nothing but opening / checking marks."""
    if not isinstance(update, dict) or not update or not all(key.startswith("$") for key in update):
        return False
    return all(isinstance(fields, dict) and set(fields) <= OPEN_FIELDS for fields in update.values())


async def assert_open(collection, context, docs, update=None):
    """Before a write: `docs` are the entries about to be created or changed, plus the values being written."""
    if not context or not context.get("actor") or context.get("method") == "GET" or collection.name not in entry_collections():
        return
    if (context.get("path") or "").startswith(FREE_PATHS) or (update is not None and only_marks(update)):
        return
    sites = {doc.get(field) for doc in docs if isinstance(doc, dict) for field in SITE_FIELDS}
    sites = {site for site in sites if isinstance(site, str) and site}
    if not sites:
        return
    closed = await inactive_sites(collection.database, context["actor"]["company_id"])
    hit = next((site for site in sites if site in closed), None)
    if hit:
        raise HTTPException(409, message(closed[hit]))

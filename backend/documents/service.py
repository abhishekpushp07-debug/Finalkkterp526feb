"""Rules for entry photos: who may see, add or remove them, and the small helpers around that."""
import time
from collections import OrderedDict

from fastapi import HTTPException

from deps import db
from transaction_queries import assert_site_access
from .drivers import ALLOWED_TYPES, MAX_BYTES, active_name, driver

# module -> (collection, permission prefix)
MODULES = {
    "bills": ("bills", "finance.bill"),
    "challans": ("challans", "operations.challan"),
    "payments": ("payments", "finance.payment"),
    "roznamcha_expenses": ("roznamcha_expenses", "finance.roznamcha"),
    "expenses": ("expenses", "finance.expense"),
}
PER_ENTRY = 30
CHUNK_BYTES = 512 * 1024
NEEDS = {"view": ("view",), "add": ("create", "edit"), "remove": ("edit",)}
# Every photo is tagged with party, site and entry date (owner rule) so a finished site's photos can be found later.
DATE_FIELD = {"bills": "bill_date", "challans": "challan_date", "payments": "payment_date",
              "roznamcha_expenses": "expense_date", "expenses": "expense_date"}
ENTITY_FIELDS = {"_id": 0, "id": 1, "site_id": 1, "checked_status": 1, "attachments": 1, "is_deleted": 1,
                 "party_id": 1, "paid_to": 1, **{field: 1 for field in set(DATE_FIELD.values())}}


def has(user, key):
    return bool(user.get("is_super_admin") or key in user.get("permission_keys", []))


def can(user, module, need):
    prefix = MODULES[module][1]
    keys = [f"{prefix}.{action}" for action in NEEDS[need]]
    if need == "view":
        keys.append("workflow.checking.view")
    return any(has(user, key) for key in keys)


async def load_entity(module, entity_id, user, need):
    if module not in MODULES:
        raise HTTPException(400, "Photos cannot be attached to this kind of entry")
    if not can(user, module, need):
        raise HTTPException(403, {"view": "You cannot see photos of this entry",
                                  "add": "You cannot add photos to this entry",
                                  "remove": "You cannot remove photos from this entry"}[need])
    entity = await db[MODULES[module][0]].find_one(
        {"id": entity_id, "company_id": user["company_id"]}, ENTITY_FIELDS)
    if not entity or entity.get("is_deleted"):
        raise HTTPException(404, "Entry not found")
    if entity.get("site_id"):
        assert_site_access(user, entity["site_id"])
    if need == "add":
        note = await photo_block(entity, user["company_id"])
        if note:
            raise HTTPException(409, note)
    return entity


INACTIVE_PHOTO_NOTE = "This site is inactive. Photos cannot be added — the owner can reactivate the site to add photos."


async def photo_block(entity, company_id):
    """Owner rule: an inactive site takes entries but no new photos."""
    if not entity.get("site_id"):
        return None
    site = await db.sites.find_one({"id": entity["site_id"], "company_id": company_id}, {"_id": 0, "status": 1})
    return INACTIVE_PHOTO_NOTE if (site or {}).get("status") == "inactive" else None


async def tags_for(module, entity, company_id):
    party = await db.parties.find_one({"id": entity.get("party_id"), "company_id": company_id}, {"_id": 0, "name": 1}) if entity.get("party_id") else None
    site = await db.sites.find_one({"id": entity.get("site_id"), "company_id": company_id}, {"_id": 0, "name": 1}) if entity.get("site_id") else None
    return {"party_id": entity.get("party_id"), "party_name": (party or {}).get("name") or entity.get("paid_to"),
            "site_id": entity.get("site_id"), "site_name": (site or {}).get("name"), "entry_date": entity.get(DATE_FIELD[module])}


def files_of(entity):
    return [a for a in entity.get("attachments") or [] if isinstance(a, dict) and a.get("id")]


def locked_for(entity, user):
    return entity.get("checked_status") == "checked" and not user.get("is_owner")


_health = {"at": 0.0, "name": None, "ok": False, "error": None}


async def storage_status():
    name = active_name()
    if name and (_health["name"] != name or time.monotonic() - _health["at"] > 300 or not _health["ok"]):
        try:
            await driver(name).health()
            _health.update(ok=True, error=None)
        except HTTPException as error:
            _health.update(ok=False, error=error.detail)
        _health.update(at=time.monotonic(), name=name)
    ready = bool(name) and _health["ok"]
    return {"ready": ready, "driver": name, "label": driver(name).label if name else None,
            "message": None if ready else (_health["error"] if name else "Photo storage is not set up yet"),
            "max_mb": MAX_BYTES // (1024 * 1024), "per_entry": PER_ENTRY, "chunk_bytes": CHUNK_BYTES,
            "accepted": ALLOWED_TYPES}


class ThumbCache:
    """Small in-memory cache so galleries do not re-read previews from storage."""

    def __init__(self, budget=48 * 1024 * 1024):
        self.items, self.size, self.budget = OrderedDict(), 0, budget

    def get(self, key):
        if key in self.items:
            self.items.move_to_end(key)
            return self.items[key]
        return None

    def put(self, key, data):
        if key in self.items or len(data) > self.budget // 8:
            return
        self.items[key] = data
        self.size += len(data)
        while self.size > self.budget:
            _, old = self.items.popitem(last=False)
            self.size -= len(old)


thumbs = ThumbCache()

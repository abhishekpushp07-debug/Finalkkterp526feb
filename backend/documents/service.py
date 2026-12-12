"""Rules for entry photos: who may see, add or remove them, and the small helpers around that."""
from collections import OrderedDict

from fastapi import HTTPException

from access_control.salary_scope import restricted_salary_sites, salary_payment_pipeline
from deps import db
from transaction_queries import assert_site_access
from .drivers import ALLOWED_TYPES, MAX_BYTES, choose, driver, supabase_config, supabase_key_problem


def kind(collection, perm, date, site="site_id", party="party_id", name=None, edit=True, parent=None, private=False):
    return {"collection": collection, "perm": perm, "date": date, "site": site, "party": party, "name": name,
            "edit": edit, "parent": parent, "private": private}


# Every entry type that reaches Checking can carry photos (owner: "har jagah image ki jagah, optional").
MODULES = {
    "bills": kind("bills", "finance.bill", "bill_date"),
    "challans": kind("challans", "operations.challan", "challan_date"),
    "payments": kind("payments", "finance.payment", "payment_date"),
    "roznamcha_expenses": kind("roznamcha_expenses", "finance.roznamcha", "expense_date", name="paid_to"),
    "expenses": kind("expenses", "finance.expense", "expense_date", name="paid_to"),
    "govt_receipts": kind("govt_receipts", "finance.receipt", "receipt_date", party=None),
    "p2_deals": kind("p2_deals", "finance.p2", "deal_date", site="office_site_id", party="counterparty_party_id", name="counterparty_name"),
    "p2_receipts": kind("p2_receipts", "finance.p2", "receipt_date", party=None, parent=("p2_deals", "p2_deal_id")),
    "salary_payments": kind("salary_payments", "finance.salary", "payment_date", site=None, party="staff_id", name="staff_name"),
    "staff_advances": kind("staff_advances", "finance.advance", "advance_date", party="staff_party_id", name="staff_name", edit=False),
    "loans_v2": kind("loans_v2", "finance.loan", "start_date", party="lender_party_id", name="lender_name"),
    "loan_disbursements_v2": kind("loan_disbursements_v2", "finance.loan", "date", party=None, parent=("loans_v2", "loan_id")),
    "loan_payments_v2": kind("loan_payments_v2", "finance.loan", "date", party=None, parent=("loans_v2", "loan_id")),
    "fd_master": kind("fd_master", "finance.fd_bg", "start_date", party=None, name="bank_name"),
    "fd_cash_movements": kind("fd_cash_movements", "finance.fd_bg", "movement_date", party=None),
    "bg_master": kind("bg_master", "finance.fd_bg", "issue_date", party=None, name="beneficiary_name"),
    "bg_charges": kind("bg_charges", "finance.fd_bg", "charge_date", party=None),
    "other_income": kind("other_income", "operations.other_income", "income_date", party=None, name="received_from"),
    "labour_register": kind("labour_register", "operations.labour_register", "entry_date"),
    "trip_register": kind("trip_register", "operations.trip_register", "entry_date"),
    "kiraya_register": kind("kiraya_register", "operations.kiraya_register", "entry_date"),
    "site_transfers_v2": kind("site_transfers_v2", "operations.site_transfer", "transfer_date", site="source_site_id", party=None, name="destination_site_name"),
    "stock_transactions": kind("stock_transactions", "operations.inventory", "txn_date"),
    "stock_counts": kind("stock_counts", "operations.stock_count", "count_date", party=None, edit=False),
    "roznamcha_entries": kind("roznamcha_entries", "finance.roznamcha", "entry_date", name="wallet_name"),
    "opening_balances": kind("opening_balances", "masters.opening_balance", "effective_date", party="staff_party_id", name="entity_name"),
    # PC parchi / photo: seen only with a PC right, never through the general Checking right; the officer's name is not put on the photo tag.
    "pc_entries": kind("pc_entries", "finance.pc", "pc_date", party=None, private=True),
}
PER_ENTRY = 30
CHUNK_BYTES = 512 * 1024


def has(user, key):
    return bool(user.get("is_super_admin") or key in user.get("permission_keys", []))


def can(user, module, need):
    cfg = MODULES[module]
    actions = {"view": ("view",), "add": ("create", "edit"), "remove": ("edit",) if cfg["edit"] else ("create",)}[need]
    keys = [f"{cfg['perm']}.{action}" for action in actions]
    if need == "view":
        keys.append(f"{cfg['perm']}.approve" if cfg["private"] else "workflow.checking.view")
    return any(has(user, key) for key in keys)


def site_of(module, entity):
    return entity.get(MODULES[module]["site"]) if MODULES[module]["site"] else entity.get("_parent_site")


async def load_entity(module, entity_id, user, need):
    if module not in MODULES:
        raise HTTPException(400, "Photos cannot be attached to this kind of entry")
    if not can(user, module, need):
        raise HTTPException(403, {"view": "You cannot see photos of this entry",
                                  "add": "You cannot add photos to this entry",
                                  "remove": "You cannot remove photos from this entry"}[need])
    cfg = MODULES[module]
    fields = {"_id": 0, "id": 1, "checked_status": 1, "attachments": 1, "is_deleted": 1, cfg["date"]: 1, "site_id": 1}
    for key in ("site", "party", "name"):
        if cfg[key]:
            fields[cfg[key]] = 1
    if cfg["parent"]:
        fields[cfg["parent"][1]] = 1
    entity = await db[cfg["collection"]].find_one({"id": entity_id, "company_id": user["company_id"]}, fields)
    if not entity or entity.get("is_deleted"):
        raise HTTPException(404, "Entry not found")
    if module == "salary_payments" and restricted_salary_sites(user):   # same wall as the Salary payments list: the whole parent slip
        if not await db.salary_payments.aggregate(salary_payment_pipeline(user, {"id": entity_id}) + [{"$limit": 1}]).to_list(1):
            raise HTTPException(403, "Salary record includes sites outside your access")
    if cfg["parent"] and not entity.get("site_id"):
        up = await db[cfg["parent"][0]].find_one({"id": entity.get(cfg["parent"][1]), "company_id": user["company_id"]},
                                                 {"_id": 0, "site_id": 1, "office_site_id": 1})
        entity["_parent_site"] = (up or {}).get("site_id") or (up or {}).get("office_site_id")
    elif cfg["parent"]:
        entity["_parent_site"] = entity["site_id"]
    if site_of(module, entity):
        assert_site_access(user, site_of(module, entity))
    if need == "add":
        note = await photo_block(module, entity, user["company_id"])
        if note:
            raise HTTPException(409, note)
    return entity


INACTIVE_PHOTO_NOTE = "This site is inactive. Photos cannot be added — the owner can reactivate the site to add photos."


async def photo_block(module, entity, company_id):
    """Owner rule: an inactive site takes entries but no new photos."""
    site_id = site_of(module, entity)
    if not site_id:
        return None
    site = await db.sites.find_one({"id": site_id, "company_id": company_id}, {"_id": 0, "status": 1})
    return INACTIVE_PHOTO_NOTE if (site or {}).get("status") == "inactive" else None


async def tags_for(module, entity, company_id):
    cfg = MODULES[module]
    party_id = entity.get(cfg["party"]) if cfg["party"] else None
    site_id = site_of(module, entity)
    party = await db.parties.find_one({"id": party_id, "company_id": company_id}, {"_id": 0, "name": 1}) if party_id else None
    site = await db.sites.find_one({"id": site_id, "company_id": company_id}, {"_id": 0, "name": 1}) if site_id else None
    return {"party_id": party_id, "party_name": (party or {}).get("name") or (entity.get(cfg["name"]) if cfg["name"] else None),
            "site_id": site_id, "site_name": (site or {}).get("name"), "entry_date": entity.get(cfg["date"])}


def files_of(entity):
    return [a for a in entity.get("attachments") or [] if isinstance(a, dict) and a.get("id")]


def locked_for(entity, user):
    return entity.get("checked_status") == "checked" and not user.get("is_owner")


async def storage_status():
    name = await choose()
    key_problem = supabase_key_problem()
    preferred = "supabase" if supabase_config() or key_problem else name
    fallback = bool(name and preferred == "supabase" and name != "supabase")
    message = None
    if not name:
        message = "Photo storage is not set up yet"
    elif key_problem:
        message = key_problem + ". Until then new photos are kept safely in Emergent storage"
    elif fallback:
        message = "Supabase is not reachable right now, so new photos are kept safely in Emergent storage"
    return {"ready": bool(name), "driver": name, "preferred": preferred, "fallback": fallback,
            "label": driver(name).label if name else None, "message": message,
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

    def drop(self, key):
        old = self.items.pop(key, None)
        if old is not None:
            self.size -= len(old)


thumbs = ThumbCache()

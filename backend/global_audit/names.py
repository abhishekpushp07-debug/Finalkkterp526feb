"""Plain words for History (owner rule 2026-12-02): names for the ids inside changes ("Cement, Steel"; the ids stay in a
click box), and finding a record's whole History by its name or number."""
import asyncio
import re

from deps import db

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
# Same order as the History title (frontend services/historyPlaces.js).
NAME_KEYS = ("name", "title", "code", "fd_number", "bg_number", "company_challan_no", "challan_no", "bill_no", "invoice_no", "payment_no",
             "expense_no", "receipt_no", "transfer_no", "deal_no", "loan_no", "pc_no", "entry_no", "slip_no", "staff_name", "employee_name",
             "vehicle_no", "party_name", "account_name", "bank_name")
LOOKUP = ("sites", "projects", "parties", "items", "item_categories", "expense_categories", "units", "users", "bank_accounts", "vehicles",
          "labour_categories", "equipment", "hsn_codes", "bg_purposes", "fd_master", "bg_master", "salary_staff", "loans_v2",
          "roznamcha_wallets", "pc_officers", "designations", "challans", "bills", "payments", "p2_deals", "site_works", "subcontracts", "client_companies")
MAX_IDS = 400


def _collect(value, found, depth=0):
    if isinstance(value, str) and UUID.match(value):
        found.add(value)
    elif depth < 3 and isinstance(value, list):
        for v in value[:200]:
            _collect(v, found, depth + 1)
    elif depth < 3 and isinstance(value, dict):
        for v in list(value.values())[:200]:
            _collect(v, found, depth + 1)


def label(doc):
    name = next((doc[k] for k in NAME_KEYS if isinstance(doc.get(k), str) and doc[k].strip()), "")
    symbol = doc.get("symbol") if isinstance(doc.get("symbol"), str) else ""
    return f"{name} ({symbol})" if symbol and name and name != symbol else name or symbol


async def id_names(cid, events):
    """{id: plain name} for every id an event's changes hold, read from this company's records only."""
    found = set()
    for e in events:
        for change in (e.get("changed_fields") or {}).values():
            if isinstance(change, dict):
                _collect(change.get("old"), found)
                _collect(change.get("new"), found)
    if not found:
        return {}
    ids = sorted(found)[:MAX_IDS]
    fields = {"_id": 0, "id": 1, "symbol": 1, **{k: 1 for k in NAME_KEYS}}

    async def read(collection):
        return await db[collection].find({"company_id": cid, "id": {"$in": ids}}, fields).to_list(len(ids))

    names = {}
    if cid in found:
        company = await db.companies.find_one({"id": cid}, {"_id": 0, "name": 1})
        if company and company.get("name"):
            names[cid] = company["name"]
    for rows in await asyncio.gather(*(read(c) for c in LOOKUP)):
        for doc in rows:
            text = label(doc)
            if text:
                names.setdefault(doc["id"], text)
    return names


SEARCH_CAP = 200


async def records_named(base, text):
    """Record ids (at most SEARCH_CAP) whose saved name or number holds this text, so their whole History can be shown."""
    rx = {"$regex": re.escape(text), "$options": "i"}
    match = {**base, "$or": [{f"{side}.{k}": rx} for side in ("new_values", "old_values") for k in (*NAME_KEYS, "symbol")]}
    rows = await db.audit_logs.aggregate([{"$match": match}, {"$group": {"_id": "$record_id"}}, {"$limit": SEARCH_CAP}], maxTimeMS=10000).to_list(SEARCH_CAP)
    return [r["_id"] for r in rows if r["_id"]]

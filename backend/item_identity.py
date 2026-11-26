"""Item identity chain: a category owns its items and units; a party deals in the categories attached to it."""
import math
import re

from fastapi import HTTPException

from deps import db

KINDS = ("material", "service")


def tidy(text):
    return re.sub(r"\s+", " ", text or "").strip()


def same_text(value):
    return {"$regex": f"^{re.escape(value)}$", "$options": "i"}


async def category_links(company_id, ids, keep=(), party_type=None):
    """De-duplicated category ids; every newly added one must be an active category of this company.
    Owner rule 2026-11-26: a supplier deals in material categories only, every other party in service categories only
    (links that already exist stay as they are)."""
    ids = list(dict.fromkeys(i for i in (ids or []) if i))
    fresh = [i for i in ids if i not in set(keep)]
    if fresh:
        active = await db.item_categories.find({"company_id": company_id, "id": {"$in": fresh}, "status": "active"},
                                               {"_id": 0, "id": 1, "name": 1, "kind": 1}).to_list(len(fresh))
        if len(active) != len(fresh):
            raise HTTPException(400, "Choose active item categories only")
        if party_type:
            want = party_kind(party_type)
            wrong = next((c for c in active if c.get("kind", "material") != want), None)
            if wrong:
                raise HTTPException(400, f"'{wrong['name']}' {wrong.get('kind', 'material')} category hai. "
                                         + ("Supplier par sirf material category judti hai." if want == "material"
                                            else "Supplier ke alawa har party par sirf service category judti hai."))
    return ids


def party_kind(party_type):
    """Which category kind a party type may be linked to: supplier = material, everyone else = service."""
    return "material" if party_type == "supplier" else "service"


async def categories_by_id(company_id):
    rows = await db.item_categories.find({"company_id": company_id}, {"_id": 0}).to_list(2000)
    return {c["id"]: c for c in rows}


async def party_categories(company_id, party_id):
    """Active categories a party deals in: [{id, name, kind}], by name."""
    party = await db.parties.find_one({"id": party_id, "company_id": company_id}, {"_id": 0, "item_category_ids": 1})
    ids = (party or {}).get("item_category_ids") or []
    if not ids:
        return []
    rows = await db.item_categories.find({"company_id": company_id, "id": {"$in": ids}, "status": "active"},
                                         {"_id": 0, "id": 1, "name": 1, "kind": 1}).sort("name", 1).to_list(2000)
    return [{"id": c["id"], "name": c["name"], "kind": c.get("kind", "material")} for c in rows]


async def assert_party_items(company_id, party_id, item_ids, already=()):
    """Server side of 'Category jodo': an entry of a party carries only items of the categories attached to that party."""
    ids = [i for i in dict.fromkeys(item_ids) if i and i not in set(already)]
    if not ids or not party_id:
        return
    allowed = [c["id"] for c in await party_categories(company_id, party_id)]
    if not allowed:
        raise HTTPException(400, "Is party par koi item category nahi judi hai. Pehle party mein 'Category jodo', phir entry save karo.")
    outside = await db.items.find_one({"company_id": company_id, "id": {"$in": ids}, "category_id": {"$nin": allowed}}, {"_id": 0, "name": 1})
    if outside:
        raise HTTPException(400, f"Item '{outside['name']}' is party ki item categories mein nahi hai. Party mein woh category jodo ya doosra item chuno.")


async def category_counts(company_id):
    """{category_id: {"items": n, "units": n, "parties": n}} of active records."""
    counts = {}
    sources = (("items", db.items, "category_id", {"status": {"$ne": "inactive"}}, False),
               ("units", db.units, "item_category_ids", {"status": "active"}, True),
               ("parties", db.parties, "item_category_ids", {"status": "active"}, True))
    for label, collection, field, extra, is_list in sources:
        pipeline = [{"$match": {"company_id": company_id, **extra}}]
        if is_list:
            pipeline.append({"$unwind": f"${field}"})
        pipeline.append({"$group": {"_id": f"${field}", "n": {"$sum": 1}}})
        for row in await collection.aggregate(pipeline).to_list(5000):
            if row["_id"]:
                counts.setdefault(row["_id"], {"items": 0, "units": 0, "parties": 0})[label] = row["n"]
    return counts


async def service_item_ids(company_id, item_ids):
    """Those of the given items that belong to a service category: services never keep stock."""
    ids = [i for i in item_ids if i]
    services = await db.item_categories.distinct("id", {"company_id": company_id, "kind": "service"}) if ids else []
    if not services:
        return set()
    return set(await db.items.distinct("id", {"company_id": company_id, "id": {"$in": ids}, "category_id": {"$in": services}}))


async def reject_service_items(company_id, item_ids):
    """A stock receipt (challan, GRN, opening stock, stock increase) accepts material items only."""
    if await service_item_ids(company_id, item_ids):
        raise HTTPException(400, "Service items do not keep stock. Enter a service on a bill as a Service / work line.")


def unit_choice(unit, symbols, default=None):
    return {"id": unit["id"], "name": unit["name"], "symbol": unit["symbol"],
            "is_primary": bool(default) and unit["symbol"].lower() == default.lower(),
            "conversion_factor": unit.get("conversion_factor", 1.0) if unit.get("base_unit_id") else 1.0,
            "base_unit_symbol": symbols.get(unit.get("base_unit_id"))}


async def units_by_category(company_id):
    units = await db.units.find({"company_id": company_id}, {"_id": 0}).sort("name", 1).to_list(2000)
    symbols = {u["id"]: u["symbol"] for u in units}
    active = [u for u in units if u.get("status") == "active"]
    grouped = {}
    for unit in active:
        for category_id in unit.get("item_category_ids") or []:
            grouped.setdefault(category_id, []).append(unit)
    return grouped, symbols, active


async def describe_items(company_id, items):
    """Attach the category name/kind and the units allowed by each item's category."""
    categories = await categories_by_id(company_id)
    grouped, symbols, _ = await units_by_category(company_id)
    for item in items:
        category = categories.get(item.get("category_id"))
        item["category_name"] = category["name"] if category else item.get("category")
        item["category_kind"] = (category or {}).get("kind", "material")
        item["valid_units"] = [unit_choice(u, symbols, item.get("unit")) for u in grouped.get(item.get("category_id"), [])]
    return items


LIVE = {"status": {"$ne": "cancelled"}}
LAST_RATE_SOURCES = (  # collection, date field, lines field, extra filter, label
    ("bills", "bill_date", "line_items", LIVE, "Bill"),
    ("challans", "challan_date", "line_items", LIVE, "Challan"),
    # Only GRNs typed as GRNs: the stock row a challan creates by itself carries the challan's own rate.
    ("stock_transactions", "txn_date", "items", {**LIVE, "txn_type": "grn_receive", "source_challan_id": None}, "GRN"),
)


async def last_purchase(company_id, party_id, item_ids):
    """Latest rate and unit this party actually charged for each item (its own bills, challans and GRNs)."""
    wanted, found = set(item_ids), {}
    if not wanted or not party_id:
        return {}
    for name, date, field, extra, label in LAST_RATE_SOURCES:
        docs = await db[name].find(
            {"company_id": company_id, "party_id": party_id, f"{field}.item_id": {"$in": list(wanted)}, **extra},
            {"_id": 0, date: 1, "created_at": 1, f"{field}.item_id": 1, f"{field}.rate": 1, f"{field}.unit": 1},
        ).sort([(date, -1), ("created_at", -1)]).limit(100).to_list(100)
        for doc in docs:
            stamp = (doc.get(date) or "", doc.get("created_at") or "")
            for line in doc.get(field, []):
                item_id = line.get("item_id")
                if item_id in wanted and (line.get("rate") or 0) > 0 and (item_id not in found or stamp > found[item_id]["stamp"]):
                    found[item_id] = {"stamp": stamp, "rate": line["rate"], "unit": line.get("unit"), "date": doc.get(date), "source": label}
    return {item_id: {k: v for k, v in row.items() if k != "stamp"} for item_id, row in found.items()}


async def unit_used(company_id, symbol):
    """True when any posted entry or stock position already carries this unit."""
    pattern = same_text(symbol)
    for name, field in (("challans", "line_items.unit"), ("bills", "line_items.unit"),
                        ("stock_transactions", "items.unit"), ("inventory_stock", "unit")):
        if await db[name].find_one({"company_id": company_id, field: pattern}, {"_id": 0, "id": 1}):
            return True
    return False


async def unit_fields(company_id, request, before=None):
    """Validated unit fields for create (before=None) or update."""
    from validators import validate_enum_field, VALID_UNIT_TYPES
    name, symbol = tidy(request.name), tidy(request.symbol)
    if not name or not symbol:
        raise HTTPException(400, "Unit name and symbol are required")
    validate_enum_field(request.unit_type, VALID_UNIT_TYPES, "unit_type")
    unit_type = request.unit_type.lower().strip()
    own_id = (before or {}).get("id")
    clash = await db.units.find_one({"company_id": company_id, "status": "active", "id": {"$ne": own_id},
        "$or": [{"symbol": same_text(symbol)}, {"name": same_text(name)}, {"symbol": same_text(name)}, {"name": same_text(symbol)}]},
        {"_id": 0, "symbol": 1, "name": 1})
    if clash:
        raise HTTPException(400, f"Unit '{clash['symbol']}' ({clash['name']}) already exists")
    base_id, factor = request.base_unit_id or None, float(request.conversion_factor or 1)
    if not math.isfinite(factor) or factor <= 0:
        raise HTTPException(400, "conversion_factor must be > 0")
    if base_id:
        base = await db.units.find_one({"id": base_id, "company_id": company_id}, {"_id": 0})
        if not base or base["id"] == own_id:
            raise HTTPException(400, "Choose another unit as the base unit")
        if base.get("base_unit_id"):
            raise HTTPException(400, f"{base['symbol']} is itself measured in another unit; choose that unit as the base")
        if base.get("unit_type") != unit_type:
            raise HTTPException(400, "The base unit must be of the same type")
        if own_id and await db.units.find_one({"company_id": company_id, "base_unit_id": own_id}, {"_id": 0, "id": 1}):
            raise HTTPException(400, "Other units are measured in this unit; it cannot get a base unit of its own")
    else:
        factor = 1.0
    if before:
        conversion_changed = base_id != (before.get("base_unit_id") or None) or (
            base_id and abs(factor - float(before.get("conversion_factor") or 1)) > 1e-12)
        if (symbol != before["symbol"] or conversion_changed) and await unit_used(company_id, before["symbol"]):
            raise HTTPException(409, "This unit is already used in entries; its symbol and conversion cannot be changed. Add a new unit instead.")
    # A unit needs no category of its own: a category ticks the units it uses (owner's order: units first).
    kept = (before or {}).get("item_category_ids") or []
    categories = kept if request.item_category_ids is None else await category_links(company_id, request.item_category_ids, kept)
    return {"name": name, "symbol": symbol, "unit_type": unit_type, "conversion_factor": factor,
            "base_unit_id": base_id, "item_category_ids": categories}


async def category_fields(company_id, request, before=None):
    name = tidy(request.name)
    if not name:
        raise HTTPException(400, "Category name is required")
    clash = await db.item_categories.find_one({"company_id": company_id, "name": same_text(name),
                                               "id": {"$ne": (before or {}).get("id")}}, {"_id": 0, "status": 1})
    if clash:
        hint = "" if clash.get("status") == "active" else " (inactive: activate it instead)"
        raise HTTPException(400, f"Item category '{name}' already exists{hint}")
    kind = (request.kind or (before or {}).get("kind") or "material").lower().strip()
    if kind not in KINDS:
        raise HTTPException(400, "Category type must be material or service")
    if before and kind != before.get("kind", "material") and await db.items.find_one(
            {"company_id": company_id, "category_id": before["id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This category already has items; its type (material/service) cannot be changed")
    return {"name": name, "code": tidy(request.code) or None, "parent_id": request.parent_id,
            "description": tidy(request.description) or None, "kind": kind}


async def category_unit_ids(company_id, request, before=None):
    """Units ticked on the category form. None = an edit that did not send them (links stay as they are)."""
    if request.unit_ids is None and before:
        return None
    ids = list(dict.fromkeys(i for i in (request.unit_ids or []) if i))
    if not ids:
        raise HTTPException(400, "Tick at least one unit for this category (add the unit first if the list is empty)")
    linked = set(await db.units.distinct("id", {"company_id": company_id, "item_category_ids": before["id"]})) if before else set()
    fresh = [i for i in ids if i not in linked]
    if fresh and len(await db.units.distinct("id", {"company_id": company_id, "id": {"$in": fresh}, "status": "active"})) != len(fresh):
        raise HTTPException(400, "Choose active units of this company only")
    return ids


async def link_units(company_id, category_id, unit_ids, now):
    """The ticks of the category form ARE the unit-category mapping. Inactive units are not on the form, so they are left alone."""
    await db.units.update_many({"company_id": company_id, "status": "active", "item_category_ids": category_id, "id": {"$nin": unit_ids}},
                               {"$pull": {"item_category_ids": category_id}, "$set": {"updated_at": now}})
    await db.units.update_many({"company_id": company_id, "id": {"$in": unit_ids}, "item_category_ids": {"$ne": category_id}},
                               {"$addToSet": {"item_category_ids": category_id}, "$set": {"updated_at": now}})


async def category_units(company_id):
    """{category_id: [{id, symbol, name}]} of active units, by symbol."""
    grouped = {}
    rows = await db.units.find({"company_id": company_id, "status": "active"}, {"_id": 0, "id": 1, "symbol": 1, "name": 1, "item_category_ids": 1}).sort("symbol", 1).to_list(2000)
    for unit in rows:
        for category_id in unit.get("item_category_ids") or []:
            grouped.setdefault(category_id, []).append({"id": unit["id"], "symbol": unit["symbol"], "name": unit["name"]})
    return grouped


async def item_fields(company_id, request, before=None):
    """Validated item fields: the category is the item's identity; a unit on the item is optional (legacy default)."""
    name = tidy(request.name)
    if not name:
        raise HTTPException(400, "Item name is required")
    if len(name) > 200:
        raise HTTPException(400, "Item name too long (max 200 characters)")
    previous = (before or {}).get("category_id")
    category = None
    if request.category_id:
        category = await db.item_categories.find_one({"company_id": company_id, "id": request.category_id}, {"_id": 0})
        if not category or (category.get("status") != "active" and request.category_id != previous):
            raise HTTPException(400, "Choose an active item category")
    elif tidy(request.category):
        category = await db.item_categories.find_one({"company_id": company_id, "status": "active",
                                                      "name": same_text(tidy(request.category))}, {"_id": 0})
        if not category:
            raise HTTPException(400, f"Invalid item category: '{request.category}'. Must be an active category.")
    elif not before or previous:
        raise HTTPException(400, "Choose the item category first")
    unit = tidy(request.unit) or None
    if unit:
        master = await db.units.find_one({"company_id": company_id, "status": "active",
            "$or": [{"symbol": same_text(unit)}, {"name": same_text(unit)}]}, {"_id": 0, "symbol": 1})
        if master:
            unit = master["symbol"]
        elif not before or (before.get("unit") or "") != unit:
            raise HTTPException(400, f"Invalid unit: '{unit}'. Must be an active unit.")
    if category:
        clash = await db.items.find_one({"company_id": company_id, "category_id": category["id"], "name_lower": name.lower(),
            "status": {"$ne": "inactive"}, "id": {"$ne": (before or {}).get("id")}}, {"_id": 0, "id": 1})
        if clash:
            raise HTTPException(400, f"'{name}' already exists in {category['name']}")
    return {"name": name, "name_lower": name.lower(), "code": tidy(request.code) or None, "unit": unit,
            "hsn_code": tidy(request.hsn_code) or None, "description": tidy(request.description) or None,
            "category_id": category["id"] if category else None,
            "category": category["name"] if category else (before or {}).get("category")}

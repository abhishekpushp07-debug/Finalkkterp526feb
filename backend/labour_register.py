"""Labour Register (owner guideline 2026-11-26): one date, one site, one contractor per entry. Attendance (service × count × rate)
and work done (service × quantity × unit × rate). The entry is the contractor's service challan: its own LR number, Checking,
no stock, no kharcha (a contractor's kharcha is the payment). It never shows in the Challan list. Nothing is deleted: a
mistake is edited (back to unchecked) or cancelled with a reason; once billed it is locked."""
import calendar
import math
import re
from datetime import datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from rejected_rule import COUNTS, counts
from supplier_settlement import money

ACTIONS = ("view", "create", "edit", "export")
DAY_TYPES = {"full": ("Poora din", 1.0), "half": ("Aadha din", 0.5), "overtime": ("Overtime", 1.0)}
NOT_CONTRACTOR = ("supplier", "staff", "lender")
PUBLIC = {"_id": 0}
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def can(user, action):
    return bool(user and (user.get("is_owner") or user.get("is_super_admin")
                          or f"operations.labour_register.{action}" in (user.get("permission_keys") or [])))


def rights(user):
    from labour_deals import boss
    return {a: can(user, a) for a in ACTIONS} | {"bill": bool(user.get("is_owner") or user.get("is_super_admin")
                                                            or "finance.bill.create" in (user.get("permission_keys") or [])), "boss": boss(user)}


def clean(text, limit, what="Text"):
    text = " ".join((text or "").split())
    if len(text) > limit:
        raise HTTPException(400, f"{what}: {limit} akshar se zyada nahi")
    return text


def valid_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise HTTPException(400, "Date sahi nahi hai")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, "Date sahi nahi hai") from None
    if value > today():
        raise HTTPException(400, "Aage ki tareekh ki entry nahi banti")
    return value


def number(value, what):
    value = float(value or 0)
    if not math.isfinite(value) or value < 0 or round(value, 4) != value:
        raise HTTPException(400, f"{what} zero ya usse zyada ho, 4 ank tak")
    return value


def site_ids_of(user, requested=None):
    from transaction_queries import site_scope
    return site_scope(user, ",".join(requested) if requested else None).get("site_id", {}).get("$in")


# ── Contractors, their services and the rate list ─────────────────────────────

async def contractor(cid, party_id):
    party = await db.parties.find_one({"company_id": cid, "id": party_id}, PUBLIC) if party_id else None
    if not party or party.get("party_type") in NOT_CONTRACTOR:
        raise HTTPException(400, "Contractor chuniye (supplier, staff aur lender register me nahi aate)")
    if party.get("status", "active") != "active":
        raise HTTPException(409, f"{party['name']} band hai; pehle Parties me chalu kariye")
    return party


async def services_of(cid, parties):
    """{party_id: [service]} from each party's own service categories; with units and the rate-list rate."""
    cat_ids = list({c for p in parties for c in (p.get("item_category_ids") or [])})
    cats = {c["id"]: c for c in await db.item_categories.find({"company_id": cid, "id": {"$in": cat_ids}, "kind": "service", "status": "active"},
                                                             {"_id": 0, "id": 1, "name": 1}).to_list(None)} if cat_ids else {}
    items = await db.items.find({"company_id": cid, "category_id": {"$in": list(cats)}, "status": {"$ne": "inactive"}},
                                {"_id": 0, "id": 1, "name": 1, "category_id": 1, "unit": 1}).sort("name", 1).to_list(None) if cats else []
    units = {}
    for u in await db.units.find({"company_id": cid, "status": "active", "item_category_ids": {"$in": list(cats)}},
                                 {"_id": 0, "symbol": 1, "item_category_ids": 1}).sort("symbol", 1).to_list(None) if cats else []:
        for c in u.get("item_category_ids") or []:
            units.setdefault(c, []).append(u["symbol"])
    rates = {(r["party_id"], r["item_id"]): r for r in await db.service_rates.find(
        {"company_id": cid, "party_id": {"$in": [p["id"] for p in parties]}}, PUBLIC).to_list(None)} if parties else {}
    out = {}
    for p in parties:
        mine = set(p.get("item_category_ids") or [])
        out[p["id"]] = [{"item_id": i["id"], "name": i["name"], "category_id": i["category_id"], "category": cats[i["category_id"]]["name"],
                         "units": units.get(i["category_id"], []),
                         "rate": (rates.get((p["id"], i["id"])) or {}).get("rate", 0.0),
                         "rate_unit": (rates.get((p["id"], i["id"])) or {}).get("unit") or (units.get(i["category_id"]) or [i.get("unit") or ""])[0],
                         "rate_updated_at": (rates.get((p["id"], i["id"])) or {}).get("updated_at")}
                        for i in items if i["category_id"] in mine]
    return out


async def contractors(user):
    cid = user["company_id"]
    parties = await db.parties.find({"company_id": cid, "status": "active", "party_type": {"$nin": list(NOT_CONTRACTOR)}},
                                    {"_id": 0, "id": 1, "name": 1, "party_type": 1, "item_category_ids": 1}).sort("name", 1).to_list(5000)
    services = await services_of(cid, parties)
    return [{"id": p["id"], "name": p["name"], "party_type": p["party_type"], "services": services[p["id"]]} for p in parties]


async def save_rate(user, body):
    cid = user["company_id"]
    party = await contractor(cid, body.party_id)
    service = next((s for s in (await services_of(cid, [party]))[party["id"]] if s["item_id"] == body.item_id), None)
    if not service:
        raise HTTPException(400, "Yeh service is contractor ki service category me nahi hai")
    unit = clean(body.unit, 20) or service["rate_unit"]
    if service["units"] and unit not in service["units"]:
        raise HTTPException(400, f"Unit {', '.join(service['units'])} me se chuniye")
    rate = money(number(body.rate, "Rate"))
    now = stamp()
    before = await db.service_rates.find_one({"company_id": cid, "party_id": party["id"], "item_id": service["item_id"]}, PUBLIC)
    fields = {"rate": rate, "unit": unit, "updated_at": now, "updated_by": user["id"], "updated_by_name": user.get("name", "")}
    if before:
        await db.service_rates.update_one({"company_id": cid, "id": before["id"]}, {"$set": fields})
        after = {**before, **fields}
    else:
        after = {"id": str(uuid4()), "company_id": cid, "party_id": party["id"], "item_id": service["item_id"], **fields, "created_at": now}
        await db.service_rates.insert_one(dict(after))
    await create_audit_log(cid, "service_rate", after["id"], "update" if before else "create", user["id"], user.get("name", ""),
                           before_data=before, after_data=after)
    return after


# ── Entries ───────────────────────────────────────────────────────────────────

def lines_of(rows, services, kind):
    out = []
    for row in rows or []:
        service = services.get(row.item_id)
        if not service:
            raise HTTPException(400, "Har line ki service is contractor ki service list se chuniye")
        rate = money(number(row.rate, "Rate"))
        if kind == "attendance":
            if row.day_type not in DAY_TYPES:
                raise HTTPException(400, "Din: poora, aadha ya overtime")
            count = number(row.count, "Ginti")
            line = {"item_id": service["item_id"], "item_name": service["name"], "category": service["category"], "day_type": row.day_type,
                    "day_label": DAY_TYPES[row.day_type][0], "count": count, "unit": "din", "rate": rate,
                    "amount": money(count * rate * DAY_TYPES[row.day_type][1])}
        else:
            unit = clean(row.unit, 20) or service["rate_unit"]
            if service["units"] and unit not in service["units"]:
                raise HTTPException(400, f"{service['name']}: unit {', '.join(service['units'])} me se chuniye")
            quantity = number(row.quantity, "Matra")
            line = {"item_id": service["item_id"], "item_name": service["name"], "category": service["category"], "unit": unit,
                    "quantity": quantity, "rate": rate, "amount": money(quantity * rate)}
        out.append(line)
    if len(out) > 50:
        raise HTTPException(400, "Ek entry me 50 se zyada line nahi")
    return out


DEAL_KEYS = ("deal_id", "deal_part_id", "deal_part_name", "deal_method", "fixed_deal")   # only on an entry put under a deal's part
THEKA_KEYS = ("work_id", "work_name", "subcontract_id", "sc_record", "sc_deal_id")    # only on an entry put under a Subcontract theka (S4) / deal stage (C2)


async def entry_fields(user, body, kept_part=None, before=None):
    from material_movements import valid_site
    cid = user["company_id"]
    if not body.site_id:
        raise HTTPException(400, "Site chuniye")
    site = await valid_site(user, body.site_id)
    party = await contractor(cid, body.party_id)
    services = {s["item_id"]: s for s in (await services_of(cid, [party]))[party["id"]]}
    attendance, work = lines_of(body.attendance, services, "attendance"), lines_of(body.work, services, "work")
    if not any(l["count"] for l in attendance) and not any(l["quantity"] for l in work):
        raise HTTPException(400, "Kam se kam ek line me haazri ki ginti ya kaam ki matra bhariye")
    from subcontracts import entry_theka, price_entry
    if (body.work_id or getattr(body, "subcontract_id", None)) and body.deal_part_id:
        raise HTTPException(400, "Entry ya to Deal ke hisse me hogi ya Subcontract ke Work me, dono me nahi")
    before = before or {}
    under = await entry_theka(cid, site["id"], party["id"], body.work_id, body.outside_theka or bool(body.deal_part_id), before.get("subcontract_id"),
                              getattr(body, "subcontract_id", None))
    deal = part = None
    warnings = []
    if under:       # theka: its own rates on the entry's date, haazri + kaam both make the amount
        theka, work_doc = under
        kept_lines = {l.get("sc_line_id") for side in ("attendance", "work") for l in before.get(side) or []} if before.get("subcontract_id") == theka["id"] else set()
        warnings = await price_entry(cid, theka, work_doc, valid_date(body.entry_date), attendance, work, before.get("id"), kept_lines)
    elif body.deal_part_id:       # no part chosen = "Bina deal": exactly as before deals existed
        from labour_deals import part_for_entry
        deal, part = await part_for_entry(cid, site["id"], party["id"], body.deal_part_id, kept_part)
    if under:
        charge_on, total = "both", money(sum(l["amount"] for l in attendance + work))
    elif part and part["method"] == "fixed":      # Fixed part: haazri and kaam are both a record only; the money comes from the installment bills
        charge_on, total = "fixed", 0.0
    else:
        charge_on = (part["method"] if part else body.charge_on) or ("attendance" if attendance else "work")
        if charge_on not in ("attendance", "work") or not (attendance if charge_on == "attendance" else work):
            raise HTTPException(400, f"Hissa '{part['name']}' {'haazri' if charge_on == 'attendance' else 'kaam'} par hai; uski line bhariye" if part
                                else "Rakam haazri ya kaam, jisme line ho usi par lagegi")
        total = money(sum(l["amount"] for l in (attendance if charge_on == "attendance" else work)))
    workers = [clean(w, 80, "Mazdoor ka naam") for w in (body.workers or []) if clean(w, 80, "Mazdoor ka naam")][:100]
    fields = {"entry_date": valid_date(body.entry_date), "site_id": site["id"], "site_name": site["name"], "project_id": site.get("project_id"),
              "party_id": party["id"], "party_name": party["name"], "party_type": party["party_type"],
              "attendance": attendance, "work": work, "charge_on": charge_on, "workers": workers,
              "remarks": clean(body.remarks, 500, "Remarks"), "total_amount": total}
    if part:
        fields.update(deal_id=deal["id"], deal_part_id=part["id"], deal_part_name=part["name"], deal_method=part["method"], fixed_deal=part["method"] == "fixed")
    if under:
        fields.update(work_id=theka["work_id"], work_name=work_doc.get("name") or theka.get("work_name"), subcontract_id=theka["id"], sc_record=total == 0,
                      sc_deal_id=theka.get("deal_id"))
    elif not part:      # C4: no deal chosen = the contractor's automatic deal at the site (rate list), fixed later under "Fix deals"
        from sc_deals import auto_deal, happened
        kept = before.get("sc_deal_id") if (before.get("site_id"), before.get("party_id")) == (site["id"], party["id"]) and not before.get("subcontract_id") else None
        fields["sc_deal_id"] = kept or (await auto_deal(cid, site, party, happened(user, "Deal bana apne aap (entry bina deal ke)")))["id"]
    fields["_warnings"] = warnings
    return fields


async def create_entry(user, body):
    cid = user["company_id"]
    fields = await entry_fields(user, body)
    warnings = fields.pop("_warnings")
    now = stamp()
    doc = {"id": str(uuid4()), "company_id": cid, "entry_no": await get_next_number(cid, "labour_register", "LR"), **fields,
           "status": "active", "bill_id": None, "checked_status": "unchecked", "created_by": user["id"],
           "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    await db.labour_register.insert_one(dict(doc))
    await create_audit_log(cid, "labour_register", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    return {**doc, "warnings": warnings}


async def load_entry(user, entry_id):
    from transaction_queries import assert_site_access
    doc = await db.labour_register.find_one({"company_id": user["company_id"], "id": entry_id}, PUBLIC)
    if not doc:
        raise HTTPException(404, "Register entry nahi mili")
    assert_site_access(user, doc["site_id"])
    return doc


def editable(doc):
    if doc.get("status") == "cancelled":
        raise HTTPException(409, "Cancel hui entry badli nahi jaati")
    if doc.get("bill_id"):
        raise HTTPException(409, f"Is entry ka bill ({doc.get('bill_no') or 'ban chuka'}) ban gaya hai; ab yeh badal ya cancel nahi hoti")


async def edit_entry(user, entry_id, body):
    before = await load_entry(user, entry_id)
    editable(before)
    fields = await entry_fields(user, body, before.get("deal_part_id"), before)
    warnings = fields.pop("_warnings")
    keys = ("entry_date", "site_id", "party_id", "attendance", "work", "charge_on", "workers", "remarks", "total_amount", "deal_part_id", "deal_part_name", "work_id", "subcontract_id")
    changed = {k: {"from": before.get(k), "to": fields.get(k)} for k in keys if before.get(k) != fields.get(k)}
    if not changed and before.get("checked_status") != "rejected":     # a Rejected entry may be sent back unchanged (Edit = correction)
        raise HTTPException(409, "Kuch badla nahi hai")
    now = stamp()
    edit = {"at": now, "by": user["id"], "by_name": user.get("name", ""), "reason": clean(body.reason, 300, "Wajah"),
            "changes": sorted(changed), "was_status": before.get("checked_status") or "unchecked"}
    left_deal = {k: "" for k in DEAL_KEYS + THEKA_KEYS if k in before and k not in fields}     # moved to "Bina deal" / "Theke ke bahar"
    result = await db.labour_register.update_one(
        {"company_id": user["company_id"], "id": entry_id, "status": "active", "bill_id": {"$in": [None, ""]}},
        {"$set": {**fields, "checked_status": "unchecked", "updated_at": now, "updated_by": user["id"]}, "$unset": {**UNCHECK, **left_deal}, "$push": {"edits": edit}})
    if not result.modified_count:
        raise HTTPException(409, "Entry abhi badal nahi sakti (bill ban gaya ya cancel ho gayi)")
    after = await load_entry(user, entry_id)
    await create_audit_log(user["company_id"], "labour_register", entry_id, "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return {**after, "warnings": warnings}


async def cancel_entry(user, entry_id, reason):
    before = await load_entry(user, entry_id)
    editable(before)
    reason = clean(reason, 300, "Wajah")
    if len(reason) < 3:
        raise HTTPException(400, "Cancel karne ki wajah likhiye")
    now = stamp()
    result = await db.labour_register.update_one(
        {"company_id": user["company_id"], "id": entry_id, "status": "active", "bill_id": {"$in": [None, ""]}},
        {"$set": {"status": "cancelled", "cancel_reason": reason, "cancelled_at": now, "cancelled_by": user["id"],
                  "cancelled_by_name": user.get("name", ""), "updated_at": now}})
    if not result.modified_count:
        raise HTTPException(409, "Entry abhi cancel nahi ho sakti")
    after = await load_entry(user, entry_id)
    await create_audit_log(user["company_id"], "labour_register", entry_id, "cancel", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return after


def query_of(user, date_from=None, date_to=None, site_ids=None, party_id=None, status=None, billed=None, checked_status=None, deal_id=None):
    q = {"company_id": user["company_id"]}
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
            q["fixed_deal"] = {"$ne": True}     # a Fixed part's entry is a Rs 0 record: never "Bill baaki", never in a bill made from entries
            q["sc_record"] = {"$ne": True}      # same for a theka entry that makes Rs 0 (Fixed-only theka, or no rate on its lines)
            q.update(COUNTS)                    # a final Rejected entry is never "Bill baaki" (fixed by Edit)
    if checked_status:
        q["checked_status"] = checked_status
    if deal_id:
        q["sc_deal_id"] = deal_id
    return q


async def find_entries(user, limit=2000, **filters):
    return await db.labour_register.find(query_of(user, **filters), PUBLIC).sort([("entry_date", -1), ("created_at", -1)]).to_list(limit)


def totals_of(rows):
    live = [r for r in rows if r.get("status") != "cancelled" and counts(r)]
    return {"entries": len(live), "amount": money(sum(r.get("total_amount") or 0 for r in live)),
            "billed": money(sum(r.get("total_amount") or 0 for r in live if r.get("bill_id"))),
            "unbilled": money(sum(r.get("total_amount") or 0 for r in live if not r.get("bill_id"))),
            "cancelled": len([r for r in rows if r.get("status") == "cancelled"]),
            "rejected": len([r for r in rows if r.get("status") != "cancelled" and not counts(r)])}


async def month_table(user, site_id, month, party_id=None):
    """Every day of the month for one site: that day's entries, or 0 × 0 (fill later)."""
    if not re.fullmatch(r"\d{4}-\d{2}", month or ""):
        raise HTTPException(400, "Mahina YYYY-MM me")
    year, mon = int(month[:4]), int(month[5:])
    if not 1 <= mon <= 12:
        raise HTTPException(400, "Mahina sahi nahi hai")
    last = calendar.monthrange(year, mon)[1]
    rows = await find_entries(user, date_from=f"{month}-01", date_to=f"{month}-{last:02d}", site_ids=[site_id], party_id=party_id, status="active")
    by_day = {}
    for r in rows:
        by_day.setdefault(r["entry_date"], []).append(r)
    days = []
    for d in range(1, last + 1):
        when = f"{month}-{d:02d}"
        entries = sorted(by_day.get(when, []), key=lambda r: r.get("created_at") or "")
        days.append({"date": when, "future": when > today(), "entries": entries,
                     "count": sum(l["count"] for r in entries if counts(r) for l in r.get("attendance") or []),
                     "amount": money(sum(r.get("total_amount") or 0 for r in entries if counts(r)))})
    return {"site_id": site_id, "month": month, "days": days, "totals": totals_of(rows)}


async def ensure_indexes():
    await db.labour_register.create_index([("company_id", 1), ("id", 1)], unique=True, name="lr_entry_id")
    await db.labour_register.create_index([("company_id", 1), ("site_id", 1), ("entry_date", -1)], name="lr_site_date")
    await db.labour_register.create_index([("company_id", 1), ("party_id", 1), ("entry_date", -1)], name="lr_party_date")
    await db.labour_register.create_index([("company_id", 1), ("checked_status", 1), ("created_at", -1)], name="lr_checking")
    await db.service_rates.create_index([("company_id", 1), ("party_id", 1), ("item_id", 1)], unique=True, name="service_rate_key")

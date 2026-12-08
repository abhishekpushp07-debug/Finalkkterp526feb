"""Labour Register deals (owner plan 2026-11-29, Hissa C): one deal per site + contractor, made of parts (hisse).
A part is Fixed amount, Haazri par or Kaam par. A Fixed part's entries are Rs 0 records; its bill is made in installments
(labour_kist.py). Only the Owner / Super Admin make or change a deal; every change stays in its history. Nothing is deleted."""
from collections import defaultdict
from uuid import uuid4

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, db
from rejected_rule import counting, counts
from labour_register import PUBLIC, clean, contractor, number, rights, services_of, site_ids_of, stamp
from supplier_settlement import money

METHODS = {"fixed": "Fixed amount", "attendance": "Haazri par", "work": "Kaam par"}
MAX_PARTS = 40
# S8 (owner 2026-12-03, option B): Deals are frozen. Old deals, their entries and kist bills stay as they are and can be seen;
# no new deal, part, change, Band / Chalu, kist or new entry under a part. New work goes to Labour Register > Subcontract (theka).
FROZEN = True
FROZEN_TEXT = "Deals ab band hain (sirf dekhne ke liye). Naya kaam Labour Register > Subcontract tab me Work par Subcontract bana kar kariye"


def not_frozen():
    if FROZEN:
        raise HTTPException(409, FROZEN_TEXT)


def boss(user):
    return bool(user.get("is_owner") or user.get("is_super_admin"))


DEAL_RIGHTS = {"operations.labour_deal.create", "operations.labour_deal.edit"}


def deal_maker(user):
    """1F.5: Deal and Subcontract are made / changed by the Owner, a Super Admin, or whoever has the "Deal aur Subcontract" tick (default off)."""
    return boss(user) or bool(DEAL_RIGHTS & set(user.get("permission_keys") or []))


def sees_money(user):
    """Fixed amount and installments: the Owner, a Super Admin and whoever can make a bill today."""
    return boss(user) or rights(user)["bill"]


def need_boss(user):
    if not boss(user):
        raise HTTPException(403, "Deal aur hisse sirf Owner ya Super Admin banate / badalte hain")


def reason_of(text):
    reason = clean(text, 300, "Wajah")
    if len(reason) < 3:
        raise HTTPException(400, "Badlaav ki wajah likhiye")
    return reason


def rates_of(body, services):
    """A Haazri / Kaam part may carry its own rates; a service left out uses the contractor's rate list."""
    out = {}
    for row in ([] if body.method == "fixed" else body.rates or []):
        service = services.get(row.item_id)
        if not service:
            raise HTTPException(400, "Hisse ka rate sirf is contractor ki service par likha jaata hai")
        rate = money(number(row.rate, "Rate"))
        unit = "din" if body.method == "attendance" else clean(row.unit, 20) or service["rate_unit"]
        if body.method == "work" and service["units"] and unit not in service["units"]:
            raise HTTPException(400, f"{service['name']}: unit {', '.join(service['units'])} me se chuniye")
        if rate:
            out[service["item_id"]] = {"item_id": service["item_id"], "item_name": service["name"], "rate": rate, "unit": unit}
    return list(out.values())


def part_fields(body, services, taken):
    name = clean(body.name, 60, "Hisse ka naam")
    if len(name) < 2:
        raise HTTPException(400, "Hisse ka naam likhiye")
    if name.lower() in taken:
        raise HTTPException(409, f"'{name}' naam ka hissa is deal me pehle se hai")
    if body.method not in METHODS:
        raise HTTPException(400, "Tareeka: Fixed amount, Haazri par ya Kaam par")
    fixed = money(number(body.fixed_amount, "Fixed rakam")) if body.method == "fixed" else None
    if body.method == "fixed" and fixed <= 0:
        raise HTTPException(400, "Fixed hisse ki kul rakam likhiye")
    return {"name": name, "method": body.method, "fixed_amount": fixed, "rates": rates_of(body, services)}


def new_part(user, fields):
    return {"id": str(uuid4()), **fields, "status": "open", "created_at": stamp(), "created_by": user["id"], "created_by_name": user.get("name", "")}


def event(user, action, part=None, reason="", changes=None):
    return {"at": stamp(), "by": user["id"], "by_name": user.get("name", ""), "action": action, "part_id": (part or {}).get("id"),
            "part_name": (part or {}).get("name"), "reason": reason, "changes": changes or {}}


async def load_deal(user, deal_id):
    from transaction_queries import assert_site_access
    deal = await db.labour_deals.find_one({"company_id": user["company_id"], "id": deal_id}, PUBLIC)
    if not deal:
        raise HTTPException(404, "Deal nahi mila")
    assert_site_access(user, deal["site_id"])
    return deal


def part_in(deal, part_id):
    part = next((p for p in deal["parts"] if p["id"] == part_id), None)
    if not part:
        raise HTTPException(404, "Hissa nahi mila")
    return part


async def services_for(cid, party_id):
    party = await contractor(cid, party_id)
    return party, {s["item_id"]: s for s in (await services_of(cid, [party]))[party["id"]]}


async def usage_of(cid, part_ids):
    """What each part has been used for, read from the entries and the bills every time (never stored on the deal)."""
    out = {p: {"entries": 0, "used": False, "bills": 0, "billed": 0.0, "compare_attendance": 0.0, "compare_work": 0.0} for p in part_ids}
    if not out:
        return out
    async for e in db.labour_register.find({"company_id": cid, "deal_part_id": {"$in": list(out)}},
                                           {"_id": 0, "deal_part_id": 1, "status": 1, "attendance.amount": 1, "work.amount": 1}):
        u = out[e["deal_part_id"]]
        u["used"] = True
        if e.get("status") == "active":
            u["entries"] += 1
            u["compare_attendance"] += sum(line.get("amount") or 0 for line in e.get("attendance") or [])
            u["compare_work"] += sum(line.get("amount") or 0 for line in e.get("work") or [])
    async for b in db.bills.find({"company_id": cid, "deal_part_id": {"$in": list(out)}}, {"_id": 0, "deal_part_id": 1, "status": 1, "subtotal": 1, "checked_status": 1}):
        u = out[b["deal_part_id"]]
        u["used"] = True
        if b.get("status") != "cancelled" and counts(b):      # a cancelled or final Rejected bill is out of the books ("Bill bana")
            u["bills"] += 1
            u["billed"] += b.get("subtotal") or 0
    for u in out.values():
        u.update({k: money(u[k]) for k in ("billed", "compare_attendance", "compare_work")})
    return out


def fixed_money(part, used):
    return {"fixed_amount": part["fixed_amount"], "billed": used["billed"], "balance": money(part["fixed_amount"] - used["billed"]),
            "compare_attendance": used["compare_attendance"], "compare_work": used["compare_work"]}


def shown(deal, usage, money_view):
    parts = []
    for p in deal["parts"]:
        used = usage[p["id"]]
        row = {"id": p["id"], "name": p["name"], "method": p["method"], "method_label": METHODS[p["method"]], "status": p.get("status") or "open",
               "rates": p.get("rates") or [], "entries": used["entries"], "locked": used["used"]}
        if money_view:
            row["bills"] = used["bills"]
            if p["method"] == "fixed":
                row.update(fixed_money(p, used))
        parts.append(row)
    out = {k: deal.get(k) for k in ("id", "site_id", "site_name", "party_id", "party_name", "created_at", "created_by_name")} | {"parts": parts}
    if money_view:
        out["history"] = list(reversed(deal.get("history") or []))
    return out


async def scoped(user, site_ids=None, party_id=None):
    q = {"company_id": user["company_id"], "status": {"$ne": "deleted"}}     # C7: deleted = retired with the Old Deals tab
    scope = site_ids_of(user, site_ids)
    if scope:
        q["site_id"] = {"$in": scope}
    if party_id:
        q["party_id"] = party_id
    return await db.labour_deals.find(q, PUBLIC).sort([("party_name", 1), ("site_name", 1)]).to_list(5000)


async def list_deals(user, site_id=None, party_id=None):
    deals = await scoped(user, [site_id] if site_id else None, party_id)
    usage = await usage_of(user["company_id"], [p["id"] for d in deals for p in d["parts"]])
    money_view = sees_money(user)
    return {"deals": [shown(d, usage, money_view) for d in deals], "can_manage": boss(user) and not FROZEN, "frozen": FROZEN, "sees_money": money_view, "methods": METHODS}


async def one(user, deal_id):
    deal = await load_deal(user, deal_id)
    return shown(deal, await usage_of(user["company_id"], [p["id"] for p in deal["parts"]]), sees_money(user))


async def create_deal(user, body):
    from material_movements import valid_site
    not_frozen()
    need_boss(user)
    cid = user["company_id"]
    site = await valid_site(user, body.site_id)
    party, services = await services_for(cid, body.party_id)
    if await db.labour_deals.find_one({"company_id": cid, "site_id": site["id"], "party_id": party["id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(409, f"{party['name']} ka {site['name']} par deal pehle se hai; usi me hissa jodiye")
    parts = []
    for row in body.parts:
        parts.append(new_part(user, part_fields(row, services, {p["name"].lower() for p in parts})))
    now = stamp()
    deal = {"id": str(uuid4()), "company_id": cid, "site_id": site["id"], "site_name": site["name"], "project_id": site.get("project_id"),
            "party_id": party["id"], "party_name": party["name"], "party_type": party["party_type"], "parts": parts, "kist_turn": 0,
            "history": [event(user, "Deal bana", changes={"parts": [f"{p['name']} ({METHODS[p['method']]})" for p in parts]})],
            "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    try:
        await db.labour_deals.insert_one(dict(deal))
    except DuplicateKeyError:
        raise HTTPException(409, f"{party['name']} ka {site['name']} par deal pehle se hai; usi me hissa jodiye") from None
    await create_audit_log(cid, "labour_deal", deal["id"], "create", user["id"], user.get("name", ""), after_data=deal)
    return await one(user, deal["id"])


async def save_parts(user, before, parts, happened):
    cid = user["company_id"]
    await db.labour_deals.update_one({"company_id": cid, "id": before["id"]}, {"$set": {"parts": parts, "updated_at": stamp()}, "$push": {"history": happened}})
    await create_audit_log(cid, "labour_deal", before["id"], "update", user["id"], user.get("name", ""), before_data=before, after_data={**before, "parts": parts})
    return await one(user, before["id"])


async def add_part(user, deal_id, body):
    not_frozen()
    need_boss(user)
    deal = await load_deal(user, deal_id)
    if len(deal["parts"]) >= MAX_PARTS:
        raise HTTPException(400, f"Ek deal me {MAX_PARTS} se zyada hisse nahi")
    _, services = await services_for(user["company_id"], deal["party_id"])
    part = new_part(user, part_fields(body, services, {p["name"].lower() for p in deal["parts"]}))
    return await save_parts(user, deal, deal["parts"] + [part], event(user, "Hissa juda", part, clean(body.reason, 300, "Wajah"),
                                                                    {"method": METHODS[part["method"]], "fixed_amount": part["fixed_amount"]}))


async def edit_part(user, deal_id, part_id, body):
    not_frozen()
    need_boss(user)
    reason = reason_of(body.reason)
    cid = user["company_id"]
    deal = await load_deal(user, deal_id)
    part = part_in(deal, part_id)
    _, services = await services_for(cid, deal["party_id"])
    fields = part_fields(body, services, {p["name"].lower() for p in deal["parts"] if p["id"] != part_id})
    used = (await usage_of(cid, [part_id]))[part_id]
    if fields["method"] != part["method"] and used["used"]:
        raise HTTPException(409, "Is hisse me entry ya bill ban chuka hai; iska tareeka nahi badalta. Ise Band karke naya hissa jodiye")
    if fields["method"] == "fixed" and fields["fixed_amount"] < used["billed"]:
        raise HTTPException(409, f"Fixed rakam ab tak ke bill ({used['billed']}) se kam nahi ho sakti")
    changes = {k: {"from": part.get(k), "to": fields[k]} for k in fields if part.get(k) != fields[k]}
    if not changes:
        raise HTTPException(409, "Kuch badla nahi hai")
    parts = [{**p, **fields} if p["id"] == part_id else p for p in deal["parts"]]
    if "name" in changes:       # the entries carry the part's name as a label only
        await db.labour_register.update_many({"company_id": cid, "deal_part_id": part_id}, {"$set": {"deal_part_name": fields["name"]}})
    return await save_parts(user, deal, parts, event(user, "Hissa badla", {**part, **fields}, reason, changes))


async def set_status(user, deal_id, part_id, status, text):
    not_frozen()
    need_boss(user)
    reason = reason_of(text)
    if status not in ("open", "closed"):
        raise HTTPException(400, "Hissa Chalu ya Band hota hai")
    deal = await load_deal(user, deal_id)
    part = part_in(deal, part_id)
    if (part.get("status") or "open") == status:
        raise HTTPException(409, f"Hissa pehle se {'chalu' if status == 'open' else 'band'} hai")
    parts = [{**p, "status": status} if p["id"] == part_id else p for p in deal["parts"]]
    return await save_parts(user, deal, parts, event(user, "Hissa chalu" if status == "open" else "Hissa band", part, reason))


async def part_for_entry(cid, site_id, party_id, part_id, kept=None):
    """The part an entry is put under: of this site + contractor's deal, and open (an entry already in a closed part may stay there).
    Frozen: only an entry already in this part may stay in it; nothing new goes under a part."""
    if FROZEN and part_id != kept:
        raise HTTPException(409, "Deals ab band hain; nayi entry kisi Deal ke hisse me nahi jaati. 'Bina deal' rakhiye ya Subcontract ka Work chuniye")
    deal = await db.labour_deals.find_one({"company_id": cid, "site_id": site_id, "party_id": party_id, "parts.id": part_id}, PUBLIC)
    if not deal:
        raise HTTPException(400, "Yeh hissa is site aur contractor ke deal ka nahi hai")
    part = part_in(deal, part_id)
    if part.get("status") == "closed" and part_id != kept:
        raise HTTPException(409, f"Hissa '{part['name']}' band hai; isme nayi entry nahi banti")
    return deal, part


def record_of(rows):
    from labour_reports import heads, qty, work_of
    out = {"entries": 0, "headcount": 0.0, "man_days": 0.0, "overtime": 0.0, "amount": 0.0, "billed": 0.0, "unbilled": 0.0}
    work = defaultdict(float)
    for e in rows:
        count, man_days, overtime, _ = heads(e)
        amount = e.get("total_amount") or 0
        out["entries"] += 1
        out["headcount"] += count
        out["man_days"] += man_days
        out["overtime"] += overtime
        out["amount"] += amount
        out["billed" if e.get("bill_id") else "unbilled"] += amount
        work_of(e, work)
    return {**{k: qty(out[k]) for k in ("headcount", "man_days", "overtime")}, **{k: money(out[k]) for k in ("amount", "billed", "unbilled")},
            "entries": out["entries"], "work": [{"service": k[0], "unit": k[1], "quantity": qty(v)} for k, v in sorted(work.items())]}


async def month_parts(user, entries, start, end, site_ids=None, party_id=None):
    """{(party, site): names + part lines} for the Contractor report: each part's record in the month; a Fixed part also shows its whole-deal money."""
    deals = await scoped(user, site_ids, party_id)
    if not deals:
        return {}
    cid, money_view = user["company_id"], sees_money(user)
    usage = await usage_of(cid, [p["id"] for d in deals for p in d["parts"]])
    kist = defaultdict(float)
    if money_view:
        async for b in db.bills.find(counting({"company_id": cid, "deal_part_id": {"$in": list(usage)}, "status": {"$ne": "cancelled"},
                                      "bill_date": {"$gte": start, "$lte": end}}), {"_id": 0, "deal_part_id": 1, "subtotal": 1}):
            kist[b["deal_part_id"]] += b.get("subtotal") or 0
    by_part = defaultdict(list)
    for e in entries:
        by_part[(e["party_id"], e["site_id"], e.get("deal_part_id"))].append(e)
    out = {}
    for d in deals:
        key, lines = (d["party_id"], d["site_id"]), []
        for p in d["parts"]:
            rows = by_part.get((*key, p["id"])) or []
            line = {"part_id": p["id"], "name": p["name"], "method": p["method"], "method_label": METHODS[p["method"]],
                    "status": p.get("status") or "open", **record_of(rows)}
            if money_view and p["method"] == "fixed":
                line.update(fixed_money(p, usage[p["id"]]), month_kist=money(kist[p["id"]]))
            if rows or line["status"] == "open" or line.get("month_kist"):
                lines.append(line)
        loose = by_part.get((*key, None))
        if loose:
            lines.append({"part_id": "", "name": "Bina deal", "method": "", "method_label": "Aaj jaisa", "status": "open", **record_of(loose)})
        out[key] = {"party_name": d["party_name"], "site_name": d["site_name"], "parts": lines}
    return out


async def ensure_indexes():
    await db.labour_deals.create_index([("company_id", 1), ("id", 1)], unique=True, name="labour_deal_id")
    await db.labour_deals.create_index([("company_id", 1), ("site_id", 1), ("party_id", 1)], unique=True, name="labour_one_deal_per_site_contractor")
    await db.labour_register.create_index([("company_id", 1), ("deal_part_id", 1)], name="lr_deal_part",
                                          partialFilterExpression={"deal_part_id": {"$type": "string"}})
    await db.bills.create_index([("company_id", 1), ("deal_part_id", 1)], name="bill_deal_part",
                                partialFilterExpression={"deal_part_id": {"$type": "string"}})

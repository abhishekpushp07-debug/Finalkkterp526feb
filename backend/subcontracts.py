"""Subcontract thekas (owner plan 2026-12-02, S3). A theka = one contractor on one site work (Site Works master). It holds
any mix, all optional: a Fixed amount with milestones (name + %), work rates (service x unit x rate) and haazri rates
(service x Rs / din). Many contractors may work on one work; one contractor has one live theka per work.
A rate changes from a date: every rate keeps its versions, an entry takes the version of its own date.
Only the Owner / Super Admin make or change a theka (like Deals). Everyone who sees the register sees work names and rates;
the Fixed money and milestones only whoever sees money. Nothing used is deleted: it is closed ("Band"). Every change is in
the theka's own history (with the reason) and in History. Entries (S4) store subcontract_id and sc_line_id on their lines."""
import re
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, db
from labour_deals import boss, reason_of, sees_money, services_for
from labour_register import PUBLIC, clean, number, site_ids_of, stamp, today
from master_changes import GONE
from supplier_settlement import money

KINDS = {"work": "Kaam rate", "attendance": "Haazri rate"}
OVER_PLAN = ("warn", "block", "none")
MAX_LINES, MAX_MILESTONES = 100, 30


def need_boss(user):
    if not boss(user):
        raise HTTPException(403, "Theka sirf Owner ya Super Admin banate / badalte hain")


def a_date(value, what="Tareekh"):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise HTTPException(400, f"{what} sahi nahi hai")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, f"{what} sahi nahi hai") from None
    return value


def rate_value(value):
    rate = number(value, "Rate")
    if money(rate) != rate:
        raise HTTPException(400, "Rate paise tak likhiye (point ke baad 2 ank)")
    return money(rate)


def plain(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def rate_on(line, day):
    """The line's rate on a date: the last version that started on or before it (None before the first version)."""
    rows = [v for v in line["versions"] if v["from_date"] <= day]
    return rows[-1]["rate"] if rows else None


def event(user, action, line=None, reason="", changes=None):
    return {"at": stamp(), "by": user["id"], "by_name": user.get("name", ""), "action": action, "line_id": (line or {}).get("id"),
            "line_name": (line or {}).get("item_name"), "reason": reason, "changes": changes or {}}


def version(user, rate, from_date, reason="", from_start=False):
    row = {"rate": rate, "from_date": from_date, "set_at": stamp(), "set_by": user["id"], "set_by_name": user.get("name", ""), "reason": reason}
    return {**row, "from_start": True} if from_start else row


def moved_to(lines, start):
    """A new theka start moves every first rate that was given no date of its own (it followed the start)."""
    out = []
    for line in lines:
        first, *rest = line["versions"]
        if first.get("from_start"):
            if rest and rest[0]["from_date"] <= start:
                raise HTTPException(409, f"{line['item_name']}: naya rate {rest[0]['from_date']} se hai; shuruaat usse pehle rakhiye")
            line = {**line, "versions": [{**first, "from_date": start}, *rest]}
        out.append(line)
    return out


def line_of(user, row, services, start):
    if row.kind not in KINDS:
        raise HTTPException(400, "Rate: Kaam rate ya Haazri rate")
    service = services.get(row.item_id)
    if not service:
        raise HTTPException(400, "Theke ka rate sirf is contractor ki service par likha jaata hai")
    unit = "din"
    if row.kind == "work":
        unit = clean(row.unit, 20) or service["rate_unit"]
        if service["units"] and unit not in service["units"]:
            raise HTTPException(400, f"{service['name']}: unit {', '.join(service['units'])} me se chuniye")
    rate = rate_value(row.rate)
    from_date = a_date(row.from_date, "Rate kab se") if row.from_date else (start or today())
    return {"id": str(uuid4()), "kind": row.kind, "item_id": service["item_id"], "item_name": service["name"], "category": service["category"],
            "unit": unit, "versions": [version(user, rate, from_date, from_start=not row.from_date)], "status": "active"}


def same_line(a, b):
    return a["kind"] == b["kind"] and a["item_id"] == b["item_id"] and a["unit"] == b["unit"]


def milestones_of(rows, amount, before=None):
    known = {m["id"]: m for m in (before or [])}
    out, names, total = [], set(), 0.0
    for row in rows or []:
        name = clean(row.name, 60, "Milestone ka naam")
        if len(name) < 2:
            raise HTTPException(400, "Milestone ka naam likhiye")
        if name.lower() in names:
            raise HTTPException(409, f"'{name}' milestone do baar hai")
        percent = round(number(row.percent, "Milestone %"), 2)
        if not 0 < percent <= 100:
            raise HTTPException(400, f"{name}: % 0 se zyada aur 100 tak")
        names.add(name.lower())
        total += percent
        out.append({**(known.get(row.id) or {}), "id": row.id if row.id in known else str(uuid4()), "name": name, "percent": percent})
    if total > 100.0001:
        raise HTTPException(400, "Milestones ka jod 100% se zyada nahi ho sakta")
    if len(out) > MAX_MILESTONES:
        raise HTTPException(400, f"{MAX_MILESTONES} se zyada milestones nahi")
    if out and not amount:
        raise HTTPException(400, "Milestone ke liye Fixed rakam likhiye")
    return out


def fixed_of(body, before=None):
    if not body:
        return None
    amount = number(body.amount, "Fixed rakam") if body.amount else 0.0
    if money(amount) != amount:
        raise HTTPException(400, "Fixed rakam paise tak likhiye (point ke baad 2 ank)")
    milestones = milestones_of(body.milestones, amount, (before or {}).get("milestones"))
    return {"amount": amount, "milestones": milestones} if amount or milestones else None


def over_plan_of(value):
    if value in (None, "", "work"):
        return None
    if value not in OVER_PLAN:
        raise HTTPException(400, "Plan se zyada naap: warn, block ya none")
    return value


async def used(cid, theka_id, line_id=None):
    """Entries (S4) and bills (S5) that already use this theka (or one of its rate lines)."""
    query = {"company_id": cid, "subcontract_id": theka_id}
    if line_id:
        query["$or"] = [{"attendance.sc_line_id": line_id}, {"work.sc_line_id": line_id}]
    entries = await db.labour_register.count_documents(query)
    bills = 0 if line_id else await db.bills.count_documents({"company_id": cid, "subcontract_id": theka_id})
    return entries + bills


async def load(user, theka_id):
    from transaction_queries import assert_site_access
    theka = await db.subcontracts.find_one({"company_id": user["company_id"], "id": theka_id, "status": GONE}, PUBLIC)
    if not theka:
        raise HTTPException(404, "Theka nahi mila")
    assert_site_access(user, theka["site_id"])
    return theka


async def save(user, before, after, happened, unset=None):
    after = {**after, "history": [*(before.get("history") or []), happened], "updated_at": stamp(), "updated_by": user["id"]}
    for key in unset or ():
        after.pop(key, None)
    change = {"$set": {k: v for k, v in after.items() if k != "id"}, **({"$unset": {k: "" for k in unset}} if unset else {})}
    done = await db.subcontracts.update_one({"company_id": user["company_id"], "id": before["id"], "updated_at": before.get("updated_at")}, change)
    if not done.matched_count:
        raise HTTPException(409, "Theka abhi kisi aur ne badla hai; list dobara khol kar phir kariye")
    await create_audit_log(user["company_id"], "subcontract", before["id"], "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return after


def worth(theka, lines, work):
    """Theke ki kimat: Fixed + plan matra x today's work rate (only lines in the work's plan unit)."""
    qty, unit = work.get("planned_qty"), (work.get("unit_symbol") or "").strip().lower()
    by_plan = sum((Decimal(str(qty)) * Decimal(str(l["rate_now"])) for l in lines if qty and unit and l["kind"] == "work"
                   and l["status"] == "active" and l["rate_now"] is not None and l["unit"].strip().lower() == unit), Decimal(0))
    fixed = Decimal(str((theka.get("fixed") or {}).get("amount") or 0))
    return {"fixed": money(fixed), "by_plan": money(by_plan), "total": money(fixed + by_plan)}


def shown(theka, works, money_view):
    day = today()
    work = works.get(theka["work_id"]) or {}
    lines = [{**l, "rate_now": rate_on(l, day), "starts_on": None if rate_on(l, day) is not None else l["versions"][0]["from_date"]} for l in theka.get("lines") or []]
    out = {**theka, "lines": lines, "work_name": work.get("name") or theka.get("work_name"), "work_status": work.get("status"),
           "over_plan_used": theka.get("over_plan") or work.get("over_plan") or "warn"}
    out.pop("live_key", None)
    if money_view:
        out["worth"] = worth(theka, lines, work)
    else:
        out.pop("fixed", None)
        out.pop("history", None)
    return out


async def works_of(cid, site_ids):
    rows = await db.site_works.find({"company_id": cid, "site_id": {"$in": list(site_ids)}, "status": GONE},
                                    {"_id": 0, "name_key": 0}).sort([("seq_no", 1), ("name", 1)]).to_list(5000)
    return {w["id"]: w for w in rows}


async def site_view(user, site_id):
    from routers.site_works import site_of
    cid = user["company_id"]
    site = await site_of(user, site_id)
    works = await works_of(cid, [site_id])
    thekas = await db.subcontracts.find({"company_id": cid, "site_id": site_id, "status": GONE}, PUBLIC).sort("created_at", 1).to_list(2000)
    money_view = sees_money(user)
    progress = await progress_of(cid, thekas, works)
    return {"site": site, "works": list(works.values()), "thekas": [{**shown(t, works, money_view), "progress": progress[t["id"]]} for t in thekas],
            "can_manage": boss(user), "sees_money": money_view}


async def party_view(user, party_id):
    cid = user["company_id"]
    allowed = site_ids_of(user)
    query = {"company_id": cid, "party_id": party_id, "status": GONE, **({"site_id": {"$in": allowed}} if allowed is not None else {})}
    thekas = await db.subcontracts.find(query, PUBLIC).sort("created_at", 1).to_list(2000)
    works = await works_of(cid, {t["site_id"] for t in thekas})
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid, "id": {"$in": list({t["site_id"] for t in thekas})}}, {"_id": 0, "id": 1, "name": 1}).to_list(2000)}
    money_view = sees_money(user)
    progress = await progress_of(cid, thekas, works)
    return {"thekas": [{**shown(t, works, money_view), "site_name": sites.get(t["site_id"]), "progress": progress[t["id"]]} for t in thekas],
            "can_manage": boss(user), "sees_money": money_view}


async def create(user, body):
    from material_movements import valid_site
    need_boss(user)
    cid = user["company_id"]
    site = await valid_site(user, body.site_id)
    work = await db.site_works.find_one({"company_id": cid, "site_id": site["id"], "id": body.work_id, "status": GONE}, PUBLIC)
    if not work:
        raise HTTPException(404, "Kaam nahi mila (Data Masters > Site Works)")
    if work.get("status") != "active":
        raise HTTPException(409, f"Kaam '{work['name']}' band hai; pehle Site Works me chalu kariye")
    party, services = await services_for(cid, body.party_id)
    if await db.subcontracts.find_one({"company_id": cid, "work_id": work["id"], "party_id": party["id"], "status": GONE}, {"_id": 1}):
        raise HTTPException(409, f"{party['name']} ka '{work['name']}' par theka pehle se hai; usi me rate jodiye")
    start = a_date(body.start_date, "Theka kab se") if body.start_date else None
    lines = []
    for row in body.lines or []:
        line = line_of(user, row, services, start)
        if any(same_line(line, l) for l in lines):
            raise HTTPException(409, f"{line['item_name']} ({line['unit']}) ka {KINDS[line['kind']]} do baar hai")
        lines.append(line)
    if len(lines) > MAX_LINES:
        raise HTTPException(400, f"Ek theke me {MAX_LINES} se zyada rate nahi")
    now = stamp()
    theka = {"id": str(uuid4()), "company_id": cid, "site_id": site["id"], "site_name": site["name"], "work_id": work["id"], "work_name": work["name"],
             "party_id": party["id"], "party_name": party["name"], "start_date": start, "note": clean(body.note, 300, "Note") or None,
             "over_plan": over_plan_of(body.over_plan), "fixed": fixed_of(body.fixed), "lines": lines, "status": "active",
             "history": [event(user, "Theka bana")], "created_at": now, "created_by": user["id"], "created_by_name": user.get("name", ""), "updated_at": now,
             "live_key": f"{work['id']}:{party['id']}"}
    try:
        await db.subcontracts.insert_one(dict(theka))
    except DuplicateKeyError:
        raise HTTPException(409, f"{party['name']} ka '{work['name']}' par theka pehle se hai; usi me rate jodiye") from None
    await create_audit_log(cid, "subcontract", theka["id"], "create", user["id"], user.get("name", ""), after_data=theka)
    return theka


async def edit(user, theka_id, body):
    need_boss(user)
    before = await load(user, theka_id)
    reason = reason_of(body.reason)
    sent, after, changes = body.model_fields_set, dict(before), {}
    if "start_date" in sent:
        after["start_date"] = a_date(body.start_date, "Theka kab se") if body.start_date else None
        if after["start_date"] and after["start_date"] != before.get("start_date"):
            after["lines"] = moved_to(before["lines"], after["start_date"])
    if "note" in sent:
        after["note"] = clean(body.note, 300, "Note") or None
    if "over_plan" in sent:
        after["over_plan"] = over_plan_of(body.over_plan)
    if "fixed" in sent:
        after["fixed"] = fixed_of(body.fixed, before.get("fixed"))
    if "status" in sent and body.status:
        if body.status not in ("active", "closed"):
            raise HTTPException(400, "Haal: active ya closed")
        after["status"] = body.status
    for key in ("start_date", "note", "over_plan", "fixed", "status"):
        if after.get(key) != before.get(key):
            changes[key] = {"from": before.get(key), "to": after.get(key)}
    moved = [l["item_name"] for l, was in zip(after["lines"], before["lines"]) if l["versions"][0]["from_date"] != was["versions"][0]["from_date"]]
    if moved:
        changes["rates_moved"] = {"from": None, "to": ", ".join(moved)}
    if not changes:
        raise HTTPException(400, "Kuch nahi badla")
    return await save(user, before, after, event(user, "Theka badla", reason=reason, changes=changes))


async def add_line(user, theka_id, row):
    need_boss(user)
    before = await load(user, theka_id)
    _, services = await services_for(user["company_id"], before["party_id"])
    line = line_of(user, row, services, before.get("start_date"))
    if any(same_line(line, l) and l["status"] == "active" for l in before["lines"]):
        raise HTTPException(409, f"{line['item_name']} ({line['unit']}) ka {KINDS[line['kind']]} pehle se hai; uska rate badliye")
    if len(before["lines"]) >= MAX_LINES:
        raise HTTPException(400, f"Ek theke me {MAX_LINES} se zyada rate nahi")
    return await save(user, before, {**before, "lines": [*before["lines"], line]}, event(user, f"{KINDS[line['kind']]} juda", line))


def line_in(theka, line_id):
    line = next((l for l in theka["lines"] if l["id"] == line_id), None)
    if not line:
        raise HTTPException(404, "Rate line nahi mili")
    return line


async def change_line(user, theka_id, line_id, body):
    """action rate: a new rate from a date (the same date replaces that version); close / open: Band or Chalu."""
    need_boss(user)
    before = await load(user, theka_id)
    line = line_in(before, line_id)
    reason = reason_of(body.reason)
    if body.action == "rate":
        rate, from_date = rate_value(body.rate), a_date(body.from_date, "Rate kab se")
        versions = sorted([v for v in line["versions"] if v["from_date"] != from_date] + [version(user, rate, from_date, reason)], key=lambda v: v["from_date"])
        changed, happened = {**line, "versions": versions}, f"Rate badla: Rs {plain(rate)} ({from_date} se)"
    elif body.action in ("close", "open"):
        status = "closed" if body.action == "close" else "active"
        if status == line["status"]:
            raise HTTPException(400, "Kuch nahi badla")
        if status == "active" and any(same_line(line, l) and l["status"] == "active" and l["id"] != line["id"] for l in before["lines"]):
            raise HTTPException(409, "Isi service ka doosra rate chalu hai")
        changed, happened = {**line, "status": status}, "Rate band" if status == "closed" else "Rate chalu"
    else:
        raise HTTPException(400, "Action: rate, close ya open")
    lines = [changed if l["id"] == line_id else l for l in before["lines"]]
    return await save(user, before, {**before, "lines": lines}, event(user, happened, line, reason))


async def remove_line(user, theka_id, line_id, reason_text):
    need_boss(user)
    before = await load(user, theka_id)
    line = line_in(before, line_id)
    reason = reason_of(reason_text)
    if await used(user["company_id"], theka_id, line_id):
        raise HTTPException(409, f"{line['item_name']} ka rate entries me laga hai; ise Band kariye")
    lines = [l for l in before["lines"] if l["id"] != line_id]
    return await save(user, before, {**before, "lines": lines}, event(user, f"{KINDS[line['kind']]} hataya", line, reason))


async def delete(user, theka_id, reason_text):
    need_boss(user)
    before = await load(user, theka_id)
    reason = reason_of(reason_text)
    if await used(user["company_id"], theka_id):
        raise HTTPException(409, "Is theke par entries ya bill bane hain; ise Band kariye")
    now = stamp()
    after = {**before, "status": "deleted", "deleted_at": now, "deleted_by": user["id"], "deleted_by_name": user.get("name", ""), "delete_reason": reason}
    await save(user, before, after, event(user, "Theka delete", reason=reason), unset=("live_key",))
    return {"message": "Theka delete ho gaya · History me sab hai"}


async def ensure_indexes():
    await db.subcontracts.create_index([("company_id", 1), ("id", 1)], unique=True, name="subcontract_id")
    await db.subcontracts.create_index([("company_id", 1), ("site_id", 1), ("work_id", 1)], name="subcontract_site_work")
    await db.subcontracts.create_index([("company_id", 1), ("live_key", 1)], unique=True, name="subcontract_live_one",
                                       partialFilterExpression={"live_key": {"$exists": True}})
    await db.labour_register.create_index([("company_id", 1), ("subcontract_id", 1), ("status", 1)], name="lr_theka")


# ── S4: a register entry under a theka ─────────────────────────────────────────

async def entry_theka(cid, site_id, party_id, work_id, outside, kept=None):
    """(theka, work) an entry goes under, or None for "Theke ke bahar" (priced as before).
    A contractor with a live theka on the site must choose one of the two; a closed theka keeps only its own old entries."""
    if work_id:
        theka = await db.subcontracts.find_one({"company_id": cid, "site_id": site_id, "party_id": party_id, "work_id": work_id, "status": GONE}, PUBLIC)
        if not theka:
            raise HTTPException(404, "Is kaam par is contractor ka theka nahi mila (Subcontract tab)")
        if theka["status"] != "active" and theka["id"] != kept:
            raise HTTPException(409, f"'{theka['work_name']}' ka theka band hai; nayi entry nahi banti")
        work = await db.site_works.find_one({"company_id": cid, "id": work_id}, PUBLIC) or {}
        return theka, work
    if not outside and await db.subcontracts.find_one({"company_id": cid, "site_id": site_id, "party_id": party_id, "status": "active"}, {"_id": 1}):
        raise HTTPException(400, "Is contractor ka is site par theka hai: Kaam chuniye ya 'Theke ke bahar'")
    return None


def unit_key(unit):
    return (unit or "").strip().lower()


async def measured(cid, theka_ids, skip_entry=None):
    """{(theka_id, item_id, unit): quantity} of the live entries' kaam lines (with or without a theka rate), leaving out one entry."""
    match = {"company_id": cid, "subcontract_id": {"$in": list(theka_ids)}, "status": "active", **({"id": {"$ne": skip_entry}} if skip_entry else {})}
    rows = await db.labour_register.aggregate([{"$match": match}, {"$unwind": "$work"},
                                               {"$group": {"_id": {"t": "$subcontract_id", "i": "$work.item_id", "u": "$work.unit"}, "q": {"$sum": "$work.quantity"},
                                                           "n": {"$first": "$work.item_name"}}}]).to_list(None)
    out = {}
    for r in rows:
        key = (r["_id"]["t"], r["_id"]["i"], unit_key(r["_id"]["u"]))
        q, n, u = out.get(key, (0, r["n"], r["_id"]["u"]))
        out[key] = (q + r["q"], n, u)
    return out


async def progress_of(cid, thekas, works):
    """Ab tak, per theka: kaam matra per service and unit (with % of the work's plan when the unit is the plan unit), haazri din, entries."""
    from labour_register import DAY_TYPES
    ids = [t["id"] for t in thekas]
    if not ids:
        return {}
    work_rows = await measured(cid, ids)
    match = {"company_id": cid, "subcontract_id": {"$in": ids}, "status": "active"}
    days = await db.labour_register.aggregate([{"$match": match}, {"$unwind": "$attendance"},
                                               {"$group": {"_id": {"t": "$subcontract_id", "i": "$attendance.item_id", "d": "$attendance.day_type"},
                                                           "c": {"$sum": "$attendance.count"}, "n": {"$first": "$attendance.item_name"}}}]).to_list(None)
    entries = {r["_id"]: r for r in await db.labour_register.aggregate([{"$match": match}, {"$group": {"_id": "$subcontract_id", "n": {"$sum": 1},
                                                                                                         "last": {"$max": "$entry_date"}}}]).to_list(None)}
    out = {t: {"entries": (entries.get(t) or {}).get("n", 0), "last_date": (entries.get(t) or {}).get("last"), "work": [], "attendance": []} for t in ids}
    plan = {t["id"]: works.get(t["work_id"]) or {} for t in thekas}
    for (tid, item_id, unit), (qty, name, shown_unit) in sorted(work_rows.items(), key=lambda kv: kv[1][1] or ""):
        work = plan[tid]
        in_plan = bool(work.get("planned_qty")) and unit == unit_key(work.get("unit_symbol"))
        pct = round(qty * 100 / work["planned_qty"], 1) if in_plan else None
        out[tid]["work"].append({"item_id": item_id, "item_name": name, "unit": shown_unit, "quantity": round(qty, 4), "plan_pct": pct,
                                 "over": in_plan and qty > work["planned_qty"] + 1e-9})
    people = {}
    for r in days:
        row = people.setdefault((r["_id"]["t"], r["_id"]["i"]), {"item_id": r["_id"]["i"], "item_name": r["n"], "days": 0.0, "overtime": 0.0})
        if r["_id"]["d"] == "overtime":
            row["overtime"] += r["c"]
        else:
            row["days"] += r["c"] * DAY_TYPES.get(r["_id"]["d"], ("", 1.0))[1]
    for (tid, _), row in sorted(people.items(), key=lambda kv: kv[1]["item_name"] or ""):
        out[tid]["attendance"].append({**row, "days": round(row["days"], 4), "overtime": round(row["overtime"], 4)})
    return out


def plain_qty(value):
    return f"{value:,.4f}".rstrip("0").rstrip(".")


async def price_entry(cid, theka, work, day, attendance, work_lines, entry_id=None, kept_lines=()):
    """Theka rates on the entry's date for every matching line (the client's rate is never used). A line the theka has no
    rate for is a record only (Rs 0). Returns the warnings; raises when the measured quantity would pass the plan and the rule is Rokna."""
    from labour_register import DAY_TYPES
    from statement_files import nice_date
    usable = [l for l in theka["lines"] if l["status"] == "active" or l["id"] in kept_lines]
    warnings, later = [], {}
    if theka.get("start_date") and day < theka["start_date"]:
        warnings.append(f"Entry theke ki shuruaat ({nice_date(theka['start_date'])}) se pehle ki hai")
    for kind, rows in (("attendance", attendance), ("work", work_lines)):
        for row in rows:
            line = next((l for l in usable if l["kind"] == kind and l["item_id"] == row["item_id"] and (kind == "attendance" or l["unit"] == row["unit"])), None)
            rate = rate_on(line, day) if line else None
            if line:
                row["sc_line_id"] = line["id"]
                if rate is None:
                    row["sc_rate_later"] = True
                    later.setdefault(line["versions"][0]["from_date"], []).append(row["item_name"])
            else:
                warnings.append(f"{row['item_name']}: theke me {'haazri' if kind == 'attendance' else 'is unit ka kaam'} rate nahi; sirf record (Rs 0)")
            row["rate"] = rate or 0.0
            row["amount"] = money(row["count"] * row["rate"] * DAY_TYPES[row["day_type"]][1]) if kind == "attendance" else money(row["quantity"] * row["rate"])
    warnings += [f"Theke ka rate {nice_date(start)} se lagta hai; {', '.join(dict.fromkeys(names))} sirf record (Rs 0)" for start, names in sorted(later.items())]
    qty, unit = work.get("planned_qty"), unit_key(work.get("unit_symbol"))
    rule = theka.get("over_plan") or work.get("over_plan") or "warn"     # saves of one company run one at a time (business lock), so this check cannot race
    if qty and unit and rule != "none":
        done = {key: q for key, (q, *_) in (await measured(cid, [theka["id"]], entry_id)).items()}
        for row in work_lines:      # per service, with or without a theka rate: the same numbers the card's "Ab tak" shows
            key = (theka["id"], row["item_id"], unit_key(row["unit"]))
            if key[2] == unit:
                done[key] = total = done.get(key, 0) + row["quantity"]
                if total > qty + 1e-9:
                    words = f"{row['item_name']}: kul naap {plain_qty(total)} {row['unit']} plan {plain_qty(qty)} {row['unit']} se zyada"
                    if rule == "block":
                        raise HTTPException(409, f"{words}; is kaam par plan se zyada naap rokna hai")
                    warnings.append(words)
    return warnings

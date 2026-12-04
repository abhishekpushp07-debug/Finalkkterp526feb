"""PC (govt officers): site-wise entries, the Govt Officers list, check, reverse and 4 reports.

Owner rules 2026-11-23: PC is its own kharcha tab on every site card; it never touches a bank balance;
owner rule 2026-11-25: every new PC is paid from the Factory Cash Wallet (pc_cash), older entries stay records only;
names / remarks / entries are seen only by the owner and people given a PC right — everyone else sees only the total.
A mistake is corrected by Edit (reason, back to unchecked) or Reverse (minus entry); nothing is deleted."""
import re
from collections import defaultdict
from datetime import datetime, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from supplier_settlement import money
import pc_cash

ACTIONS = ("view", "create", "edit", "approve", "export")
EDITABLE = ("site_id", "officer_id", "pc_date", "amount", "given_by", "is_cash", "remarks")
PUBLIC = {"_id": 0}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def can(user, action):
    return bool(user and (user.get("is_owner") or user.get("is_super_admin") or f"finance.pc.{action}" in (user.get("permission_keys") or [])))


def need(user, action):
    if not can(user, action):
        raise HTTPException(403, "PC ka yeh haq aapke paas nahi hai. Owner se PC ka haq maangiye.")


def rights(user):
    return {a: can(user, a) for a in ACTIONS}


def key_of(text):
    return " ".join((text or "").split()).lower()


def clean(text, limit):
    text = " ".join((text or "").split())
    if len(text) > limit:
        raise HTTPException(400, f"{limit} akshar se zyada nahi likh sakte")
    return text


def valid_date(value):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        raise HTTPException(400, "Date sahi nahi hai")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, "Date sahi nahi hai") from None
    if value > today():
        raise HTTPException(400, "Aage ki tareekh ki PC entry nahi banti")
    return value


def site_ids_of(user, requested=None):
    from transaction_queries import site_scope
    return site_scope(user, ",".join(requested) if requested else None).get("site_id", {}).get("$in")


# ── Govt Officers ─────────────────────────────────────────────────────────────

async def list_officers(user, q=None, include_inactive=False):
    query = {"company_id": user["company_id"], **({} if include_inactive else {"status": "active"})}
    if q and q.strip():
        query["name"] = {"$regex": re.escape(q.strip()), "$options": "i"}
    return await db.pc_officers.find(query, PUBLIC).sort("name_key", 1).to_list(2000)


async def save_officer(user, body, officer_id=None):
    cid = user["company_id"]
    name = clean(body.name, 120)
    if not name:
        raise HTTPException(400, "Officer ka naam likhiye")
    fields = {"name": name, "name_key": key_of(name), "department": clean(body.department, 120), "designation": clean(body.designation, 120)}
    clash = await db.pc_officers.find_one({"company_id": cid, "name_key": fields["name_key"], "department_key": key_of(fields["department"]),
                                           **({"id": {"$ne": officer_id}} if officer_id else {})}, {"_id": 0, "id": 1})
    if clash:
        raise HTTPException(409, f"'{name}' naam ka officer{' is vibhag me' if fields['department'] else ''} pehle se list me hai")
    fields["department_key"] = key_of(fields["department"])
    now = stamp()
    if officer_id:
        before = await db.pc_officers.find_one({"company_id": cid, "id": officer_id}, PUBLIC)
        if not before:
            raise HTTPException(404, "Officer nahi mila")
        if body.status in ("active", "inactive"):
            fields["status"] = body.status
        await db.pc_officers.update_one({"company_id": cid, "id": officer_id}, {"$set": {**fields, "updated_at": now, "updated_by": user["id"]}})
        if fields["name"] != before["name"]:
            await db.pc_entries.update_many({"company_id": cid, "officer_id": officer_id}, {"$set": {"officer_name": fields["name"]}})
        after = {**before, **fields}
        await create_audit_log(cid, "pc_officer", officer_id, "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
        return after
    doc = {"id": str(uuid4()), "company_id": cid, **fields, "status": "active", "created_by": user["id"], "created_by_name": user.get("name", ""),
           "created_at": now, "updated_at": now}
    await db.pc_officers.insert_one(dict(doc))
    await create_audit_log(cid, "pc_officer", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    return doc


# ── Entries ───────────────────────────────────────────────────────────────────

async def entry_fields(user, body):
    from material_movements import valid_site
    cid = user["company_id"]
    if not body.site_id:
        raise HTTPException(400, "Site chuniye")
    site = await valid_site(user, body.site_id)
    officer = await db.pc_officers.find_one({"company_id": cid, "id": body.officer_id}, PUBLIC) if body.officer_id else None
    if not officer:
        raise HTTPException(400, "Person chuniye: Govt Officers ki list se")
    if officer.get("status") != "active":
        raise HTTPException(409, f"{officer['name']} list me band hai; pehle chalu kariye")
    amount = money(body.amount)
    if amount <= 0 or amount != body.amount:
        raise HTTPException(400, "Amount zero se zyada ho aur paise do ank tak")
    return {"site_id": site["id"], "site_name": site["name"], "officer_id": officer["id"], "officer_name": officer["name"],
            "pc_date": valid_date(body.pc_date), "amount": amount, "given_by": clean(body.given_by, 120),
            "is_cash": bool(body.is_cash), "remarks": clean(body.remarks, 500)}


async def create_entry(user, body):
    cid = user["company_id"]
    fields = await entry_fields(user, body)
    now = stamp()
    doc = {"id": str(uuid4()), "company_id": cid, **fields, "is_cash": True, "factory_cash": True, "checked_status": "unchecked",
           "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    await pc_cash.guard(user, doc)   # before a PC number is taken
    doc["pc_no"] = await get_next_number(cid, "pc", "PC")
    await db.pc_entries.insert_one(dict(doc))
    doc.update(await pc_cash.settle(user, doc["id"]))
    await create_audit_log(cid, "pc_entry", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    return doc


async def load_entry(user, entry_id):
    from transaction_queries import assert_site_access
    doc = await db.pc_entries.find_one({"company_id": user["company_id"], "id": entry_id}, PUBLIC)
    if not doc:
        raise HTTPException(404, "PC entry nahi mili")
    assert_site_access(user, doc["site_id"])
    return doc


UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


async def edit_entry(user, entry_id, body):
    before = await load_entry(user, entry_id)
    if before.get("reversal_id") or before.get("reverses_pc_id"):
        raise HTTPException(409, "Reverse hui PC entry badli nahi jaati")
    reason = clean(body.reason, 300)
    if len(reason) < 3:
        raise HTTPException(400, "Badalne ki wajah likhiye")
    fields = await entry_fields(user, body)
    if before.get("factory_cash"):
        fields["is_cash"] = True
    changed = {k: {"from": before.get(k), "to": fields[k]} for k in EDITABLE if before.get(k) != fields[k]}
    if not changed:
        raise HTTPException(409, "Kuch badla nahi hai")
    await pc_cash.guard(user, {**before, **fields, "checked_status": "unchecked"})
    now = stamp()
    edit = {"at": now, "by": user["id"], "by_name": user.get("name", ""), "reason": reason, "changes": changed,
            "was_status": before.get("checked_status") or "unchecked"}
    await db.pc_entries.update_one({"company_id": user["company_id"], "id": entry_id}, {
        "$set": {**fields, "checked_status": "unchecked", "updated_at": now, "updated_by": user["id"], "updated_by_name": user.get("name", ""),
                 "edit_reason": reason},
        "$unset": UNCHECK, "$push": {"edits": edit}})
    await pc_cash.settle(user, entry_id)
    after = await load_entry(user, entry_id)
    await create_audit_log(user["company_id"], "pc_entry", entry_id, "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return after


async def reverse_entry(user, entry_id, body):
    cid = user["company_id"]
    source = await load_entry(user, entry_id)
    if source.get("reverses_pc_id"):
        raise HTTPException(409, "Yeh khud ek reverse entry hai")
    if source.get("reversal_id"):
        raise HTTPException(409, "Yeh PC entry pehle hi reverse ho chuki hai")
    if not counted(source):
        raise HTTPException(409, "Reject hui PC entry pehle hi total se bahar hai; reverse ki zaroorat nahi")
    reason = clean(body.reason, 300)
    if len(reason) < 3:
        raise HTTPException(400, "Reverse karne ki wajah likhiye")
    when = valid_date(body.date or today())
    if when < source["pc_date"]:
        raise HTTPException(400, "Reverse ki tareekh asli entry se pehle nahi ho sakti")
    now = stamp()
    reversal = {"id": str(uuid4()), "company_id": cid, "pc_no": await get_next_number(cid, "pc", "PCR"),
                **{k: source.get(k) for k in ("site_id", "site_name", "officer_id", "officer_name", "given_by", "is_cash")},
                "pc_date": when, "amount": -money(source["amount"]), "remarks": f"Reverse of {source['pc_no']}: {reason}", "reverses_pc_id": source["id"],
                "reverses_pc_no": source["pc_no"], "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user.get("name", ""),
                "created_at": now, "updated_at": now,
                **({"factory_cash": True, "cash_wallet_id": source.get("cash_wallet_id")} if source.get("factory_cash") else {})}
    await pc_cash.guard(user, reversal)
    claimed = await db.pc_entries.update_one({"company_id": cid, "id": source["id"], "reversal_id": {"$in": [None, ""]}},
                                             {"$set": {"reversal_id": reversal["id"], "reversal_no": reversal["pc_no"], "reversal_date": when,
                                                       "reversal_reason": reason, "updated_at": now}})
    if not claimed.modified_count:
        raise HTTPException(409, "Yeh PC entry pehle hi reverse ho chuki hai")
    await db.pc_entries.insert_one(dict(reversal))
    reversal.update(await pc_cash.settle(user, reversal["id"]))
    await create_audit_log(cid, "pc_entry", source["id"], "reverse", user["id"], user.get("name", ""), before_data=source,
                           after_data={"reversal_id": reversal["id"], "reversal_no": reversal["pc_no"], "date": when, "reason": reason})
    return reversal


async def check_entry(user, entry_id, body):
    from maker_checker import assert_not_maker
    import second_opinion
    if body.status not in ("checked", "rejected", "flagged"):
        raise HTTPException(400, "Status checked, rejected ya flagged hona chahiye")
    entry = await load_entry(user, entry_id)
    assert_not_maker(user, entry)
    comment = clean(body.comment, 300)
    if body.status != "checked" and len(comment) < 3:
        raise HTTPException(400, "Reject ya flag karne ki wajah likhiye")
    now = stamp()
    stage = "second_opinion" if entry.get("checked_status") == second_opinion.WAITING else "first"
    fields, outcome = second_opinion.decide(entry, body.status, user, comment, now)
    if outcome != second_opinion.WAITING:
        fields["checked_by_name"] = user.get("name", "")
    await pc_cash.guard(user, {**entry, **fields})
    if not (await db.pc_entries.update_one({"company_id": user["company_id"], "id": entry_id, **second_opinion.unchanged(entry)}, {"$set": fields})).matched_count:
        raise HTTPException(409, second_opinion.RACE)
    await after_check(user["company_id"], entry, outcome, user)
    await db.verification_audit.insert_one({"id": str(uuid4()), "request_id": str(uuid4()), "company_id": user["company_id"], "operator_id": user["id"],
        "operator_name": user.get("name", ""), "module": "pc_entries", "entity_id": entry_id, "stage": stage, "outcome": outcome,
        "action": "flag" if body.status == "flagged" else body.status, "result": "success", "comment": comment, "created_at": now})
    return {**entry, **fields}


async def after_check(company_id, entry, status, user=None):
    """A rejected reversal never happened: its original entry becomes a live entry again. The Factory wallet follows the new status."""
    if status == "rejected" and entry.get("reverses_pc_id"):
        await db.pc_entries.update_one({"company_id": company_id, "id": entry["reverses_pc_id"], "reversal_id": entry["id"]},
                                       {"$unset": {"reversal_id": "", "reversal_no": "", "reversal_date": "", "reversal_reason": ""},
                                        "$set": {"updated_at": stamp()}})
    if user:
        await pc_cash.settle(user, entry["id"])


def counted(doc):
    """Owner choice: a PC entry counts from the moment it is saved; only a rejected one is left out of totals."""
    return (doc.get("checked_status") or "unchecked") != "rejected"


def shaped(doc, user):
    from second_opinion import first_mine
    makers = {doc.get("created_by"), doc.get("updated_by")} - {None, ""}
    live = not doc.get("reversal_id") and not doc.get("reverses_pc_id")
    mine_first = first_mine(doc, user)
    return {**doc, "kind": "reversal" if doc.get("reverses_pc_id") else "reversed" if doc.get("reversal_id") else "entry", "counted": counted(doc),
            "can_edit": live and can(user, "edit"), "can_reverse": live and counted(doc) and can(user, "edit"), "first_mine": mine_first,
            "can_check": can(user, "approve") and user.get("id") not in makers and not mine_first and (doc.get("checked_status") or "unchecked") in ("unchecked", "flagged")}


async def find_entries(user, date_from=None, date_to=None, site_ids=None, officer_id=None, is_cash=None, checked_status=None, q=None, limit=5000):
    query = {"company_id": user["company_id"]}
    scope = site_ids_of(user, site_ids)
    if scope:
        query["site_id"] = {"$in": scope}
    if date_from or date_to:
        query["pc_date"] = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    if officer_id:
        query["officer_id"] = officer_id
    if is_cash is not None:
        query["is_cash"] = is_cash
    if checked_status:
        query["checked_status"] = checked_status
    if q and q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"officer_name": rx}, {"pc_no": rx}, {"given_by": rx}, {"remarks": rx}, {"site_name": rx}]
    return await db.pc_entries.find(query, PUBLIC).sort([("pc_date", -1), ("created_at", -1)]).to_list(limit)


def totals_of(rows):
    live = [r for r in rows if counted(r)]
    return {"total": money(sum(r["amount"] for r in live)), "cash": money(sum(r["amount"] for r in live if r.get("is_cash"))),
            "non_cash": money(sum(r["amount"] for r in live if not r.get("is_cash"))), "entries": len(live),
            "rejected": len(rows) - len(live), "rejected_total": money(sum(r["amount"] for r in rows if not counted(r)))}


# ── Reports ───────────────────────────────────────────────────────────────────

def line(r):
    return {k: r.get(k) for k in ("id", "pc_no", "pc_date", "site_id", "site_name", "officer_id", "officer_name", "amount", "is_cash", "given_by",
                                  "remarks", "checked_status", "created_by_name", "reverses_pc_no", "reversal_no")}


def grouped(rows, key, name, inner_key, inner_name):
    out = {}
    for r in rows:
        g = out.setdefault(r.get(key), {"id": r.get(key), "name": r.get(name) or "—", "rows": [], "inner": {}})
        g["rows"].append(r)
        i = g["inner"].setdefault(r.get(inner_key), {"id": r.get(inner_key), "name": r.get(inner_name) or "—", "rows": []})
        i["rows"].append(r)
    result = []
    for g in out.values():
        inner = sorted(({"id": i["id"], "name": i["name"], **totals_of(i["rows"]), "rows": [line(r) for r in i["rows"]]} for i in g["inner"].values()),
                       key=lambda x: (-x["total"], x["name"]))
        result.append({"id": g["id"], "name": g["name"], **totals_of(g["rows"]), "last_date": max(r["pc_date"] for r in g["rows"]),
                       "inner_count": len(inner), "inner": inner})
    return sorted(result, key=lambda x: (-x["total"], x["name"]))


async def report(user, kind, date_from=None, date_to=None, site_ids=None, officer_id=None):
    rows = await find_entries(user, date_from, date_to, site_ids, officer_id, limit=50000)
    base = {"kind": kind, "filters": {"date_from": date_from, "date_to": date_to, "site_ids": site_ids or [], "officer_id": officer_id},
            "totals": totals_of(rows), "generated_at": stamp()}
    if kind == "register":
        return {**base, "rows": [line(r) for r in sorted(rows, key=lambda r: (r["pc_date"], r.get("pc_no") or ""))]}
    if kind == "site-wise":
        return {**base, "groups": grouped(rows, "site_id", "site_name", "officer_id", "officer_name")}
    if kind == "officer-wise":
        return {**base, "groups": grouped(rows, "officer_id", "officer_name", "site_id", "site_name")}
    if kind == "summary":
        live = [r for r in rows if counted(r)]
        months = sorted({r["pc_date"][:7] for r in live})
        matrix = defaultdict(lambda: defaultdict(float))
        names = {}
        for r in live:
            matrix[r["site_id"]][r["pc_date"][:7]] += r["amount"]
            names[r["site_id"]] = r.get("site_name") or "—"
        site_month = sorted(({"site_id": sid, "site": names[sid], "months": {m: money(v.get(m, 0)) for m in months}, "total": money(sum(v.values()))}
                             for sid, v in matrix.items()), key=lambda x: (-x["total"], x["site"]))

        def split(field, label=lambda v: v or "(khaali)"):
            parts = defaultdict(list)
            for r in rows:
                parts[label(r.get(field))].append(r)
            return sorted(({"name": k, **totals_of(v)} for k, v in parts.items()), key=lambda x: (-x["total"], x["name"]))
        status_parts = defaultdict(list)
        for r in rows:
            status_parts[{"checked": "Checked", "rejected": "Rejected (total me nahi)", "flagged": "2nd Opinion"}.get(r.get("checked_status"), "Unchecked")].append(r)
        checking = sorted(({"name": k, "total": money(sum(r["amount"] for r in v)), "entries": len(v)} for k, v in status_parts.items()),
                          key=lambda x: (-x["total"], x["name"]))
        return {**base, "months": months, "site_month": site_month,
                "month_totals": {m: money(sum(s["months"][m] for s in site_month)) for m in months},
                "top_officers": [{k: g[k] for k in ("id", "name", "total", "entries", "inner_count", "last_date")}
                                 for g in grouped(rows, "officer_id", "officer_name", "site_id", "site_name")[:10]],
                "cash_split": split("is_cash", lambda v: "Cash" if v else "Cash nahi"),
                "given_by": split("given_by"), "checking": checking}
    raise HTTPException(404, "Yeh PC report nahi hai")


async def ensure_indexes():
    await db.pc_entries.create_index([("company_id", 1), ("site_id", 1), ("pc_date", -1)], name="pc_site_date")
    await db.pc_entries.create_index([("company_id", 1), ("id", 1)], unique=True, name="pc_entry_id")
    await db.pc_entries.create_index([("company_id", 1), ("officer_id", 1), ("pc_date", -1)], name="pc_officer_date")
    await db.pc_entries.create_index([("company_id", 1), ("checked_status", 1), ("created_at", -1)], name="pc_checking")
    await db.pc_officers.create_index([("company_id", 1), ("name_key", 1), ("department_key", 1)], unique=True, name="pc_officer_name")
    await db.pc_officers.create_index([("company_id", 1), ("id", 1)], unique=True, name="pc_officer_id")
    await pc_cash.ensure_indexes()

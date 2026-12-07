"""Subcontract bill (owner plan S5 + S6, 2026-12-03). One contractor at one site: any of his thekas' un-billed entries, Fixed
milestones (poora ya thoda-thoda) or kist, optional katauti (Material / Penalty / Other, each before or after GST), optional GST,
optional retention (% and/or Rs, on the amount before GST or on the full bill, with an optional release date).
It is a normal bill in the books: party liability, payments, retention release, Checking. Only this screen edits it (always
with a reason, the bill goes back to Checking); it is never deleted (owner rule 2026-12-03, like every bill)."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from fastapi import HTTPException

from deps import create_audit_log, db, get_next_number, serialize_doc
from rejected_rule import counting
from labour_register import PUBLIC, clean, contractor, rights, stamp
from master_changes import GONE
from register_billing import BILL_TYPE, bill_lines
from supplier_settlement import money

MAX_ENTRIES = 300
KATAUTI = {"material": "Material", "penalty": "Penalty", "other": "Other"}
WHEN = {"before_gst": "GST se pehle", "after_gst": "GST ke baad"}


def need_bill_right(user, editing=False):
    allowed = rights(user)["bill"] if not editing else bool(user.get("is_owner") or user.get("is_super_admin")
                                                             or "finance.bill.edit" in (user.get("permission_keys") or []))
    if not allowed:
        raise HTTPException(403, "Bill badalne ki permission chahiye" if editing else "Bill banane ki permission chahiye")


def dec(value):
    return Decimal(str(value or 0))


async def scope(user, site_id, party_id, before=None, deal_id=None):
    """Site (write rules), contractor and his live / closed thekas on the site (C2: only the chosen deal's stages; one bill = one deal).
    An edit keeps its own site, contractor and deal."""
    from material_movements import valid_site
    cid = user["company_id"]
    if before:
        if (site_id, party_id) != (before["site_id"], before["party_id"]):
            raise HTTPException(409, "Bill ki site aur subcontractor nahi badalte")
        if before.get("sc_deal_id") and deal_id and deal_id != before["sc_deal_id"]:
            raise HTTPException(409, "Bill ka deal nahi badalta")
        deal_id = before.get("sc_deal_id") or deal_id
        party = await db.parties.find_one({"company_id": cid, "id": party_id}, PUBLIC) or {}
    else:
        party = await contractor(cid, party_id)
    site = await valid_site(user, site_id)
    thekas = await db.subcontracts.find({"company_id": cid, "site_id": site_id, "party_id": party_id, "status": GONE, **({"deal_id": deal_id} if deal_id else {})},
                                        PUBLIC).to_list(500)
    if not thekas:
        raise HTTPException(404, "Is site par is subcontractor ka koi Subcontract nahi" if not deal_id else "Is deal me koi stage nahi")
    return site, party, {t["id"]: t for t in thekas}


async def billed_fixed(cid, theka_ids, skip_bill=None):
    """{(theka_id, milestone_id or None): Rs} already billed from Fixed, on all bills except one (the bill being edited)."""
    query = counting({"company_id": cid, "subcontract_ids": {"$in": list(theka_ids)}, "status": {"$ne": "cancelled"}, **({"id": {"$ne": skip_bill}} if skip_bill else {})})
    out = defaultdict(Decimal)
    async for bill in db.bills.find(query, {"_id": 0, "sc_parts": 1}):
        for part in bill.get("sc_parts") or []:
            out[(part["theka_id"], part.get("milestone_id"))] += dec(part["amount"])
    return out


def fixed_room(theka, billed):
    """What the theka's Fixed amount can still bill: per milestone, and the kist part (Fixed minus all milestones)."""
    fixed = theka.get("fixed")
    if not fixed:
        return None
    amount, tid = dec(fixed["amount"]), theka["id"]
    rows = []
    for m in fixed.get("milestones") or []:
        share = money(amount * dec(m["percent"]) / 100)
        done = money(billed.get((tid, m["id"]), 0))
        rows.append({"id": m["id"], "name": m["name"], "percent": m["percent"], "amount": share, "billed": done, "left": money(dec(share) - dec(done))})
    kist_total = money(amount - sum((dec(r["amount"]) for r in rows), Decimal(0)))
    kist_billed = money(billed.get((tid, None), 0))
    return {"amount": money(amount), "milestones": rows, "kist": {"total": kist_total, "billed": kist_billed, "left": money(dec(kist_total) - dec(kist_billed))},
            "billed": money(sum((dec(v) for (t, _), v in billed.items() if t == tid), Decimal(0)))}


async def check_fixed_change(cid, theka, new_fixed):
    """A theka's Fixed can change after bills only while every billed milestone / kist still fits (S3 edit guard)."""
    billed = {k: v for k, v in (await billed_fixed(cid, [theka["id"]])).items() if v}
    if not billed:
        return
    room = fixed_room({**theka, "fixed": new_fixed}, billed) if new_fixed else None
    if not room:
        raise HTTPException(409, "Is subcontract ke Fixed ka bill ban chuka hai; Fixed hataya nahi ja sakta")
    known = {m["id"] for m in room["milestones"]}
    for (_, mid), done in billed.items():
        if mid is not None and mid not in known:
            raise HTTPException(409, "Jis milestone ka bill ban chuka hai woh hataya nahi ja sakta")
    if any(m["left"] < 0 for m in room["milestones"]) or room["kist"]["left"] < 0:
        raise HTTPException(409, "Nayi Fixed rakam / milestone bane hue bills se kam ho rahi hai")


async def fixed_overflow(cid, parts):
    """After a save: did a bill made at the same moment take the same Fixed room? (two saves cannot both fit)"""
    tids = list({p["theka_id"] for p in parts})
    if not tids:
        return False
    billed = await billed_fixed(cid, tids)
    for theka in await db.subcontracts.find({"company_id": cid, "id": {"$in": tids}}, PUBLIC).to_list(50):
        room = fixed_room(theka, billed)
        if room and (any(m["left"] < 0 for m in room["milestones"]) or room["kist"]["left"] < 0):
            return True
    return False


async def entries_for(cid, site_id, party_id, theka_ids, bill_id=None, ids=None):
    """Theka entries that can be on this bill: un-billed (or already on this bill), live, not a Rs 0 record."""
    query = counting({"company_id": cid, "site_id": site_id, "party_id": party_id, "subcontract_id": {"$in": list(theka_ids)}, "status": "active",
                      "sc_record": {"$ne": True}, "bill_id": {"$in": [None, ""] + ([bill_id] if bill_id else [])}, **({"id": {"$in": ids}} if ids is not None else {})})
    return await db.labour_register.find(query, PUBLIC).sort([("entry_date", 1), ("created_at", 1)]).to_list(MAX_ENTRIES + 1)


async def billable(user, site_id, party_id, bill_id=None, deal_id=None):
    """For the bill screen: each theka with its open entries and its Fixed room (an edit sees its own bill's entries and parts as free)."""
    from labour_deals import sees_money
    if not sees_money(user):
        raise HTTPException(403, "Subcontract bill sirf paisa dekhne wale banate hain")
    cid = user["company_id"]
    before = await load_bill(user, bill_id) if bill_id else None
    site, party, thekas = await scope(user, site_id, party_id, before, deal_id)
    billed = await billed_fixed(cid, thekas, bill_id)
    rows = await entries_for(cid, site_id, party_id, thekas, bill_id)
    by_theka = defaultdict(list)
    for e in rows[:MAX_ENTRIES]:
        by_theka[e["subcontract_id"]].append({k: e.get(k) for k in ("id", "entry_no", "entry_date", "total_amount", "attendance", "work", "bill_id", "remarks")})
    return {"site": {"id": site["id"], "name": site.get("name")}, "party": {"id": party.get("id"), "name": party.get("name")},
            "thekas": [{"id": t["id"], "work_id": t["work_id"], "work_name": t["work_name"], "status": t["status"],
                        "fixed": fixed_room(t, billed), "entries": by_theka.get(t["id"], [])} for t in thekas.values()]}


def katauti_rows(rows):
    out = []
    for row in rows:
        if row.kind not in KATAUTI:
            raise HTTPException(400, "Katauti: Material, Penalty ya Other")
        if row.when not in WHEN:
            raise HTTPException(400, "Katauti GST se pehle ya GST ke baad")
        name, note = clean(row.name, 80, "Katauti ka naam"), clean(row.note, 200, "Katauti note")
        if row.quantity is not None and row.rate is not None:
            if money(row.rate) != row.rate or round(row.quantity, 4) != row.quantity:
                raise HTTPException(400, "Katauti: matra 4 ank tak, rate paise tak")
            amount = money(dec(row.quantity) * dec(row.rate))
        else:
            if row.amount is None or money(row.amount) != row.amount:
                raise HTTPException(400, "Katauti ki rakam paise tak likhiye")
            amount = money(row.amount)
        if amount <= 0:
            raise HTTPException(400, f"{KATAUTI[row.kind]} katauti ki rakam 0 se zyada ho")
        if row.kind == "penalty" and len(note or name) < 3:
            raise HTTPException(400, "Penalty ki wajah likhiye")
        out.append({"id": row.id or str(uuid4()), "kind": row.kind, "label": KATAUTI[row.kind], "name": name or KATAUTI[row.kind], "note": note,
                    "quantity": row.quantity if row.rate is not None else None, "unit": clean(row.unit, 20, "Unit") or None,
                    "rate": row.rate if row.quantity is not None else None, "amount": amount, "when": row.when})
    return out


def parts_of(body_parts, thekas, billed):
    merged = defaultdict(Decimal)
    for p in body_parts:
        if money(p.amount) != p.amount:
            raise HTTPException(400, "Fixed ki rakam paise tak likhiye")
        merged[(p.theka_id, p.milestone_id or None)] += dec(p.amount)
    out = []
    for (tid, mid), amount in merged.items():
        theka = thekas.get(tid)
        room = fixed_room(theka, billed) if theka else None
        if not room:
            raise HTTPException(400, "Is subcontract me Fixed rakam nahi hai")
        if mid:
            m = next((x for x in room["milestones"] if x["id"] == mid), None)
            if not m:
                raise HTTPException(404, "Milestone nahi mila; list dobara kholiye")
            left, name = m["left"], m["name"]
        else:
            left, name = room["kist"]["left"], None
        if money(amount) > left:
            raise HTTPException(409, f"{theka['work_name']} · {name or 'Kist'}: Rs {left:,.2f} se zyada bill nahi banta")
        out.append({"theka_id": tid, "work_name": theka["work_name"], "milestone_id": mid, "milestone_name": name, "amount": money(amount)})
    return out


def fixed_lines(parts):
    return [{"item_id": None, "item_name": f"Fixed · {p['milestone_name'] or 'Kist'}", "unit": "milestone" if p["milestone_id"] else "kist", "quantity": 1.0,
             "rate": p["amount"], "amount": p["amount"], "description": f"Subcontract · {p['work_name']}", "tax_percent": 0.0, "tax_amount": 0.0,
             "total_amount": p["amount"], "track_inventory": False} for p in parts]


def retention_of(body, taxable, grand):
    r = body.retention
    if not r or (not r.percent and not r.amount):
        return None, Decimal(0)
    if r.on not in WHEN:
        raise HTTPException(400, "Retention GST se pehle ki rakam par ya poore bill par")
    if round(r.percent, 2) != r.percent or money(r.amount) != r.amount:
        raise HTTPException(400, "Retention: % 2 ank tak, rakam paise tak")
    if r.release_on:
        valid_day(r.release_on)
        if r.release_on < body.bill_date:
            raise HTTPException(400, "Retention chhootne ki tareekh bill ki tareekh se pehle nahi")
    base = taxable if r.on == "before_gst" else grand
    held = dec(money(base * dec(r.percent) / 100)) + dec(money(r.amount))
    if held > grand:
        raise HTTPException(400, "Retention bill ki rakam se zyada nahi")
    return {"percent": r.percent, "amount": money(r.amount), "on": r.on, "base": money(base), "release_on": r.release_on or None}, held


def valid_day(value):
    try:
        date.fromisoformat(value or "")
    except ValueError:
        raise HTTPException(400, "Date sahi nahi hai") from None
    return value


def bill_day(value):
    from labour_register import today
    if valid_day(value) > today():
        raise HTTPException(400, "Aage ki tareekh ka bill nahi banta")
    return value


async def figures(user, body, site, party, thekas, entries, bill_id=None):
    """Every number of the bill from its parts; the same code for the preview and the save."""
    if not 0 <= body.gst_percent <= 28 or round(body.gst_percent, 2) != body.gst_percent:
        raise HTTPException(400, "GST 0 se 28% tak")
    late = [e["entry_no"] for e in entries if e["entry_date"] > body.bill_date]
    if late:
        raise HTTPException(400, f"Bill ki tareekh se baad ki entries: {', '.join(late[:5])}")
    billed = await billed_fixed(user["company_id"], thekas, bill_id)
    parts = parts_of(body.parts, thekas, billed)
    katauti = katauti_rows(body.katauti)
    by_work = defaultdict(list)
    for e in entries:
        by_work[e["subcontract_id"]].append(e)
    lines = [{**line, "description": f"Subcontract · {thekas[tid]['work_name']}"} for tid, rows in by_work.items() for line in bill_lines(rows)]
    lines += fixed_lines(parts)
    entries_total = sum((dec(e.get("total_amount")) for e in entries), Decimal(0))
    fixed_total = sum((dec(p["amount"]) for p in parts), Decimal(0))
    subtotal = entries_total + fixed_total
    if not lines or subtotal <= 0:
        raise HTTPException(400, "Bill me koi entry ya Fixed rakam chuniye")
    before = sum((dec(k["amount"]) for k in katauti if k["when"] == "before_gst"), Decimal(0))
    after = sum((dec(k["amount"]) for k in katauti if k["when"] == "after_gst"), Decimal(0))
    taxable = subtotal - before
    if taxable <= 0:
        raise HTTPException(400, "GST se pehle ki katauti bill ki rakam ke barabar ya zyada hai")
    gst = dec(money(taxable * dec(body.gst_percent) / 100))
    grand = taxable + gst - after
    if grand <= 0:
        raise HTTPException(400, "Katauti ke baad bill ki rakam 0 ya kam ho rahi hai")
    retention, held = retention_of(body, taxable, grand)
    refs = [{"entry_id": e["id"], "entry_no": e["entry_no"], "entry_date": e["entry_date"], "amount": e.get("total_amount") or 0,
             "work_name": thekas[e["subcontract_id"]]["work_name"], "theka_id": e["subcontract_id"]} for e in entries]
    works = list(dict.fromkeys([thekas[e["subcontract_id"]]["work_name"] for e in entries] + [p["work_name"] for p in parts]))
    used = sorted({e["subcontract_id"] for e in entries} | {p["theka_id"] for p in parts})
    deals = {thekas[t].get("deal_id") for t in used}
    if len(deals) > 1:
        raise HTTPException(400, "Ek bill me ek hi deal ke stages aate hain (har deal ka apna ledger); deal chun kar bill banaiye")
    return {"lines": lines, "deal_id": deals.pop() if deals else None, "refs": refs, "parts": parts, "katauti": katauti, "retention": retention, "works": works,
            "theka_ids": sorted({e["subcontract_id"] for e in entries} | {p["theka_id"] for p in parts}),
            "totals": {"entries": money(entries_total), "fixed": money(fixed_total), "subtotal": money(subtotal), "katauti_before": money(before),
                       "taxable": money(taxable), "gst": money(gst), "katauti_after": money(after), "grand_total": money(grand),
                       "retention": money(held), "payable": money(grand - held), "rounding": money(subtotal - sum((dec(l["amount"]) for l in lines), Decimal(0)))}}


def bill_values(body, party, f):
    t = f["totals"]
    ns = SimpleNamespace(bill_date=body.bill_date, due_date=body.due_date or body.bill_date, grand_total=t["grand_total"], retention_amount=t["retention"],
                         withholding_amount=0.0, party_type=party.get("party_type"), party_id=party.get("id"), site_id=body.site_id)
    from bill_settlement_core import invoice_fields
    discount = money(dec(t["katauti_before"]) + dec(t["katauti_after"]))
    return ns, {"bill_date": body.bill_date, "due_date": body.due_date or body.bill_date, "line_items": f["lines"], "subtotal": t["subtotal"], "total_amount": t["subtotal"],
                "discount_type": "flat", "discount_value": discount, "discount_amount": discount, "gst_percent": body.gst_percent, "gst_amount": t["gst"],
                "tax_amount": t["gst"], "grand_total": t["grand_total"], "rounding_adjustment": t["rounding"], "is_audit": t["gst"] > 0,
                "register_entry_ids": [r["entry_id"] for r in f["refs"]], "register_refs": f["refs"], "subcontract_ids": f["theka_ids"], "sc_deal_id": f["deal_id"],
                "sc_parts": f["parts"], "sc_katauti": f["katauti"], "sc_retention": f["retention"], "sc_totals": t,
                "supplier_invoice_no": clean(body.contractor_bill_no, 60, "Subcontractor ka bill no") or None,
                "remarks": clean(body.remarks, 500, "Remarks") or f"Subcontract: {', '.join(f['works'][:10])}", **invoice_fields(ns)}


async def preview(user, body, bill_id=None):
    need_bill_right(user, editing=bool(bill_id))
    cid = user["company_id"]
    before = await load_bill(user, bill_id) if bill_id else None
    bill_day(body.bill_date)
    site, party, thekas = await scope(user, body.site_id, body.party_id, before, body.deal_id)
    ids = list(dict.fromkeys(body.entry_ids))
    entries = await entries_for(cid, body.site_id, body.party_id, thekas, bill_id, ids)
    if len(entries) != len(ids):
        raise HTTPException(409, "Kuch entries ka bill ban chuka hai ya woh badal gayi hain. List dobara kholiye.")
    return (await figures(user, body, site, party, thekas, entries, bill_id))["totals"]


async def release(cid, bill_id, ids):
    await db.labour_register.update_many({"company_id": cid, "bill_id": bill_id, "id": {"$in": list(ids)}},
                                         {"$set": {"bill_id": None, "bill_no": None}, "$unset": {"billed_at": "", "bill_date": ""}})


async def claim(cid, site_id, party_id, thekas, bill_id, ids, bill_date):
    """Entries are claimed first (race-safe); a short claim gives every claimed one back."""
    if not ids:
        return
    done = await db.labour_register.update_many(
        counting({"company_id": cid, "id": {"$in": list(ids)}, "status": "active", "bill_id": {"$in": [None, ""]}, "sc_record": {"$ne": True},
                  "site_id": site_id, "party_id": party_id, "subcontract_id": {"$in": list(thekas)}, "entry_date": {"$lte": bill_date}}),
        {"$set": {"bill_id": bill_id, "billed_at": stamp(), "bill_date": bill_date}})
    if done.modified_count != len(ids):
        await release(cid, bill_id, ids)
        raise HTTPException(409, "Kuch entries ka bill ban chuka hai, cancel ya Rejected hain ya bill ki tareekh ke baad ki hain. List dobara kholiye.")


async def create(user, body):
    from materialization import on_bill_create
    need_bill_right(user)
    cid = user["company_id"]
    bill_day(body.bill_date)
    site, party, thekas = await scope(user, body.site_id, body.party_id, deal_id=body.deal_id)
    ids = list(dict.fromkeys(body.entry_ids))
    if len(ids) > MAX_ENTRIES:
        raise HTTPException(400, f"Ek bill me {MAX_ENTRIES} se zyada entries nahi")
    bill_id = str(uuid4())
    await claim(cid, site["id"], party["id"], thekas, bill_id, ids, body.bill_date)
    try:
        entries = await entries_for(cid, site["id"], party["id"], thekas, bill_id, ids)
        f = await figures(user, body, site, party, thekas, entries)
        ns, values = bill_values(body, party, f)
        now, bill_no = stamp(), await get_next_number(cid, "bill", "BILL")
        bill = {"id": bill_id, "company_id": cid, "bill_no": bill_no, **values, "bill_type": BILL_TYPE.get(party["party_type"], "subcontractor_bill"),
                "site_id": site["id"], "project_id": site.get("project_id"), "party_id": party["id"], "party_type": party["party_type"],
                "source_challan_id": None, "document_type": "external_purchase", "source": "subcontract", "subcontract_bill": True,
                "transport_charge": 0.0, "labour_charge": 0.0, "other_charge": 0.0, "attachments": [], "challan_refs": [], "checked_status": "unchecked",
                "physical_receipt_date": body.bill_date, "created_by": user["id"], "created_at": now, "updated_at": now}
        await db.bills.insert_one(dict(bill))
        if await fixed_overflow(cid, f["parts"]):
            await db.bills.delete_one({"company_id": cid, "id": bill_id})
            raise HTTPException(409, "Isi waqt doosra bill bhi bana; Fixed ki bachi rakam dobara dekhiye")
    except BaseException:
        await release(cid, bill_id, ids)
        raise
    await db.labour_register.update_many({"company_id": cid, "bill_id": bill_id}, {"$set": {"bill_no": bill_no}})
    await create_audit_log(cid, "bill", bill_id, "create_from_subcontract", user["id"], user.get("name", ""), after_data=bill)
    await on_bill_create(cid, site["id"], body.bill_date, bill["total_amount"], bill["grand_total"])
    return serialize_doc(bill)


async def load_bill(user, bill_id):
    from transaction_queries import assert_site_access
    bill = await db.bills.find_one({"company_id": user["company_id"], "id": bill_id, "subcontract_bill": True}, {"_id": 0})
    if not bill:
        raise HTTPException(404, "Subcontract bill nahi mila")
    assert_site_access(user, bill["site_id"])
    return bill


SAME = ("bill_date", "due_date", "line_items", "discount_amount", "gst_percent", "grand_total", "register_entry_ids", "sc_parts", "sc_katauti",
        "sc_retention", "supplier_invoice_no", "remarks", "retention_amount")


async def edit(user, bill_id, body):
    from materialized_changes import on_source_change
    from source_corrections import recheck_update
    from supplier_settlement import guard_allocated_bill_edit
    need_bill_right(user, editing=True)
    cid = user["company_id"]
    before = await load_bill(user, bill_id)
    reason = clean(body.reason, 300, "Wajah")
    if len(reason) < 3:
        raise HTTPException(400, "Badlaav ki wajah likhiye (history me rahegi)")
    bill_day(body.bill_date)
    site, party, thekas = await scope(user, body.site_id, body.party_id, before, body.deal_id)
    ids = list(dict.fromkeys(body.entry_ids))
    if len(ids) > MAX_ENTRIES:
        raise HTTPException(400, f"Ek bill me {MAX_ENTRIES} se zyada entries nahi")
    old = set(before.get("register_entry_ids") or [])
    added = [i for i in ids if i not in old]
    await claim(cid, site["id"], party["id"], thekas, bill_id, added, body.bill_date)
    try:
        entries = await entries_for(cid, site["id"], party["id"], thekas, bill_id, ids)
        if len(entries) != len(ids):
            raise HTTPException(409, "Kuch entries badal gayi hain. List dobara kholiye.")
        f = await figures(user, body, site, party, thekas, entries, bill_id)
        ns, values = bill_values(body, party, f)
        if body.remarks is None:
            values["remarks"] = before.get("remarks")
        plain = lambda doc, k: [{x: y for x, y in r.items() if x != "id"} for r in doc.get(k) or []] if k == "sc_katauti" else doc.get(k)  # noqa: E731
        if all(plain(values, k) == plain(before, k) for k in SAME):
            raise HTTPException(400, "Kuch nahi badla")
        if any(values[k] != before.get(k, 0) for k in ("grand_total", "retention_amount", "bill_date")) and \
                await db.bill_retention_events.find_one({"company_id": cid, "bill_id": bill_id}, {"_id": 0, "id": 1}):
            raise HTTPException(409, "Is bill ka retention chhoda ja chuka hai; ab iski rakam, retention aur tareekh nahi badalti (baaki cheezein badal sakti hain)")
        await guard_allocated_bill_edit(user, before, ns)
    except BaseException:
        await release(cid, bill_id, added)
        raise
    values.update(correction_reason=reason, updated_by=user["id"], revision=before.get("revision", 1) + 1)
    await db.bills.update_one({"company_id": cid, "id": bill_id}, recheck_update(values))
    await release(cid, bill_id, old - set(ids))
    await db.labour_register.update_many({"company_id": cid, "bill_id": bill_id}, {"$set": {"bill_no": before["bill_no"], "bill_date": body.bill_date}})
    after = await db.bills.find_one({"company_id": cid, "id": bill_id}, {"_id": 0})
    await create_audit_log(cid, "bill", bill_id, "update_from_subcontract", user["id"], user.get("name", ""), before_data=before, after_data=after)
    await on_source_change(cid, "bills", before, after)
    return serialize_doc(after)


async def theka_bills(cid, thekas):
    """Money view of every theka card: its bills (share of this theka, retention held / release date) and its Fixed room."""
    from bill_settlement_core import positions
    ids = [t["id"] for t in thekas]
    if not ids:
        return {}
    bills = await db.bills.find(counting({"company_id": cid, "subcontract_ids": {"$in": ids}, "status": {"$ne": "cancelled"}}),
                                {"_id": 0, "id": 1, "bill_no": 1, "bill_date": 1, "grand_total": 1, "retention_amount": 1, "withholding_amount": 1,
                                 "checked_status": 1, "sc_parts": 1, "register_refs": 1, "subcontract_ids": 1, "sc_retention": 1, "site_id": 1}).sort("bill_date", 1).to_list(2000)
    pos = await positions(cid, bills)
    billed = await billed_fixed(cid, ids)
    out = {t["id"]: {"fixed": fixed_room(t, billed), "bills": []} for t in thekas}
    for b in bills:
        p = pos.get(b["id"], {})
        for tid in b.get("subcontract_ids") or []:
            if tid not in out:
                continue
            share = sum((dec(r["amount"]) for r in b.get("register_refs") or [] if r.get("theka_id") == tid), Decimal(0)) \
                + sum((dec(x["amount"]) for x in b.get("sc_parts") or [] if x["theka_id"] == tid), Decimal(0))
            out[tid]["bills"].append({"id": b["id"], "bill_no": b["bill_no"], "bill_date": b["bill_date"], "grand_total": b["grand_total"],
                                      "share": money(share), "checked_status": b.get("checked_status"), "retention_amount": p.get("retention_amount", 0),
                                      "retention_held": p.get("retention_held", 0), "payable_now": p.get("payable_now", 0),
                                      "release_on": (b.get("sc_retention") or {}).get("release_on"), "shared": len(b.get("subcontract_ids") or []) > 1})
    return out

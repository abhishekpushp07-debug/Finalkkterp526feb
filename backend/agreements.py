"""Monthly agreements (owner 2026-12-07, Kharcha ka Ek Niyam M4b Kiraya, M5b Fees): party, site, kya cheez, mahine ki rakam, shuru ki
tareekh, band ki tareekh. Every month's 'dena hai' is made on its own, for the whole month, on the day of the month the agreement started
(no half months). A month is made once (unique bill per agreement and month); a night that missed it makes it the next time. A month's
amount is changed with Edit and a reason (back to Checking); the amount for later months can change, or the agreement can be closed;
the history stays. A month bill is dues only; kharcha is the payment."""
import calendar
import re
from datetime import date
from uuid import uuid4

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

import usage_register as ur
from deps import (
    create_audit_log,
    db,
    get_bill_type_for_party,
    get_next_number,
    serialize_doc,
)
from labour_register import PUBLIC, UNCHECK, clean, number, stamp, today
from materialization import on_bill_create
from materialized_changes import on_source_change
from supplier_settlement import allocated_by_bill, money

MAX_MONTHS = 120
SYSTEM = {"id": "system", "name": "Apne aap (agreement)"}
MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


def month_of(day):
    return day[:7]


def due_day(start, month):
    """The month's own day: the agreement's start day, or the month's last day when the month is shorter."""
    y, m = int(month[:4]), int(month[5:])
    return date(y, m, min(int(start[8:10]), calendar.monthrange(y, m)[1])).isoformat()


def next_month(month):
    y, m = int(month[:4]), int(month[5:])
    return f"{y + m // 12}-{m % 12 + 1:02d}"


def months_due(agreement, upto):
    """(month, due date) from the start month while the due date has come and is inside the agreement."""
    month, out = month_of(agreement["start_date"]), []
    end = min(upto, agreement.get("end_date") or upto)
    while len(out) < MAX_MONTHS and (day := due_day(agreement["start_date"], month)) <= end:
        out.append((month, day))
        month = next_month(month)
    return out


def rate_for(agreement, month):
    return [r for r in agreement["rates"] if r["from_month"] <= month][-1]


def amount_now(agreement, last_made):
    """Running: this month's amount. Closed: the last made month's (a later rate never applies)."""
    if agreement["status"] == "closed":
        month = last_made or month_of(agreement["start_date"])
    else:
        month = max(month_of(today()), month_of(agreement["start_date"]))
    return rate_for(agreement, month)["amount"]


def can_bill(book, user, action="create"):
    ur.allowed(book, user, action)
    if not ur.rights(book, user)["bill"]:
        raise HTTPException(403, "Agreement ke mahine bill hain: bill banane ki permission chahiye")


def money_in(value, what="Mahine ki rakam"):
    amount = money(number(value, what))
    if amount <= 0:
        raise HTTPException(400, f"{what} zero se zyada ho")
    return amount


def gst_in(value):
    gst = float(value or 0)
    if not 0 <= gst <= 28:
        raise HTTPException(400, "GST 0 se 28% tak")
    return gst


def amounts(amount, gst_percent, label, unit, note):
    """The money part of a one-line bill (a month of an agreement, a fee entry): line, subtotal, GST, grand total."""
    gst = money(amount * gst_percent / 100)
    line = {"item_id": None, "item_name": label, "unit": unit, "rate": amount, "quantity": 1.0, "amount": amount, "description": note,
            "tax_percent": 0.0, "tax_amount": 0.0, "total_amount": amount, "track_inventory": False}
    return {"line_items": [line], "subtotal": amount, "total_amount": amount, "gst_percent": gst_percent, "gst_amount": gst, "tax_amount": gst,
            "grand_total": money(amount + gst), "is_audit": gst > 0}


def one_line_bill(head, day, bill_type, by, now, money_part):
    """A bill that is its own source: head = company, site, project, party, party_type, source fields; Checking like every bill."""
    return {"id": str(uuid4()), "bill_date": day, "due_date": day, "bill_type": bill_type, "source_challan_id": None,
            "document_type": "external_purchase", "discount_type": "flat", "discount_value": 0.0, "discount_amount": 0.0, "transport_charge": 0.0,
            "labour_charge": 0.0, "other_charge": 0.0, "rounding_adjustment": 0.0, "supplier_invoice_no": None, "attachments": [], "challan_refs": [],
            "checked_status": "unchecked", "physical_receipt_date": day, "created_by": by["id"], "created_by_name": by.get("name", ""),
            "created_at": now, "updated_at": now, **head, **money_part}


def month_bill(agreement, month, day, bill_type, now):
    rate = rate_for(agreement, month)
    label = f"{agreement['item']} · {calendar.month_abbr[int(month[5:])]} {month[:4]}"
    head = {k: agreement.get(k) for k in ("company_id", "site_id", "project_id", "party_id", "party_type")}
    head |= {"source": "agreement", "agreement_id": agreement["id"], "agreement_no": agreement["agreement_no"], "agreement_month": month,
             "agreement_model": agreement["model"], "remarks": f"{agreement['name']} {agreement['agreement_no']}: {label}"}
    return one_line_bill(head, day, bill_type, SYSTEM, now, amounts(rate["amount"], rate["gst_percent"], label, "mahina", agreement["name"]))


async def catch_up(agreement, upto=None):
    """Makes every month that is due and not made yet; returns how many were made. Safe to run again (unique month)."""
    cid = agreement["company_id"]
    made = {b["agreement_month"] for b in await db.bills.find({"company_id": cid, "agreement_id": agreement["id"]}, {"_id": 0, "agreement_month": 1}).to_list(MAX_MONTHS + 10)}
    wanted = [(m, d) for m, d in months_due(agreement, upto or today()) if m not in made]
    if not wanted:
        return 0
    bill_type, count = await get_bill_type_for_party(cid, agreement["party_type"]), 0
    for month, day in wanted:
        bill = month_bill(agreement, month, day, bill_type, stamp())
        bill["bill_no"] = await get_next_number(cid, "bill", "BILL")
        try:
            await db.bills.insert_one(dict(bill))
        except DuplicateKeyError:      # another run made it a moment ago
            continue
        count += 1
        await create_audit_log(cid, "bill", bill["id"], "create_from_agreement", SYSTEM["id"], SYSTEM["name"], after_data=bill)
        await on_bill_create(cid, bill["site_id"], bill["bill_date"], bill["total_amount"], bill["grand_total"])
    await db.agreements.update_one({"company_id": cid, "id": agreement["id"]}, {"$set": {"months_checked_at": stamp()}})
    return count


async def create(book, cfg, user, body):
    from material_movements import valid_site
    can_bill(book, user)
    cid = user["company_id"]
    party = await ur.party_of(book, cid, body.party_id)
    site = await valid_site(user, body.site_id) if body.site_id else None
    if not site:
        raise HTTPException(400, "Site chuniye")
    item = clean(body.item, 120, "Kya cheez")
    if not item:
        raise HTTPException(400, f"{cfg['item']} likhiye")
    start = re.fullmatch(r"\d{4}-\d{2}-\d{2}", body.start_date or "") and body.start_date
    try:
        date.fromisoformat(start or "")
    except ValueError:
        raise HTTPException(400, "Shuru ki tareekh sahi nahi hai") from None
    end = valid_end(body.end_date, start)
    now = stamp()
    doc = {"id": str(uuid4()), "company_id": cid, "agreement_no": await get_next_number(cid, f"agreement_{book.model}", cfg["prefix"]),
           "model": book.model, "name": cfg["name"], "party_id": party["id"], "party_name": party["name"], "party_type": party["party_type"],
           "site_id": site["id"], "site_name": site["name"], "project_id": site.get("project_id"), "item": item, "start_date": start, "end_date": end,
           "rates": [{"from_month": month_of(start), "amount": money_in(body.amount), "gst_percent": gst_in(body.gst_percent), "at": now,
                      "by": user["id"], "by_name": user.get("name", ""), "reason": "Agreement bana"}],
           "status": "active", "remarks": clean(body.remarks, 500, "Remarks"), "created_by": user["id"], "created_by_name": user.get("name", ""),
           "created_at": now, "updated_at": now}
    await db.agreements.insert_one(dict(doc))
    await create_audit_log(cid, "agreements", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    await catch_up(doc)
    return await load(book, user, doc["id"])


def valid_end(end, start):
    if not end:
        return None
    try:
        date.fromisoformat(end)
    except ValueError:
        raise HTTPException(400, "Band ki tareekh sahi nahi hai") from None
    if end < start:
        raise HTTPException(400, "Band ki tareekh shuru se pehle nahi")
    return end


async def months(cid, agreement_id):
    return await db.bills.find({"company_id": cid, "agreement_id": agreement_id},
                               {"_id": 0, "id": 1, "bill_no": 1, "bill_date": 1, "agreement_month": 1, "subtotal": 1, "gst_amount": 1, "grand_total": 1,
                                "checked_status": 1, "edits": 1}).sort("agreement_month", 1).to_list(MAX_MONTHS + 10)


async def load(book, user, agreement_id):
    from transaction_queries import assert_site_access
    doc = await db.agreements.find_one({"company_id": user["company_id"], "id": agreement_id, "model": book.model}, PUBLIC)
    if not doc:
        raise HTTPException(404, "Agreement nahi mila")
    assert_site_access(user, doc["site_id"])
    rows = await months(user["company_id"], doc["id"])
    return {**doc, "amount_now": amount_now(doc, rows[-1]["agreement_month"] if rows else None),
            "months": rows, "months_total": money(sum(r.get("grand_total") or 0 for r in rows if r.get("checked_status") != "rejected"))}


async def listing(book, user, status=None, party_id=None):
    q = {"company_id": user["company_id"], "model": book.model}
    scope = ur.site_ids_of(user)
    if scope:
        q["site_id"] = {"$in": scope}
    if status in ("active", "closed"):
        q["status"] = status
    if party_id:
        q["party_id"] = party_id
    rows = await db.agreements.find(q, PUBLIC).sort("created_at", -1).to_list(1000)
    counts = {r["_id"]: r for r in await db.bills.aggregate([
        {"$match": {"company_id": user["company_id"], "agreement_id": {"$in": [r["id"] for r in rows]}}},
        {"$group": {"_id": "$agreement_id", "n": {"$sum": 1}, "last": {"$max": "$agreement_month"}}}]).to_list(None)} if rows else {}
    return [{**r, "amount_now": amount_now(r, counts.get(r["id"], {}).get("last")), "months_made": counts.get(r["id"], {}).get("n", 0),
             "last_month": counts.get(r["id"], {}).get("last")} for r in rows]


async def live(book, user, agreement_id):
    doc = await db.agreements.find_one({"company_id": user["company_id"], "id": agreement_id, "model": book.model}, PUBLIC)
    if not doc:
        raise HTTPException(404, "Agreement nahi mila")
    from transaction_queries import assert_site_access
    assert_site_access(user, doc["site_id"])
    return doc


async def edit_month(book, user, agreement_id, month, body):
    """Edit button: this month's amount changes with a reason; the month goes back to Checking."""
    can_bill(book, user, "edit")
    agreement = await live(book, user, agreement_id)
    reason = ur.reason_of(body.reason)
    cid = user["company_id"]
    before = await db.bills.find_one({"company_id": cid, "agreement_id": agreement["id"], "agreement_month": month}, PUBLIC)
    if not before:
        raise HTTPException(404, "Is mahine ka 'dena hai' abhi bana nahi")
    amount = money_in(body.amount)
    if amount == before["subtotal"] and before.get("checked_status") != "rejected":
        raise HTTPException(409, "Kuch badla nahi hai")
    line = before["line_items"][0]
    part = amounts(amount, float(before.get("gst_percent") or 0), line["item_name"], line["unit"], line.get("description"))
    return await rewrite_bill(user, before, part, reason)


async def rewrite_bill(user, before, change, reason):
    """Edit of a bill that is its own source: back to Checking, the change kept in edits[] and the audit; never below what is paid."""
    cid = user["company_id"]
    paid = (await allocated_by_bill(cid, [before["id"]])).get(before["id"], 0)
    if paid and (paid > change.get("grand_total", before["grand_total"]) or change.get("party_id", before["party_id"]) != before["party_id"]
                 or change.get("site_id", before["site_id"]) != before["site_id"]):
        raise HTTPException(409, f"Is bill par {paid} ki payment judi hai; rakam usse kam ya party / site badal nahi sakti")
    now = stamp()
    change = {**change, "checked_status": "unchecked", "updated_at": now, "updated_by": user["id"]}
    edit = {"at": now, "by": user["id"], "by_name": user.get("name", ""), "reason": reason, "from": before["subtotal"], "to": change.get("subtotal", before["subtotal"]),
            "was_status": before.get("checked_status") or "unchecked"}
    await db.bills.update_one({"company_id": cid, "id": before["id"]}, {"$set": change, "$unset": UNCHECK, "$push": {"edits": edit}})
    after = {**before, **change, "edits": [*(before.get("edits") or []), edit]}
    await create_audit_log(cid, "bill", before["id"], "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    await on_source_change(cid, "bills", before, after)
    return serialize_doc(after)


async def change_rate(book, user, agreement_id, body):
    """New amount (and GST) from a later month on; months already made keep theirs (they change only by Edit)."""
    can_bill(book, user, "edit")
    agreement = await live(book, user, agreement_id)
    if agreement["status"] != "active":
        raise HTTPException(409, "Band agreement ki rakam nahi badalti")
    if not MONTH.fullmatch(body.from_month or ""):
        raise HTTPException(400, "Kis mahine se: YYYY-MM")
    made = [r["agreement_month"] for r in await months(user["company_id"], agreement["id"])]
    first = next_month(made[-1]) if made else month_of(agreement["start_date"])
    if body.from_month < first:
        raise HTTPException(409, f"{body.from_month} ka mahina ban chuka hai; uski rakam 'Edit' se badliye. Nayi rakam {first} ya baad se lagegi")
    amount, gst = money_in(body.amount), gst_in(body.gst_percent)
    current = rate_for(agreement, body.from_month)
    if current["amount"] == amount and current["gst_percent"] == gst:
        raise HTTPException(409, f"{body.from_month} se yahi rakam pehle se hai")
    now = stamp()
    rate = {"from_month": body.from_month, "amount": amount, "gst_percent": gst, "at": now,
            "by": user["id"], "by_name": user.get("name", ""), "reason": ur.reason_of(body.reason)}
    rates = sorted([*agreement["rates"], rate], key=lambda r: (r["from_month"], r["at"]))      # history kept; the latest row of a month wins
    await db.agreements.update_one({"company_id": user["company_id"], "id": agreement["id"]}, {"$set": {"rates": rates, "updated_at": now}})
    await create_audit_log(user["company_id"], "agreements", agreement["id"], "rate_change", user["id"], user.get("name", ""),
                           before_data=agreement, after_data={**agreement, "rates": rates})
    await catch_up({**agreement, "rates": rates})
    return await load(book, user, agreement["id"])


async def close(book, user, agreement_id, body):
    can_bill(book, user, "edit")
    agreement = await live(book, user, agreement_id)
    if agreement["status"] != "active":
        raise HTTPException(409, "Agreement pehle se band hai")
    end = valid_end(body.end_date, agreement["start_date"])
    if not end:
        raise HTTPException(400, "Band ki tareekh likhiye")
    last = await db.bills.find_one({"company_id": user["company_id"], "agreement_id": agreement["id"]}, {"_id": 0, "bill_date": 1, "bill_no": 1},
                                   sort=[("agreement_month", -1)])
    if last and end < last["bill_date"]:
        raise HTTPException(409, f"{last['bill_no']} ({last['bill_date']}) ka mahina ban chuka hai; band ki tareekh usse pehle nahi. Galat mahina ho to Checking me Reject kariye")
    reason = ur.reason_of(body.reason)
    now = stamp()
    change = {"status": "closed", "end_date": end, "closed_at": now, "closed_by": user["id"], "closed_by_name": user.get("name", ""),
              "close_reason": reason, "updated_at": now}
    await db.agreements.update_one({"company_id": user["company_id"], "id": agreement["id"], "status": "active"}, {"$set": change})
    await create_audit_log(user["company_id"], "agreements", agreement["id"], "close", user["id"], user.get("name", ""),
                           before_data=agreement, after_data={**agreement, **change})
    await catch_up({**agreement, **change})
    return await load(book, user, agreement["id"])


async def run_night(run_id=None):
    """Nightly catch-up for every active agreement, and a closed one whose end date can still bring a month."""
    from datetime import timedelta
    made, since = 0, (date.fromisoformat(today()) - timedelta(days=40)).isoformat()
    async for agreement in db.agreements.find({"$or": [{"status": "active"}, {"status": "closed", "end_date": {"$gte": since}}]}, PUBLIC):
        try:
            made += await catch_up(agreement)
        except Exception:      # one company's lock or bad row never stops the rest
            import logging
            logging.getLogger(__name__).exception("AGREEMENT_MONTH_FAILED agreement=%s run=%s", agreement.get("id"), run_id)
    return made


async def ensure_indexes():
    await db.agreements.create_index([("company_id", 1), ("id", 1)], unique=True, name="agreement_id")
    await db.agreements.create_index([("company_id", 1), ("model", 1), ("status", 1)], name="agreement_model_status")
    await db.bills.create_index([("company_id", 1), ("agreement_id", 1), ("agreement_month", 1)], unique=True, name="agreement_month_once",
                                partialFilterExpression={"agreement_id": {"$exists": True}})


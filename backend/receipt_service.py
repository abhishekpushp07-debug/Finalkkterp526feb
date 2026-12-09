"""Append-only receipt deductions, cash settlements and dated contra sources."""
from datetime import datetime, timezone
from decimal import Decimal
import uuid
from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from rejected_rule import counting
from transaction_queries import assert_site_access
from material_movements import valid_site
from materialized_changes import on_source_change
from profit_rules import govt_income, govt_cost, held_time_extension

COMPONENTS = ("tds", "gst", "retention", "other")
def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"))


async def active_bank(cid, bank_id, amount):
    if not amount and not bank_id:
        return
    if not bank_id or not await db.bank_accounts.find_one({"company_id": cid, "id": bank_id, "status": "active"}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Select an active company bank account")


async def receipt_record(receipt_id, user):
    source = await db.govt_receipts.find_one({"company_id": user["company_id"], "id": receipt_id}, {"_id": 0})
    if not source:
        from opening_contracts import opening_receipt
        opening = await db.opening_balances.find_one({"company_id": user["company_id"], "id": receipt_id,
            "kind": "government", "status": "posted"}, {"_id": 0})
        if opening:
            from opening_rejects import refuse_rejected
            refuse_rejected(opening)
            source = opening_receipt(opening)
    if not source:
        raise HTTPException(404, "Receipt not found")
    assert_site_access(user, source["site_id"])
    if source.get("receipt_contract_version") != 2 or source.get("record_type") != "original":
        raise HTTPException(409, "Use a version2 original receipt; historical classifications need reviewed reconciliation")
    return source


async def events_for(source):
    rows = await db.govt_receipt_events.find(counting({"company_id": source["company_id"], "receipt_id": source["id"]}), {"_id": 0}).sort([("date", 1), ("created_at", 1), ("id", 1)]).limit(1001).to_list(1001)
    if len(rows) > 1000:
        raise HTTPException(409, "Receipt history exceeds review batch; no partial position returned")
    return rows


def receivable(source, component):
    # Owner rule: a receipt's TDS / GST / Other is kharcha (refund = income when it comes); only an opening b/f balance stays recoverable.
    # A held Time Extension (owner 9 Dec) is recoverable like retention.
    return component in ("retention", "time_extension") or (bool(source.get("source_opening_balance_id")) and source.get(f"{component}_treatment") == "recoverable")


def calculate_receipt(source, events, as_of):
    """Pending = deducted − settled per component. Revenue / expense follow the owner rule (profit_rules), whatever the old classification."""
    active = source["receipt_date"] <= as_of
    pending = {k: money(source[f"{k}_deduction"]) if active else Decimal(0) for k in COMPONENTS}
    held = money(source.get("time_extension_held") or 0) if active else Decimal(0)   # part of Other, tracked on its own
    pending["other"] -= held
    pending["time_extension"] = held
    cash = money(source["net_amount"]) if active else Decimal(0)
    revenue = money(govt_income(source)) if active else Decimal(0)
    expense = money(govt_cost(source)) if active else Decimal(0)
    included, cancelled = [], False
    for e in events:
        if e["date"] > as_of:
            continue
        included.append(e)
        cash += money(e["cash_amount"])
        if e["kind"] in ("collection", "collection_reversal") and not e.get("earned_before"):
            revenue += money(e["amount"])
        if e.get("component"):
            pending[e["component"]] -= money(e["amount"])
        if e["kind"] == "receipt_reversal":
            revenue -= money(govt_income(source))
            expense -= money(govt_cost(source))
            pending = {k: Decimal(0) for k in pending}
            cancelled = True
        if any(v < 0 for v in pending.values()):
            raise HTTPException(409, "Deduction source timeline is over-settled")
    balances = {k: float(v) if receivable(source, k) else 0.0 for k, v in pending.items()}
    refund_pending = {k: 0.0 if receivable(source, k) else float(v) for k, v in pending.items()}
    return {"receipt_id": source["id"], "as_of": as_of, "balances": balances, "refund_pending": refund_pending,
        "cash_received": float(cash), "revenue_recognized": float(revenue), "expense_recognized": float(expense),
        "status": "not_yet_effective" if not active else "reversed" if cancelled else "open" if any(pending.values()) else "settled", "events": included}


async def create_receipt(req, user):
    site = await valid_site(user, req.site_id)
    await active_bank(user["company_id"], req.bank_account_id, req.net_amount)
    reference = (req.cheque_no or "").strip()
    if reference and await db.govt_receipts.find_one({"company_id": user["company_id"], "bank_account_id": req.bank_account_id,
        "cheque_no": reference, "receipt_contract_version": 2, "record_type": "original"}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This bank reference already has a receipt")
    now = datetime.now(timezone.utc).isoformat()
    values = {**req.model_dump(), "time_extension_held": held_time_extension(req.model_dump())}
    doc = {**values, "id": str(uuid.uuid4()), "company_id": user["company_id"], "project_id": site.get("project_id"),
        "receipt_no": await get_next_number(user["company_id"], "receipt", "REC"), "receipt_contract_version": 2, "record_type": "original", "revision": 1,
        "cheque_no": reference, "recognized_revenue": govt_income(values), "deduction_expense": govt_cost(values), "pending_amount": float(money(req.expected_amount or req.gross_amount) - money(req.gross_amount)),
        "attachments": [], "checked_status": "unchecked", "created_by": user["id"], "created_at": now, "updated_at": now}
    await db.govt_receipts.insert_one(dict(doc))
    await create_audit_log(user["company_id"], "govt_receipt", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    await on_source_change(user["company_id"], "govt_receipts", None, doc)
    return {"message": "Receipt created with explicit deduction classifications", "receipt": doc}


UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


async def set_ra_bill_gst(receipt_id, value, user, entry=None):
    """1M.1 the GST inside an RA bill is information for the GST Return Sheet: history keeps it, Checking and every number stay as they are."""
    cid = user["company_id"]
    before = await db.govt_receipts.find_one({"company_id": cid, "id": receipt_id, "receipt_contract_version": 2, "record_type": "original"}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Receipt not found")
    assert_site_access(user, before["site_id"])
    if value is not None and value > (before.get("gross_amount") or 0):
        raise HTTPException(400, "RA bill ka GST gross se zyada nahi ho sakta")
    now = datetime.now(timezone.utc).isoformat()  # noqa: UP017
    gst = {"ra_bill_gst": value, **(entry or {})}
    await db.govt_receipts.update_one({"company_id": cid, "id": receipt_id}, {"$set": {**gst, "updated_at": now}})
    after = {**before, **gst, "updated_at": now}
    await on_source_change(cid, "govt_receipts", before, after)
    await create_audit_log(cid, "govt_receipt", receipt_id, "ra_bill_gst", user["id"], user.get("name", ""), {k: before.get(k) for k in gst}, gst)
    return {"message": "RA bill ka GST save hua (sirf GST sheet ke liye; Checking wahi)", "receipt": after}


GST_INFO = ("ra_bill_gst", "ra_gst_mode", "ra_gst_rate")


async def update_receipt(receipt_id, req, user):
    """Edit of an original receipt (owner 2026-12: Edit everywhere). Once a settlement or reversal sits on it, those come off first."""
    from corrections import correction_reason
    cid = user["company_id"]
    before = await db.govt_receipts.find_one({"company_id": cid, "id": receipt_id}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Receipt not found")
    assert_site_access(user, before["site_id"])
    if before.get("receipt_contract_version") != 2 or before.get("record_type") != "original":
        raise HTTPException(409, "Only an original receipt is edited; a settlement or reversal entry is corrected by reversing it")
    values = req.model_dump(exclude={"correction_reason"})
    values["time_extension_held"] = held_time_extension(values)
    same = lambda a, b: a == b or (a in (None, "", 0) and b in (None, "", 0))
    old = {**before, "time_extension_basis": before.get("time_extension_basis") or "penalty"}   # an older receipt = penalty
    if all(same(old.get(k), v) for k, v in values.items() if k not in GST_INFO):   # only the RA bill GST box: a small change, stays checked
        return await set_ra_bill_gst(receipt_id, req.ra_bill_gst, user, {"ra_gst_mode": req.ra_gst_mode, "ra_gst_rate": req.ra_gst_rate})
    if await db.govt_receipt_events.find_one({"company_id": cid, "receipt_id": receipt_id}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Is receipt par settlement / reversal entry hai. Pehle use reverse kariye, phir receipt Edit hogi.")
    reason = correction_reason(before, req)
    site = await valid_site(user, req.site_id)
    await active_bank(cid, req.bank_account_id, req.net_amount)
    reference = (req.cheque_no or "").strip()
    if reference and await db.govt_receipts.find_one({"company_id": cid, "bank_account_id": req.bank_account_id, "cheque_no": reference,
            "receipt_contract_version": 2, "record_type": "original", "id": {"$ne": receipt_id}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This bank reference already has a receipt")
    now = datetime.now(timezone.utc).isoformat()
    update = {**values, "project_id": site.get("project_id"), "cheque_no": reference, "recognized_revenue": govt_income(values),
        "deduction_expense": govt_cost(values), "pending_amount": float(money(req.expected_amount or req.gross_amount) - money(req.gross_amount)),
        "correction_reason": reason, "checked_status": "unchecked", "revision": int(before.get("revision") or 1) + 1,
        "updated_by": user["id"], "updated_at": now}
    await db.govt_receipts.update_one({"company_id": cid, "id": receipt_id}, {"$set": update, "$unset": UNCHECK})
    after = {**{k: v for k, v in before.items() if k not in UNCHECK}, **update}
    await on_source_change(cid, "govt_receipts", before, after)
    await create_audit_log(cid, "govt_receipt", receipt_id, "update", user["id"], user.get("name", ""), before, after)
    return {"message": "Receipt updated; it goes back to Checking", "receipt": after}


async def mutable_source(receipt_id, req, user):
    source = await receipt_record(receipt_id, user)
    if source.get("checked_status") != "checked":
        raise HTTPException(409, "Verify the original receipt before settling or correcting it")
    rows = await events_for(source)
    latest = max([source["receipt_date"], *[e["date"] for e in rows]])
    if req.date < latest:
        raise HTTPException(409, f"Date cannot be before {latest}: the last entry of this receipt is dated {latest}. Earlier history is never rewritten.")
    if any(e["kind"] == "receipt_reversal" for e in rows):
        raise HTTPException(409, "Original receipt already reversed")
    return source, rows


async def post_event(source, req, user, **values):
    cid, now = source["company_id"], datetime.now(timezone.utc).isoformat()
    event = {"id": str(uuid.uuid4()), "receipt_id": source["id"], "company_id": cid, "site_id": source["site_id"],
        "date": req.date, "reason": req.reason, "reference": req.reference, "created_by": user["id"], "created_at": now, **values}
    mirror = {"id": str(uuid.uuid4()), "company_id": cid, "receipt_no": await get_next_number(cid, "receipt", "REC"),
        "receipt_date": req.date, "site_id": source["site_id"], "project_id": source.get("project_id"), "ra_bill_no": source.get("ra_bill_no"),
        "source_receipt_id": source["id"], "source_event_id": event["id"], "receipt_contract_version": 2, "record_type": event["kind"],
        "gross_amount": 0, **{f"{k}_deduction": 0 for k in COMPONENTS}, "net_amount": event["cash_amount"],
        "recognized_revenue": event["revenue_amount"], "deduction_expense": event["expense_amount"], "pending_amount": 0,
        "bank_account_id": event.get("bank_account_id"), "cheque_no": req.reference, "payment_mode": "neft", "remarks": req.reason,
        "checked_status": "unchecked", "attachments": [], "created_by": user["id"], "created_at": now, "updated_at": now,
        **({"earned_before": True} if event.get("earned_before") else {})}
    if event["kind"] == "receipt_reversal":
        for field in ("gross_amount", *[f"{k}_deduction" for k in COMPONENTS]):
            mirror[field] = -source[field]
        if source.get("time_extension_held"):   # the cancelled receipt's held Time Extension comes off income and kharcha the same way
            mirror["time_extension_held"] = -source["time_extension_held"]
    event["mirror_receipt_id"] = mirror["id"]
    await db.govt_receipt_events.insert_one(dict(event))
    await db.govt_receipts.insert_one(dict(mirror))
    collection = db.opening_balances if source.get("source_opening_balance_id") else db.govt_receipts
    await collection.update_one({"company_id": cid, "id": source["id"]}, {"$inc": {"revision": 1}, "$set": {"updated_at": now}})
    await on_source_change(cid, "govt_receipts", None, mirror)
    await create_audit_log(cid, "govt_receipt", source["id"], event["kind"], user["id"], user.get("name", ""), after_data=event)
    return {"message": "Source-linked receipt event recorded", "event": event}


def other_parts(source):
    """Plan 10 Dec: the parts inside a receipt's 'Other' deduction (cess / royalty / penalty / the rest), rupees, only those present."""
    from profit_rules import held_rule
    held = source.get("time_extension_basis") == "held" and held_rule()   # a held Time Extension is its own deduction, not 'Other'
    cents = lambda field: round(float(source.get(field) or 0) * 100)  # noqa: E731
    named = {"labour_cess": cents("labour_cess"), "royalty": cents("seigniorage_fee"), "penalty": 0 if held else cents("time_extension_charge")}
    rest = cents("other_deduction") - sum(named.values()) - (cents("time_extension_charge") if held else 0)
    return {k: v / 100 for k, v in {**named, "other": rest}.items() if v > 0}


def other_part_of(source, req, events=()):
    """Money back on 'Other': the part that came back. Asked only when 'Other' has more than one part; a single part is taken by itself.
    R-BUG-194: a part can come back only up to what was cut for it, less what of it already came back (a reversed refund counts as not back)."""
    if req.component != "other" or req.kind != "collection":
        return {}
    parts = other_parts(source)
    undone = {e.get("reverses_event_id") for e in events if e.get("reverses_event_id")}
    for e in events:
        if e.get("kind") == "collection" and e.get("component") == "other" and e.get("other_part") in parts and e["id"] not in undone:
            parts[e["other_part"]] = round(parts[e["other_part"]] - float(e.get("amount") or 0), 2)
    if req.other_part and req.other_part not in parts:
        raise HTTPException(400, "Ye hissa is receipt ki 'Other' katauti me nahi hai")
    if not req.other_part and len(parts) > 1:
        raise HTTPException(400, "Kaunsa hissa wapas aaya chuniye (royalty / cess / penalty / baaki)")
    part = req.other_part or next(iter(parts), None)
    if part and round(float(req.amount) * 100) > round(parts[part] * 100):
        raise HTTPException(409, "Rakam us hisse se zyada hai jo is receipt me kata tha")
    return {"other_part": part} if part else {}


async def settle_receipt(receipt_id, req, user):
    source, events = await mutable_source(receipt_id, req, user)
    position = calculate_receipt(source, events, req.date)
    if money(req.amount) > money(position["balances"][req.component] + position["refund_pending"][req.component]):
        raise HTTPException(409, "Amount exceeds what is still pending for this deduction")
    part = other_part_of(source, req, events)
    if any(e["reference"] == req.reference for e in events):
        raise HTTPException(409, "This settlement reference is already recorded")
    cash = req.amount if req.kind == "collection" else 0
    await active_bank(user["company_id"], req.bank_account_id, cash)
    # Owner rule: money that comes back (retention / refund) is income that day; an IT adjustment / write-off changes no profit.
    # 1K.2: an opening retention marked "Already earned" was income before; its money comes to the bank, income is not added again.
    earned = bool(source.get("source_opening_balance_id")) and source.get("retention_basis") == "earned" and req.component == "retention"
    return await post_event(source, req, user, kind=req.kind, component=req.component, amount=req.amount,
        cash_amount=cash, bank_account_id=req.bank_account_id if cash else None,
        revenue_amount=req.amount if req.kind == "collection" and not earned else 0, expense_amount=0, **({"earned_before": True} if earned else {}), **part)


async def reverse_event(receipt_id, event_id, req, user):
    source, events = await mutable_source(receipt_id, req, user)
    original = next((e for e in events if e["id"] == event_id), None)
    if not original or original["kind"] not in ("collection", "writeoff") or any(e.get("reverses_event_id") == event_id for e in events):
        raise HTTPException(409, "Select an original settlement that has not already been reversed")
    return await post_event(source, req, user, kind=f"{original['kind']}_reversal", component=original["component"], amount=-original["amount"],
        cash_amount=-original["cash_amount"], revenue_amount=-original["revenue_amount"], expense_amount=-original["expense_amount"],
        bank_account_id=original.get("bank_account_id"), reverses_event_id=event_id, **({"earned_before": True} if original.get("earned_before") else {}),
        **({"other_part": original["other_part"]} if original.get("other_part") else {}))   # R-BUG-195: the reversal hits the same Tally ledger


async def reverse_receipt(receipt_id, req, user):
    source, events = await mutable_source(receipt_id, req, user)
    if source.get("source_opening_balance_id"):
        raise HTTPException(409, "Opening positions are immutable; reverse individual settlement events instead")
    reversed_ids = {e.get("reverses_event_id") for e in events}
    if any(e["kind"] in ("collection", "writeoff") and e["id"] not in reversed_ids for e in events):
        raise HTTPException(409, "Reverse active settlements before reversing the original receipt")
    return await post_event(source, req, user, kind="receipt_reversal", component=None, amount=0,
        cash_amount=-source["net_amount"], revenue_amount=-govt_income(source), expense_amount=-govt_cost(source), bank_account_id=source.get("bank_account_id"))
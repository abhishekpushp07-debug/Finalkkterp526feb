"""Edit of a Stock entry of its own (owner 2026-12: "Har ek mein Edit button jodo"): a consumption / issue or a stock adjustment.
Same materials and stages; the quantity of each line, the date and the remarks change (an addition can change its rate too).
The old movement leaves site stock at its own recorded value (unless a final Reject already took it out), the new one is costed and
posted like a new entry, Work Programme material use follows, and the entry goes back to Checking.
A bill / challan / transfer / opening row, a vehicle fuel issue and an issue with a return are corrected where they came from."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from ledger_periods import validate_period
from rejected_rule import REJECTED, counting
from supplier_settlement import money

EDITABLE = ("consumption", "issue", "adjustment_plus", "adjustment_minus")
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


class StockLineEdit(BaseModel):
    quantity: float = Field(gt=0, allow_inf_nan=False)
    rate: Optional[float] = Field(None, ge=0, allow_inf_nan=False)


class StockEntryEdit(BaseModel):
    txn_date: str
    lines: list[StockLineEdit] = Field(min_length=1, max_length=100)
    remarks: Optional[str] = Field(None, max_length=1000)
    issued_to: Optional[str] = Field(None, max_length=200)
    work_description: Optional[str] = Field(None, max_length=1000)
    correction_reason: str = Field(default="", max_length=500)


def blocked(entry):
    if entry.get("source_bill_id") or entry.get("source_challan_id") or entry.get("source_opening_balance_id"):
        return "Bill / challan / opening ka stock wahin se theek hota hai (us entry ko Edit kariye)."
    if entry.get("transfer_id"):
        return "Site transfer ka stock uski transfer journey se theek hota hai."
    if entry.get("source_stock_count_id"):
        return "Stock count ka farq uske stock count se theek hota hai (Stock Count kholkar Edit kariye)."
    if entry.get("usage_type") == "vehicle_fuel":
        return "Vehicle fuel issue ko Return karke nayi entry kariye (meter reading saath judi hai)."
    if entry.get("txn_type") not in EDITABLE:
        return "Is stock entry ko Edit nahi kiya jaata; ise Reject karke nayi entry banaiye."
    return ""


async def edit_stock_entry(entry_id, req, user):
    cid = user["company_id"]
    entry = await db.stock_transactions.find_one({"company_id": cid, "id": entry_id}, {"_id": 0})
    if not entry:
        raise HTTPException(404, "Stock entry not found")
    from material_movements import valid_site
    await valid_site(user, entry["site_id"])
    if entry.get("txn_type", "").startswith("adjustment"):
        from financial_access import check
        check(user, "challan_check")   # same right that records a stock adjustment
    why = blocked(entry)
    if why:
        raise HTTPException(409, why)
    if entry["txn_type"] in ("consumption", "issue") and await db.stock_transactions.find_one(
            counting({"company_id": cid, "source_consumption_id": entry_id}), {"_id": 0, "id": 1}):
        raise HTTPException(409, "Is issue ki wapsi (return) entry hai; pehle woh return theek kariye.")
    if len(req.lines) != len(entry.get("items") or []):
        raise HTTPException(400, "Send one line for each material of the entry (materials stay the same)")
    reason = req.correction_reason.strip()
    if entry.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    validate_period(None, req.txn_date)
    from stock_rejects import follow_entry, used_at
    from material_movements import carrying_lines, move_lines
    from material_usage import post_material_use
    adding = entry["txn_type"] == "adjustment_plus"
    if entry.get("checked_status") != REJECTED:
        if adding:   # this addition must still be in stock from its date on, or its material was already used
            shrink = {**entry, "txn_date": min(entry["txn_date"], req.txn_date), "items": [
                {**old, "quantity": round(float(old["quantity"]) - (new.quantity if req.txn_date <= entry["txn_date"] else 0), 4)}
                for old, new in zip(entry["items"], req.lines)]}
            shrink["items"] = [line for line in shrink["items"] if line["quantity"] > 0]
            use = shrink["items"] and await used_at(cid, shrink)
            if use:
                raise HTTPException(409, f"Is stock entry ka maal aage use ho chuka hai ({use}); pehle us maal ki entry theek kariye.")
        await follow_entry(user, entry, REJECTED)     # the old movement leaves stock at its own value
    if adding:
        lines = []
        for old, new in zip(entry["items"], req.lines):
            if round(new.quantity, 4) != new.quantity:
                raise HTTPException(400, "Material quantity must use at most 4 decimal places")
            rate = float(old.get("rate", 0) if new.rate is None else new.rate)
            lines.append({**old, "quantity": new.quantity, "rate": rate, "amount": money(new.quantity * rate)})
        await move_lines(user, entry["site_id"], lines, 1)
    else:
        stage = "stock_wp_stage_id" if entry["txn_type"] in ("consumption", "issue") else "wp_stage_id"
        wanted = [{"item_id": old.get("item_id"), "item_name": old.get("item_name"), "unit": old.get("unit"), "quantity": new.quantity,
                   "wp_stage_id": old.get(stage, old.get("wp_stage_id"))} for old, new in zip(entry["items"], req.lines)]
        costed = await carrying_lines(user, entry["site_id"], wanted)
        await move_lines(user, entry["site_id"], costed, -1)
        lines = [{**old, **line, "stock_wp_stage_id": line.get("wp_stage_id"), "wp_stage_id": old.get("wp_stage_id")}
                 if stage == "stock_wp_stage_id" else {**old, **line} for old, line in zip(entry["items"], costed)]
        if entry["txn_type"] in ("consumption", "issue"):
            await post_material_use(cid, entry["site_id"], lines, 1)
    now = datetime.now(timezone.utc).isoformat()
    update = {"items": lines, "txn_date": req.txn_date, "total_amount": money(sum(line.get("amount", 0) for line in lines)),
              "checked_status": "unchecked", "correction_reason": reason or None, "revision": int(entry.get("revision") or 1) + 1,
              "updated_by": user["id"], "updated_at": now,
              **{k: getattr(req, k) for k in ("remarks", "issued_to", "work_description") if getattr(req, k) is not None}}
    await db.stock_transactions.update_one({"company_id": cid, "id": entry_id}, {"$set": update, "$unset": UNCHECK})
    after = {**{k: v for k, v in entry.items() if k not in UNCHECK}, **update}
    await create_audit_log(cid, "stock_entry", entry_id, "update", user["id"], user.get("name", ""), entry, after)
    return {"message": "Stock entry updated; it goes back to Checking", "entry": after}

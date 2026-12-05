"""Salary TDS deposit: ticked slip lines, each in full, paid to the Govt from a bank account. Goes to Checking.
A wrong deposit is cancelled whole by its own minus entry (Owner / Super Admin). Never a cost: the salary cost is the slip's Gross."""
import uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

import salary_tds
from deps import create_audit_log, db, get_next_number
from ledger_periods import validate_period
from payment_sources import payment_bank
from supplier_settlement import money

DEPOSIT_RIGHT, SALARY_RIGHT = "operations.supplier_settlements.create", "finance.salary.view"
# A save runs alone in its company and is undone whole if it fails (business_commands), so a line cannot be deposited twice.
# The unique indexes (transaction_indexes.py: one live deposit per slip line, one live reference per bank) are a second lock.


class DepositRequest(BaseModel):
    slip_ids: list[str] = Field(min_length=1, max_length=500)
    deposit_date: str
    bank_account_id: str = Field(min_length=1)
    reference: str = Field(min_length=3, max_length=150)
    remarks: str = Field(default="", max_length=500)


class EditRequest(BaseModel):
    deposit_date: str
    bank_account_id: str = Field(min_length=1)
    reference: str = Field(min_length=3, max_length=150)
    remarks: str = Field(default="", max_length=500)
    correction_reason: str = Field(default="", max_length=500)


UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


class CancelRequest(BaseModel):
    cancel_date: str
    reason: str = Field(min_length=5, max_length=500)


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def boss(user):
    return bool(user.get("is_owner") or user.get("is_super_admin"))


def can_deposit(user):
    keys = user.get("permission_keys") or []
    return bool(user.get("is_super_admin") or (DEPOSIT_RIGHT in keys and SALARY_RIGHT in keys))


def need_deposit(user):
    if not can_deposit(user):
        raise HTTPException(403, "Salary TDS is deposited by someone who can deposit Individual TDS and can see Salary")


def dated(value, label):
    validate_period(None, value)
    if not value or value > today():
        raise HTTPException(400, f"{label} cannot be after today")
    return value


def staff_words(lines):
    names = list(dict.fromkeys(x.get("staff_name") or "Staff" for x in lines))
    return ", ".join(names[:3]) + (f" +{len(names) - 3} more" if len(names) > 3 else "")


async def pending(user, month=None):
    """The deposit box: every slip whose Salary TDS is still to deposit today, and why a line cannot be ticked yet."""
    if month and not salary_tds.MONTH.match(month):
        raise HTTPException(400, "month must look like 2026-11")
    lines, _ = await salary_tds.positions(user, today())
    due = [x for x in lines if x["due"] > 0]
    site_ids = list({x["site_id"] for x in due if x["site_id"]})
    sites = {s["id"]: s.get("name") or "" async for s in db.sites.find({"company_id": user["company_id"], "id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1})} if site_ids else {}
    rows = [{"slip_id": x["id"], "month": x["month"], "month_label": salary_tds.month_label(x["month"]), "cut_on": x["date"], "staff_name": x["staff_name"],
             "designation": x["designation"], "site": sites.get(x["site_id"], ""), "amount": x["due"],
             "blocked": "" if x["checked"] and x["due"] == x["tds"] else "Slip is waiting in Checking" if not x["checked"] else "Partly deposited"}
            for x in due if not month or x["month"] == month]
    rows.sort(key=lambda r: (bool(r["blocked"]), r["month"], r["staff_name"].lower()))  # what can be ticked comes first
    return {"today": today(), "months": [{"month": m, "label": salary_tds.month_label(m)} for m in sorted({x["month"] for x in due}, reverse=True)],
            "lines": rows, "total": money(sum(r["amount"] for r in rows)), "can_deposit": can_deposit(user), "can_cancel": boss(user)}


async def live_deposit(cid, slip_id):
    """The deposit that holds this slip's Salary TDS line now (None when it is still to deposit)."""
    return await db.salary_tds_deposits.find_one({"company_id": cid, "active": True, "lines.slip_id": slip_id}, {"_id": 0, "id": 1, "deposit_no": 1})


async def record_deposit(user, req):
    need_deposit(user)
    cid, when = user["company_id"], dated(req.deposit_date, "Deposit date")
    reference = " ".join(req.reference.split())
    if len(reference) < 3:
        raise HTTPException(400, "Enter the challan reference (at least 3 letters)")
    bank_id = await payment_bank(user, False, req.bank_account_id)
    ids = list(dict.fromkeys(req.slip_ids))
    known = {x["id"]: x for x in (await salary_tds.positions(user, today()))[0]}
    picked = []
    for slip_id in ids:
        x = known.get(slip_id)
        if not x:
            raise HTTPException(404, "A ticked slip was not found, or it has no Salary TDS to deposit")
        who = f"{x['staff_name']} ({salary_tds.month_label(x['month'])})"
        if x["deposited"] or x["due"] != x["tds"]:
            raise HTTPException(409, f"Salary TDS of {who} is already deposited")
        if not x["checked"]:
            raise HTTPException(409, f"The slip of {who} is waiting in Checking. Get it checked, then deposit its Salary TDS")
        if when < x["date"]:
            raise HTTPException(400, f"Deposit date cannot be before the last day of the salary month of {who}")
        picked.append(x)
    if await db.salary_tds_deposits.find_one({"company_id": cid, "bank_account_id": bank_id, "reference": reference, "active": True}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This reference is already used for a Salary TDS deposit from this bank account")
    deposit_id, now = str(uuid.uuid4()), datetime.now(timezone.utc).isoformat()
    bank = await db.bank_accounts.find_one({"company_id": cid, "id": bank_id}, {"_id": 0, "bank_name": 1, "account_no": 1}) or {}
    lines = [{"slip_id": x["id"], "staff_id": x["staff_id"], "staff_name": x["staff_name"], "party_id": x["party_id"], "month": x["month"],
              "site_id": x["site_id"], "amount": x["tds"]} for x in picked]
    row = {"id": deposit_id, "company_id": cid, "event_type": "deposit", "deposit_no": await get_next_number(cid, "salary_tds_deposit", "STD"),
           "deposit_date": when, "bank_account_id": bank_id, "bank_name": " ".join(t for t in (bank.get("bank_name"), (bank.get("account_no") or "")[-4:]) if t),
           "reference": reference, "remarks": req.remarks.strip(), "amount": money(sum(x["amount"] for x in lines)), "lines": lines,
           "site_ids": sorted({x["site_id"] for x in lines}, key=str), "staff_count": len(lines), "staff_summary": staff_words(lines),
           "months": ", ".join(salary_tds.month_label(m) for m in sorted({x["month"] for x in lines})), "active": True, "checked_status": "unchecked",
           "created_by": user["id"], "created_by_name": user.get("name") or "", "created_at": now}
    try:
        await db.salary_tds_deposits.insert_one(dict(row))
    except DuplicateKeyError:
        raise HTTPException(409, "One of these lines, or this reference from this bank account, is already in a Salary TDS deposit. Open the list again") from None
    await create_audit_log(cid, "salary_tds_deposit", deposit_id, "create", user["id"], user.get("name") or "", after_data=row)
    return {"message": "Salary TDS deposit saved. It is in Checking.", "deposit": row}


async def edit_deposit(user, deposit_id, req):
    """Edit (owner 2026-12: Edit everywhere): date, bank, challan reference, remarks. The ticked lines stay; a wrong line is fixed by
    Cancel deposit + a new deposit. Goes back to Checking."""
    need_deposit(user)
    cid = user["company_id"]
    before = await db.salary_tds_deposits.find_one({"company_id": cid, "id": deposit_id, "is_deleted": {"$ne": True}}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Salary TDS deposit not found")
    rejected = before.get("checked_status") == "rejected"
    if rejected and before.get("reverses_deposit_id"):
        if not boss(user):
            raise HTTPException(403, "Only the Owner or a Super Admin can cancel a Salary TDS deposit")
        from salary_tds_rejects import resend_cancel
        return await resend_cancel(user, before, dated(req.deposit_date, "Cancel date"), (req.remarks or req.correction_reason).strip())
    revive = rejected and before.get("reject_withdrawn") and not before.get("active")
    if before.get("event_type") != "deposit" or not (before.get("active") or revive):
        raise HTTPException(409, "A cancelled deposit or a cancel entry is not edited")
    if revive:
        from salary_tds_rejects import free_to_hold
        await free_to_hold(cid, before, "Edit nahi ho saka", reference=False)
        known = {x["id"]: x for x in (await salary_tds.positions(user, today()))[0]}
        for line in before.get("lines") or []:
            x = known.get(line["slip_id"])
            if not x or not x["checked"] or x["due"] != x["tds"] or money(x["tds"]) != money(line["amount"]):
                raise HTTPException(409, f"Salary TDS of {line.get('staff_name') or 'a staff'} cannot be held again: its slip is not checked, "
                                         "changed, or its TDS is deposited elsewhere. Leave this deposit Rejected and make a new one")
    reason = req.correction_reason.strip()
    if before.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    when = dated(req.deposit_date, "Deposit date")
    last = max([salary_tds.month_end(line["month"]) for line in before.get("lines") or []] or [""])
    if when < last:
        raise HTTPException(400, f"Deposit date cannot be before {last}, the last day of a salary month in this deposit")
    reference = " ".join(req.reference.split())
    bank_id = await payment_bank(user, False, req.bank_account_id)
    if await db.salary_tds_deposits.find_one({"company_id": cid, "bank_account_id": bank_id, "reference": reference, "active": True,
                                              "id": {"$ne": deposit_id}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This reference is already used for a Salary TDS deposit from this bank account")
    bank = await db.bank_accounts.find_one({"company_id": cid, "id": bank_id}, {"_id": 0, "bank_name": 1, "account_no": 1}) or {}
    update = {"deposit_date": when, "bank_account_id": bank_id, "reference": reference, "remarks": req.remarks.strip(),
              "bank_name": " ".join(t for t in (bank.get("bank_name"), (bank.get("account_no") or "")[-4:]) if t),
              "checked_status": "unchecked", "correction_reason": reason or None, "revision": int(before.get("revision") or 1) + 1,
              "updated_by": user["id"], "updated_by_name": user.get("name") or "", "updated_at": datetime.now(timezone.utc).isoformat()}
    try:
        if revive:
            update["active"] = True
        held = await db.salary_tds_deposits.update_one({"company_id": cid, "id": deposit_id, "active": not revive},
                                                       {"$set": update, "$unset": {**UNCHECK, **({"reject_withdrawn": ""} if revive else {})}})
        if held.modified_count != 1:
            raise HTTPException(409, "This Salary TDS deposit changed meanwhile. Open the list again")
    except DuplicateKeyError:
        raise HTTPException(409, "This reference from this bank account is already in a Salary TDS deposit") from None
    after = {**{k: v for k, v in before.items() if k not in UNCHECK}, **update}
    await create_audit_log(cid, "salary_tds_deposit", deposit_id, "update", user["id"], user.get("name") or "", before_data=before, after_data=after)
    return {"message": "Salary TDS deposit updated. It is in Checking again.", "deposit": after}


async def cancel_deposit(user, deposit_id, req):
    if not boss(user):
        raise HTTPException(403, "Only the Owner or a Super Admin can cancel a Salary TDS deposit")
    cid = user["company_id"]
    before = await db.salary_tds_deposits.find_one({"company_id": cid, "id": deposit_id, "event_type": "deposit", "is_deleted": {"$ne": True}}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Salary TDS deposit not found")
    if before.get("cancelled_by_id"):
        raise HTTPException(409, "This Salary TDS deposit is already cancelled")
    from salary_tds_rejects import refuse_cancel
    await refuse_cancel(cid, before)
    when = dated(req.cancel_date, "Cancel date")
    if when < before["deposit_date"]:
        raise HTTPException(400, "Cancel date cannot be before the deposit date")
    cancel_id, now = str(uuid.uuid4()), datetime.now(timezone.utc).isoformat()
    mark = {"cancelled_by_id": cancel_id, "cancelled_on": when, "cancelled_at": now, "cancelled_by_name": user.get("name") or "", "active": False}
    held = await db.salary_tds_deposits.update_one({"company_id": cid, "id": deposit_id, "cancelled_by_id": None}, {"$set": mark})
    if held.modified_count != 1:
        raise HTTPException(409, "This Salary TDS deposit is already cancelled")
    row = {**{k: before.get(k) for k in ("company_id", "bank_account_id", "bank_name", "reference", "site_ids", "staff_count", "staff_summary", "months")},
           "id": cancel_id, "event_type": "cancel", "deposit_no": await get_next_number(cid, "salary_tds_deposit", "STD"), "deposit_date": when,
           "reverses_deposit_id": deposit_id, "reverses_deposit_no": before.get("deposit_no") or "", "reason": req.reason.strip(),
           "amount": money(-before["amount"]), "lines": [{**x, "amount": money(-x["amount"])} for x in before.get("lines") or []],
           "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user.get("name") or "", "created_at": now}
    await db.salary_tds_deposits.insert_one(dict(row))
    await create_audit_log(cid, "salary_tds_deposit", deposit_id, "cancel", user["id"], user.get("name") or "", before_data=before, after_data={**before, **mark})
    await create_audit_log(cid, "salary_tds_deposit", cancel_id, "create", user["id"], user.get("name") or "", after_data=row)
    return {"message": "Salary TDS deposit cancelled. The money is back in the bank and the lines are to deposit again.", "cancel": row}

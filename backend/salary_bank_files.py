"""Salary Phase 2 (plan 12 Dec, B2): bank salary files (Axis, SBI). Checked, unpaid slips of a month go into one file in that bank's standard
bulk-upload layout. A slip in an open file waits ("Bank file me — wait"): no second file, no hand payment, no edit or cancel, until the file is
marked paid (each row becomes the normal salary payment), failed or cancelled. The file never moves money by itself. Screens show only the last
4 digits of an account; the full number is only inside the downloaded file."""
import re
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from access_control.salary_scope import restricted_salary_sites, salary_scope
from deps import create_audit_log, db, get_next_number
from party_banks import PARTY_FIELDS, accounts_of
from supplier_settlement import money

BANKS = {"axis": {"name": "Axis Bank", "ifsc": "UTIB"}, "sbi": {"name": "State Bank of India", "ifsc": "SBIN"}}
MAX_ROWS = 100          # one file = one company save, like a Payroll Run batch
RTGS_FROM = 200000      # RTGS from Rs 2 lakh, NEFT below
WAITING, PAID, FAILED, CANCELLED = "waiting", "paid", "failed", "cancelled"


def masked(number) -> str:
    return f"••{str(number or '')[-4:]}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def held(cid: str, slip_ids: list) -> dict:
    """slip id -> file no of the open file it waits in."""
    if not slip_ids:
        return {}
    wanted, out = set(slip_ids), {}
    async for f in db.salary_bank_files.find({"company_id": cid, "status": "open", "rows": {"$elemMatch": {"slip_id": {"$in": list(wanted)}, "status": WAITING}}},
                                             {"_id": 0, "file_no": 1, "rows.slip_id": 1, "rows.status": 1}):
        out.update({r["slip_id"]: f["file_no"] for r in f["rows"] if r["status"] == WAITING and r["slip_id"] in wanted})
    return out


async def mark_waiting(cid: str, slips: list) -> list:
    """Read time: a slip in an open bank file shows "Bank file me — wait" (its file no)."""
    waits = await held(cid, [s["id"] for s in slips if s.get("id") and not s.get("cancelled")])
    for s in slips:
        if s.get("id") in waits:
            s["bank_file_wait"] = waits[s["id"]]
    return slips


async def assert_free(cid: str, slip_id: str) -> None:
    """Hand payment, Edit slip and Cancel slip wait while the slip is in an open bank file."""
    file_no = (await held(cid, [slip_id])).get(slip_id)
    if file_no:
        raise HTTPException(409, f"Yeh slip bank file {file_no} me hai — wait. File par 'Bank ne pay kiya', 'Fail' ya 'Cancel file' ke baad hi yeh hoga.")


def mode(bank: str, ifsc: str, amount: float) -> str:
    same = ifsc.startswith(BANKS[bank]["ifsc"])
    if bank == "axis":
        return "I" if same else "R" if amount >= RTGS_FROM else "N"
    return "SBI" if same else "RTGS" if amount >= RTGS_FROM else "NEFT"


def main_account(party: dict | None) -> dict | None:
    live = [a for a in accounts_of(party or {}) if a.get("active", True)]
    return next((a for a in live if a.get("is_main")), live[0] if live else None)


def _reason(slip: dict, account: dict | None, wait: str | None) -> str | None:
    if wait:
        return f"Bank file {wait} me — wait"
    if slip.get("haazri_changed"):
        return "Haazri badli — slip 'Make again' kijiye"
    if money(slip.get("net_salary") or 0) == 0:
        return "Net pay 0"
    if slip.get("checked_status") != "checked":
        return "Checking baaki hai"
    if not account or not account.get("account_no"):
        return "Staff ka bank account nahi (Parties Master me bhariye)"
    if not account.get("ifsc"):
        return "Staff ke account ka IFSC nahi"
    return None


async def _slips(user: dict, month: str) -> list:
    q = {"company_id": user["company_id"], "month": month, "cancelled": {"$ne": True}, "checked_status": {"$ne": "rejected"},
         "$or": [{"balance": {"$gt": 0}}, {"net_salary": 0}], **salary_scope(user)}
    from salary_haazri import mark_changed
    return await mark_changed(user["company_id"], await db.salary_slips.find(
        q, {"_id": 0, "id": 1, "staff_id": 1, "staff_name": 1, "month": 1, "net_salary": 1, "balance": 1, "checked_status": 1,
            "site_id": 1, "site_costs": 1, "haazri": 1, "cancelled": 1}).sort("staff_name", 1).to_list(2000))


async def _accounts(cid: str, slips: list) -> dict:
    staff = {s["id"]: s.get("masters_party_id") for s in await db.salary_staff.find(
        {"company_id": cid, "id": {"$in": list({s["staff_id"] for s in slips})}}, {"_id": 0, "id": 1, "masters_party_id": 1}).to_list(2000)}
    parties = {p["id"]: p for p in await db.parties.find({"company_id": cid, "id": {"$in": [p for p in staff.values() if p]}}, PARTY_FIELDS).to_list(2000)}
    return {sid: main_account(parties.get(pid)) for sid, pid in staff.items()}


async def candidates(user: dict, month: str, bank: str) -> dict:
    """The month's unpaid slips: ready ones (with net pay and the staff's main account, last 4 digits) and the ones left out, with why."""
    slips = await _slips(user, month)
    accounts, waits = await _accounts(user["company_id"], slips), await held(user["company_id"], [s["id"] for s in slips])
    ready, left = [], []
    for s in slips:
        account, amount = accounts.get(s["staff_id"]), money(s.get("balance") or 0)
        why = _reason(s, account, waits.get(s["id"]))
        row = {"slip_id": s["id"], "staff_name": s["staff_name"], "amount": amount}
        if why:
            left.append({**row, "reason": why, "waiting": bool(waits.get(s["id"]))})
            continue
        ifsc = account["ifsc"].upper()
        ready.append({**row, "account": masked(account["account_no"]), "ifsc": ifsc, "bank_name": account.get("bank_name") or "",
                      "banking_name": account.get("banking_name") or s["staff_name"], "mode": mode(bank, ifsc, amount)})
    return {"month": month, "bank": bank, "ready": ready, "left": left, "total": money(sum(r["amount"] for r in ready))}


async def _company_bank(cid: str, bank: str, account_id: str) -> dict:
    account = await db.bank_accounts.find_one({"id": account_id, "company_id": cid}, {"_id": 0})
    if not account or account.get("status", "active") != "active":
        raise HTTPException(400, "Company ka bank account chuniye")
    ifsc = (account.get("ifsc_code") or "").upper()
    if not account.get("account_no") or not ifsc.startswith(BANKS[bank]["ifsc"]):
        raise HTTPException(400, f"Yeh account {BANKS[bank]['name']} ka nahi lagta (IFSC {BANKS[bank]['ifsc']}… se shuru hona chahiye, account no. bhara ho)")
    return {"id": account["id"], "bank_name": account.get("bank_name") or "", "account_name": account.get("account_name") or "",
            "account_no": re.sub(r"\s", "", str(account["account_no"])), "ifsc": ifsc}


async def make_file(user: dict, month: str, bank: str, account_id: str, value_date: str, slip_ids: list) -> dict:
    cid = user["company_id"]
    if not 1 <= len(set(slip_ids)) <= MAX_ROWS or len(set(slip_ids)) != len(slip_ids):
        raise HTTPException(400, f"Ek file me 1 se {MAX_ROWS} slips (har slip ek baar)")
    company = await _company_bank(cid, bank, account_id)
    slips = await _slips(user, month)
    accounts, waits = await _accounts(cid, slips), await held(cid, slip_ids)
    by_id = {s["id"]: s for s in slips}
    rows = []
    for slip_id in slip_ids:
        s = by_id.get(slip_id)
        why = "slip nahi mili ya paid / cancel hai" if not s else _reason(s, accounts.get(s["staff_id"]), waits.get(slip_id))
        if why:
            raise HTTPException(409, f"{(s or {}).get('staff_name', slip_id)}: {why}. File nahi bani.")
        account, amount = accounts[s["staff_id"]], money(s["balance"])
        payee = {k: account.get(k) for k in ("id", "banking_name", "bank_name", "account_no", "ifsc")}
        payee["ifsc"] = payee["ifsc"].upper()
        rows.append({"slip_id": slip_id, "staff_id": s["staff_id"], "staff_name": s["staff_name"], "amount": amount, "payee": payee,
                     "mode": mode(bank, payee["ifsc"], amount), "status": WAITING, "sites": sorted({c["site_id"] for c in s.get("site_costs") or []})})
    doc = {"id": str(uuid.uuid4()), "company_id": cid, "file_no": await get_next_number(cid, "salary_bank_file", "SBF"), "bank": bank,
           "month": month, "value_date": value_date, "company_bank": company, "rows": rows, "count": len(rows),
           "total": money(sum(r["amount"] for r in rows)), "status": "open", "created_by": user["id"], "created_by_name": user.get("name", ""),
           "created_at": now()}
    await db.salary_bank_files.insert_one(doc)
    doc.pop("_id", None)
    await create_audit_log(cid, "salary_bank_file", doc["id"], "create", user["id"], user.get("name", ""), after_data=shown(doc))
    return shown(doc)


def shown(doc: dict) -> dict:
    """A file as screens see it: account numbers only as the last 4 digits."""
    rows = [{**{k: v for k, v in r.items() if k != "payee"}, "account": masked(r["payee"]["account_no"]), "ifsc": r["payee"]["ifsc"],
             "bank_name": r["payee"].get("bank_name") or ""} for r in doc["rows"]]
    parts = sorted({part_of(doc["bank"], r["mode"]) for r in doc["rows"]})
    return {**{k: v for k, v in doc.items() if k not in ("rows", "company_bank", "_id")}, "rows": rows, "parts": parts,
            "company_bank": {**doc["company_bank"], "account_no": masked(doc["company_bank"]["account_no"])},
            "waiting": sum(1 for r in doc["rows"] if r["status"] == WAITING), "paid": sum(1 for r in doc["rows"] if r["status"] == PAID),
            "failed": sum(1 for r in doc["rows"] if r["status"] == FAILED)}


def part_of(bank: str, row_mode: str) -> str:
    return "xls" if bank == "axis" else "sbi" if row_mode == "SBI" else "neft"


def visible(user: dict, doc: dict) -> bool:
    """A person limited to some sites sees a file only when every slip in it is of those sites (like a whole slip)."""
    allowed = restricted_salary_sites(user)
    return not allowed or all(r.get("sites") and set(r["sites"]) <= set(allowed) for r in doc["rows"])


async def files(user: dict, month: str | None = None) -> list:
    q = {"company_id": user["company_id"], **({"month": month} if month else {})}
    return [shown(d) for d in await db.salary_bank_files.find(q, {"_id": 0}).sort("created_at", -1).limit(100).to_list(100) if visible(user, d)]


async def one(user: dict, file_id: str) -> dict:
    doc = await db.salary_bank_files.find_one({"id": file_id, "company_id": user["company_id"]}, {"_id": 0})
    if not doc or not visible(user, doc):
        raise HTTPException(404, "Bank file nahi mili")
    return doc


def _settle(doc: dict) -> str:
    """open while a row waits; then done (cancelled when nothing was paid and every row was cancelled)."""
    if any(r["status"] == WAITING for r in doc["rows"]):
        return "open"
    return CANCELLED if all(r["status"] == CANCELLED for r in doc["rows"]) else "done"


def _picked(doc: dict, slip_ids: list | None) -> list:
    if doc["status"] != "open":
        raise HTTPException(409, f"File {doc['file_no']} ab khuli nahi hai ({doc['status']})")
    rows = [r for r in doc["rows"] if r["status"] == WAITING and (slip_ids is None or r["slip_id"] in slip_ids)]
    if not rows or (slip_ids is not None and len(rows) != len(set(slip_ids))):
        raise HTTPException(409, "Chuni hui rows is file me 'wait' par nahi hain")
    return rows


async def _save(user: dict, doc: dict, before: dict, action: str) -> dict:
    doc["status"] = _settle(doc)
    doc["updated_at"] = now()
    await db.salary_bank_files.update_one({"id": doc["id"], "company_id": doc["company_id"]},
                                          {"$set": {"rows": doc["rows"], "status": doc["status"], "updated_at": doc["updated_at"]}})
    await create_audit_log(doc["company_id"], "salary_bank_file", doc["id"], action, user["id"], user.get("name", ""),
                           before_data=shown(before), after_data=shown(doc))
    return shown(doc)


async def bank_paid(user: dict, file_id: str, payment_date: str, bank_ref: str, slip_ids: list | None) -> dict:
    """"Bank ne pay kiya": each picked row becomes the normal salary payment (same accounting, Checking, history, CA / Tally) from the
    file's company bank to the staff's account in the file. One save: if one row cannot be paid, none is."""
    from routers.salary_v2 import FILE_PAYEE, SalaryPaymentRequest, create_salary_payment
    doc = await one(user, file_id)
    before = {**doc, "rows": [dict(r) for r in doc["rows"]]}
    rows = _picked(doc, slip_ids)
    for r in rows:
        r.update({"status": PAID, "paid_date": payment_date, "bank_ref": bank_ref, "paid_at": now(), "paid_by": user.get("name", "")})
    await db.salary_bank_files.update_one({"id": doc["id"], "company_id": doc["company_id"]}, {"$set": {"rows": doc["rows"]}})   # frees the rows first
    for r in rows:
        req = SalaryPaymentRequest(slip_id=r["slip_id"], amount=r["amount"], payment_date=payment_date, payment_mode="bank",
                                   bank_account_id=doc["company_bank"]["id"], party_bank_account_id=r["payee"]["id"],
                                   remarks=f"Bank file {doc['file_no']} · ref {bank_ref}")
        held_payee = FILE_PAYEE.set(r["payee"])
        try:
            r["payment_id"] = (await create_salary_payment(req, user))["payment"]["id"]
        except HTTPException as error:
            raise HTTPException(error.status_code, f"{r['staff_name']}: {str(error.detail).rstrip('.')}. Kuch bhi pay nahi hua; is row ko 'Fail' kijiye ya theek karke dobara.") from None
        finally:
            FILE_PAYEE.reset(held_payee)
    return await _save(user, doc, before, "bank_paid")


async def bank_failed(user: dict, file_id: str, slip_ids: list, reason: str) -> dict:
    """Rows the bank did not pay stay unpaid and can go in a new file."""
    doc = await one(user, file_id)
    before = {**doc, "rows": [dict(r) for r in doc["rows"]]}
    for r in _picked(doc, slip_ids):
        r.update({"status": FAILED, "fail_reason": reason, "failed_at": now(), "failed_by": user.get("name", "")})
    return await _save(user, doc, before, "bank_failed")


async def cancel_file(user: dict, file_id: str, reason: str) -> dict:
    doc = await one(user, file_id)
    before = {**doc, "rows": [dict(r) for r in doc["rows"]]}
    for r in _picked(doc, None):
        r.update({"status": CANCELLED, "cancel_reason": reason, "cancelled_at": now(), "cancelled_by": user.get("name", "")})
    return await _save(user, doc, before, "cancel")

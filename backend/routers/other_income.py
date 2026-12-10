"""
Income from Other Source — Entry + 3 Reports.
Sources: Service, Rental, Interest, Consultation, Commission, Other.
Payment: Cash / Bank / Both. Site-linked. Advanced filters.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, get_next_number, create_audit_log
from transaction_queries import assert_site_access, site_scope

router = APIRouter(prefix="/api/other-income", tags=["Other Income"])

def _now(): return datetime.now(timezone.utc).isoformat()

INCOME_SOURCES = ["Service Income", "Rental Income", "Interest Income", "FD Interest", "Consultation", "Commission Received", "Dividend", "Scrap Sale",
                  "Staff ne salary lautayi", "Other"]
COMPANY = "Company (kisi site ka nahi)"   # owner 10 Dec: company-level other income, counted only in the company's profit


async def sync_fd_interest(user: dict):
    """Auto-fetch FD interest and create entries in other_income. Idempotent."""
    cid = user["company_id"]
    from rejected_rule import counting
    fds = await db.fd_master.find(counting({"company_id": cid}), {"_id": 0}).to_list(100)
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "status": 1}).to_list(100)
    site_map = {s["id"]: s["name"] for s in sites}
    # An inactive site is view only: no entry is made on it, not even this automatic one. Its missing months are made when the site is active again.
    closed = {s["id"] for s in sites if s.get("status") == "inactive"}

    created = 0
    skipped = 0
    now_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for fd in fds:
        fd_id = fd.get("id", "")
        principal = fd.get("principal_amount", 0)
        rate = fd.get("interest_rate", 0)
        start = fd.get("start_date", "")
        maturity = fd.get("maturity_date", "")
        site_id = fd.get("site_id", "")
        fd_number = fd.get("fd_number", "")

        if not principal or not rate or not start or site_id in closed:
            continue

        # Calculate monthly interest: principal * rate / 100 / 12
        monthly_interest = round(principal * rate / 100 / 12, 2)

        # Generate entries for each month from start to min(maturity, today)
        from datetime import date
        try:
            s_date = date.fromisoformat(start[:10])
            end_limit = date.fromisoformat(min(maturity[:10] if maturity else now_date, now_date))
        except (ValueError, TypeError):
            continue

        current = s_date
        while current <= end_limit:
            month_label = current.strftime("%Y-%m")
            entry_date = f"{month_label}-28"

            # Check if already synced for this FD + month
            existing = await db.other_income.find_one({
                "company_id": cid, "auto_source": "fd_interest",
                "auto_source_id": fd_id, "auto_month": month_label
            })
            if existing:
                skipped += 1
            else:
                entry_no = await get_next_number(cid, "other_income", "OI")
                entry = {
                    "id": str(uuid.uuid4()), "company_id": cid, "entry_no": entry_no,
                    "site_id": site_id, "site_name": site_map.get(site_id, ""),
                    "income_source": "FD Interest",
                    "received_from": f"FD {fd_number} ({rate}% p.a.)",
                    "income_date": entry_date,
                    "payment_mode": "bank", "cash_amount": 0,
                    "bank_amount": monthly_interest, "total_amount": monthly_interest,
                    "reference_no": f"FD-{fd_number}-{month_label}",
                    "remarks": f"Auto: FD {fd_number} monthly interest {month_label}",
                    "status": "approved",
                    "auto_source": "fd_interest", "auto_source_id": fd_id, "auto_month": month_label,
                    "created_by": "system", "created_at": _now(), "updated_at": _now(),
                }
                await db.other_income.insert_one(entry)
                created += 1

            # Move to next month
            if current.month == 12:
                current = current.replace(year=current.year + 1, month=1)
            else:
                current = current.replace(month=current.month + 1)

    return {"message": f"FD Interest sync complete: {created} new entries, {skipped} already existed", "created": created, "skipped": skipped}

class OtherIncomeCreate(BaseModel):
    site_id: str = ""   # blank = company-level (no site)
    income_source: str
    received_from: str = ""
    income_date: str
    payment_mode: str = "cash"  # cash / bank / both
    cash_amount: float = 0
    bank_amount: float = 0
    bank_account_id: Optional[str] = None
    reference_no: Optional[str] = None
    remarks: Optional[str] = None
    refund_fy: Optional[str] = Field(default=None, max_length=7)   # Income Tax / GST refund: the FY it belongs to (Tax Office)

class OtherIncomeUpdate(BaseModel):
    site_id: Optional[str] = None
    income_source: Optional[str] = None
    received_from: Optional[str] = None
    income_date: Optional[str] = None
    payment_mode: Optional[str] = None
    cash_amount: Optional[float] = None
    bank_amount: Optional[float] = None
    bank_account_id: Optional[str] = None
    reference_no: Optional[str] = None
    remarks: Optional[str] = None
    refund_fy: str | None = Field(default=None, max_length=7)


async def own_site(user: dict, site_id: str) -> dict:
    """1L.2: a site-limited person adds / changes income only of their own sites. Blank site = the company's own income (owner 10 Dec):
    only someone who sees the whole company may add or change it."""
    if not site_id:
        company_only(user)
        return {"name": COMPANY}
    assert_site_access(user, site_id)
    site = await db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0, "name": 1})
    if not site:
        raise HTTPException(400, "Site chuniye")
    return site

def company_only(user: dict):
    if site_scope(user, None).get("site_id"):
        raise HTTPException(403, "Company ki income sirf poori company dekhne wale daal / badal sakte hain")


def may_touch(user: dict, entry: dict):
    if entry.get("site_id"):
        assert_site_access(user, entry["site_id"])
    else:
        company_only(user)

# ═══ CRUD ═══

SEEN_MSG = "Checking mein dekhi ja chuki entry delete nahi hoti, Edit se sahi kijiye"


async def reviewed_ids(cid, entries):
    """Pocket 1: entries seen in Checking even once (checked / flagged / rejected, the marker, or the review history): never deleted."""
    seen = {e["id"] for e in entries if (e.get("checked_status") or "unchecked") != "unchecked" or e.get("ever_checked")
            or e.get("first_opened_at") or e.get("opened_by")}   # R-BUG-252: opened by a checker counts as seen in Checking
    rest = [e["id"] for e in entries if e["id"] not in seen]
    if rest:
        seen |= {r["entity_id"] async for r in db.verification_audit.find(
            {"company_id": cid, "module": "other_income", "entity_id": {"$in": rest}, "result": "success"}, {"_id": 0, "entity_id": 1})}
        rest = [i for i in rest if i not in seen]
    if rest:
        seen |= {r["entity_id"] async for r in db.audit_logs.find(
            {"company_id": cid, "entity_type": "other_income", "entity_id": {"$in": rest}, "$or": [
                {"before_data.checked_status": {"$nin": ["unchecked", None, ""]}}, {"after_data.checked_status": {"$nin": ["unchecked", None, ""]}},
                {"before_data.first_opened_at": {"$exists": True, "$nin": [None, ""]}}, {"before_data.opened_by": {"$exists": True, "$nin": [None, ""]}}]},   # R-BUG-252: opened before an edit
            {"_id": 0, "entity_id": 1})}
    return seen


@router.get("/entries")
async def list_entries(site_id: Optional[str] = None, income_source: Optional[str] = None,
                       payment_mode: Optional[str] = None, date_from: Optional[str] = None,
                       date_to: Optional[str] = None, received_from: Optional[str] = None,
                       min_amount: Optional[float] = None, max_amount: Optional[float] = None,
                       auto_sync_fd: bool = True,
                       page: int = 1, limit: int = 50, oldest_first: bool = False, user: dict = Depends(get_current_user)):
    # Auto-sync FD interest on every list fetch (idempotent, fast if already synced)
    if auto_sync_fd:
        await sync_fd_interest(user)
    q = {"company_id": user["company_id"], **site_scope(user, site_id)}   # a site-limited person: only his own sites
    if income_source: q["income_source"] = income_source
    if payment_mode: q["payment_mode"] = payment_mode
    if date_from: q["income_date"] = {"$gte": date_from}
    if date_to: q.setdefault("income_date", {})["$lte"] = date_to
    if received_from: q["received_from"] = {"$regex": received_from, "$options": "i"}
    if min_amount: q["total_amount"] = {"$gte": min_amount}
    if max_amount: q.setdefault("total_amount", {})["$lte"] = max_amount
    total = await db.other_income.count_documents(q)
    entries = await db.other_income.find(q, {"_id": 0}).sort("income_date", 1 if oldest_first else -1).skip((page-1)*limit).limit(limit).to_list(limit)
    seen = await reviewed_ids(user["company_id"], entries)
    return {"entries": [{**e, "can_delete": e["id"] not in seen} for e in entries], "total": total, "page": page}

@router.post("/entries")
async def create_entry(req: OtherIncomeCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.payment_mode in ("cash", "bank"):   # the other mode's box is hidden on the form: it never adds income
        req.bank_amount, req.cash_amount = (0, req.cash_amount) if req.payment_mode == "cash" else (req.bank_amount, 0)
    total = round(req.cash_amount + req.bank_amount, 2)
    if total <= 0: raise HTTPException(400, "Total amount must be > 0")
    if req.payment_mode == "cash" and req.cash_amount <= 0: raise HTTPException(400, "Cash amount required")
    if req.payment_mode == "bank" and req.bank_amount <= 0: raise HTTPException(400, "Bank amount required")
    if req.payment_mode in ("bank", "both") and req.bank_amount > 0:   # bank money lands in a company bank, so the Bank Book shows it
        from receipt_service import active_bank
        await active_bank(cid, req.bank_account_id, req.bank_amount)
    site = await own_site(user, req.site_id)
    from tax_office import refund_fy_of
    refund_fy = refund_fy_of(req.income_source, req.refund_fy)
    entry_no = await get_next_number(cid, "other_income", "OI")
    entry = {
        "id": str(uuid.uuid4()), "company_id": cid, "entry_no": entry_no,
        "site_id": req.site_id, "site_name": site["name"],
        "income_source": req.income_source, "received_from": req.received_from,
        "income_date": req.income_date, "payment_mode": req.payment_mode,
        "cash_amount": req.cash_amount, "bank_amount": req.bank_amount, "total_amount": total,
        "bank_account_id": req.bank_account_id, "reference_no": req.reference_no,
        "remarks": req.remarks, "status": "approved", "checked_status": "unchecked",
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(), **({"refund_fy": refund_fy} if refund_fy else {}),
    }
    await db.other_income.insert_one(entry)
    entry.pop("_id", None)
    await create_audit_log(cid, "other_income", entry["id"], "create", user["id"], user["name"], after_data={"source": req.income_source, "amount": total})
    return {"message": "Income entry created", "entry": entry}

@router.get("/entries/{entry_id}")
async def get_entry(entry_id: str, user: dict = Depends(get_current_user)):
    e = await db.other_income.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not e: raise HTTPException(404, "Entry not found")
    may_touch(user, e)   # a site-limited person never opens another site's or the company's own income
    return {"entry": e}


@router.get("/banks")
async def income_banks(user: dict = Depends(get_current_user)):
    """The company banks an income can land in: only the bank name and the last 4 digits (no Bank Master access needed)."""
    banks = await db.bank_accounts.find({"company_id": user["company_id"], "status": "active"}, {"_id": 0, "id": 1, "bank_name": 1, "account_no": 1}).to_list(500)
    return {"banks": [{"id": b["id"], "bank_name": b.get("bank_name") or "Bank", "last4": str(b.get("account_no") or "")[-4:]} for b in banks]}

@router.get("/refund-years")
async def refund_years(user: dict = Depends(get_current_user)):
    """1L.3: next FY back to the company's first year (its earliest entry or opening), never fewer than 10 years back."""
    from tax_office import fy_bounds
    this = int(fy_bounds(None)[0][:4])
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "created_at": 1})
    days = [(company or {}).get("created_at") or ""]
    for collection, field in (("opening_balances", "effective_date"), ("govt_receipts", "receipt_date"), ("other_income", "income_date")):
        first = await db[collection].find_one({"company_id": user["company_id"], field: {"$gt": ""}}, {"_id": 0, field: 1}, sort=[(field, 1)])
        days.append((first or {}).get(field) or "")
    fy = lambda day: int(day[:4]) if day[5:7] >= "04" else int(day[:4]) - 1
    start = min([this - 10, *(fy(d) for d in days if len(d) >= 7)])
    return {"years": [f"{y}-{str(y + 1)[2:]}" for y in range(this + 1, start - 1, -1)]}

@router.put("/entries/{entry_id}")
async def update_entry(entry_id: str, req: OtherIncomeUpdate, user: dict = Depends(get_current_user)):
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    if "cash_amount" in update or "bank_amount" in update:
        existing = await db.other_income.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
        cash = update.get("cash_amount", existing.get("cash_amount", 0))
        bank = update.get("bank_amount", existing.get("bank_amount", 0))
        update["total_amount"] = round(cash + bank, 2)
    before = await db.other_income.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(404, "Entry not found")
    may_touch(user, before)
    if "site_id" in update:
        update["site_name"] = (await own_site(user, update["site_id"]))["name"]
    if {"bank_amount", "bank_account_id", "payment_mode"} & update.keys() and update.get("payment_mode", before.get("payment_mode")) in ("bank", "both") \
            and (update.get("bank_amount", before.get("bank_amount")) or 0) > 0:
        from receipt_service import active_bank
        await active_bank(user["company_id"], update.get("bank_account_id", before.get("bank_account_id")), update.get("bank_amount", before.get("bank_amount")))
    if {"income_source", "refund_fy"} & update.keys():
        from tax_office import refund_fy_of
        fy = refund_fy_of(update.get("income_source", before.get("income_source")), update.get("refund_fy", before.get("refund_fy")))
        update["refund_fy"] = fy
    # A changed entry goes back to Checking, and whoever changed it is its maker now (he cannot check it himself).
    update.update(updated_at=_now(), updated_by=user["id"], checked_status="unchecked")
    if (before.get("checked_status") or "unchecked") != "unchecked" or before.get("ever_checked") or before.get("first_opened_at") or before.get("opened_by"):
        update["ever_checked"] = True   # R-BUG-222: an edit after Checking (checked / flagged / rejected) never makes it deletable
    await db.other_income.update_one({"id": entry_id, "company_id": user["company_id"]},
                                     {"$set": update, "$unset": {"checked_by": "", "checked_at": "", "opened_by": "", "first_opened_at": ""}})
    await create_audit_log(user["company_id"], "other_income", entry_id, "update", user["id"], user["name"], before_data=before, after_data={**before, **update})
    return {"message": "Entry updated"}

@router.delete("/entries/{entry_id}")
async def delete_entry(entry_id: str, user: dict = Depends(get_current_user)):
    # Deletion stays physical (user decision); the full deleted entry is kept in the audit log.
    before = await db.other_income.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before: raise HTTPException(404, "Entry not found")
    may_touch(user, before)
    if await reviewed_ids(user["company_id"], [before]):   # R-BUG-222: seen in Checking = corrected by Edit (back to Checking), never removed
        raise HTTPException(409, SEEN_MSG)
    await db.other_income.delete_one({"id": entry_id, "company_id": user["company_id"]})
    await create_audit_log(user["company_id"], "other_income", entry_id, "delete", user["id"], user["name"], before_data=before)
    return {"message": "Entry deleted"}

# ═══ 3 REPORTS — same site-scoped source and layout as D08 Other Income Register ═══

async def _report(name, user, site_id, income_source, payment_mode, date_from, date_to, received_from, min_amount, max_amount):
    from income_reports import other_income_report
    data = await other_income_report(user, date_from or None, date_to or None, site_id, sources=income_source, modes=payment_mode,
                                     keyword=received_from, minimum=min_amount, maximum=max_amount)
    return {**data, "report_name": name}


def _income_report_route(path, name):
    @router.get(path)
    async def endpoint(site_id: Optional[str] = None, income_source: Optional[str] = None, payment_mode: Optional[str] = None,
                       date_from: Optional[str] = None, date_to: Optional[str] = None, received_from: Optional[str] = None,
                       min_amount: Optional[float] = None, max_amount: Optional[float] = None, user: dict = Depends(get_current_user)):
        return await _report(name, user, site_id, income_source, payment_mode, date_from, date_to, received_from, min_amount, max_amount)
    endpoint.__name__ = "report_" + path.rsplit("/", 1)[-1].replace("-", "_")
    return endpoint


report_source_wise = _income_report_route("/reports/source-wise", "Source-wise Income")
report_all_source = _income_report_route("/reports/all-source", "All Source Income Summary")
report_ledger = _income_report_route("/reports/ledger", "Other Income Ledger")

@router.get("/reports/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {"reports": [
        {"id": 1, "name": "Source-wise Income", "endpoint": "/reports/source-wise"},
        {"id": 2, "name": "All Source Income Summary", "endpoint": "/reports/all-source"},
        {"id": 3, "name": "Other Income Ledger", "endpoint": "/reports/ledger"},
    ]}

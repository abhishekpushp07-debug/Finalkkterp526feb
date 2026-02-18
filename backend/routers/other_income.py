"""
Income from Other Source — Entry + 3 Reports.
Sources: Service, Rental, Interest, Consultation, Commission, Other.
Payment: Cash / Bank / Both. Site-linked. Advanced filters.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone
from collections import defaultdict
import uuid

from deps import db, get_current_user, get_next_number, create_audit_log

router = APIRouter(prefix="/api/other-income", tags=["Other Income"])

def _now(): return datetime.now(timezone.utc).isoformat()

INCOME_SOURCES = ["Service Income", "Rental Income", "Interest Income", "FD Interest", "Consultation", "Commission Received", "Dividend", "Scrap Sale", "Other"]


@router.get("/sync-fd-interest")
async def sync_fd_interest(user: dict = Depends(get_current_user)):
    """Auto-fetch FD interest and create entries in other_income. Idempotent."""
    cid = user["company_id"]
    fds = await db.fd_master.find({"company_id": cid}, {"_id": 0}).to_list(100)
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    site_map = {s["id"]: s["name"] for s in sites}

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

        if not principal or not rate or not start:
            continue

        # Calculate monthly interest: principal * rate / 100 / 12
        monthly_interest = round(principal * rate / 100 / 12, 2)

        # Generate entries for each month from start to min(maturity, today)
        from datetime import date
        try:
            s_date = date.fromisoformat(start[:10])
            end_limit = date.fromisoformat(min(maturity[:10] if maturity else now_date, now_date))
        except:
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
    site_id: str
    income_source: str
    received_from: str = ""
    income_date: str
    payment_mode: str = "cash"  # cash / bank / both
    cash_amount: float = 0
    bank_amount: float = 0
    bank_account_id: Optional[str] = None
    reference_no: Optional[str] = None
    remarks: Optional[str] = None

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

# ═══ CRUD ═══

@router.get("/sources")
async def get_sources(user: dict = Depends(get_current_user)):
    return {"sources": INCOME_SOURCES}

@router.get("/entries")
async def list_entries(site_id: Optional[str] = None, income_source: Optional[str] = None,
                       payment_mode: Optional[str] = None, date_from: Optional[str] = None,
                       date_to: Optional[str] = None, received_from: Optional[str] = None,
                       min_amount: Optional[float] = None, max_amount: Optional[float] = None,
                       auto_sync_fd: bool = True,
                       page: int = 1, limit: int = 50, user: dict = Depends(get_current_user)):
    # Auto-sync FD interest on every list fetch (idempotent, fast if already synced)
    if auto_sync_fd:
        await sync_fd_interest(user)
    q = {"company_id": user["company_id"]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        q["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if income_source: q["income_source"] = income_source
    if payment_mode: q["payment_mode"] = payment_mode
    if date_from: q["income_date"] = {"$gte": date_from}
    if date_to: q.setdefault("income_date", {})["$lte"] = date_to
    if received_from: q["received_from"] = {"$regex": received_from, "$options": "i"}
    if min_amount: q["total_amount"] = {"$gte": min_amount}
    if max_amount: q.setdefault("total_amount", {})["$lte"] = max_amount
    total = await db.other_income.count_documents(q)
    entries = await db.other_income.find(q, {"_id": 0}).sort("income_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    return {"entries": entries, "total": total, "page": page}

@router.post("/entries")
async def create_entry(req: OtherIncomeCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    total = req.cash_amount + req.bank_amount
    if total <= 0: raise HTTPException(400, "Total amount must be > 0")
    if req.payment_mode == "cash" and req.cash_amount <= 0: raise HTTPException(400, "Cash amount required")
    if req.payment_mode == "bank" and req.bank_amount <= 0: raise HTTPException(400, "Bank amount required")
    site = await db.sites.find_one({"id": req.site_id, "company_id": cid}, {"_id": 0, "name": 1})
    entry_no = await get_next_number(cid, "other_income", "OI")
    entry = {
        "id": str(uuid.uuid4()), "company_id": cid, "entry_no": entry_no,
        "site_id": req.site_id, "site_name": site["name"] if site else "",
        "income_source": req.income_source, "received_from": req.received_from,
        "income_date": req.income_date, "payment_mode": req.payment_mode,
        "cash_amount": req.cash_amount, "bank_amount": req.bank_amount, "total_amount": total,
        "bank_account_id": req.bank_account_id, "reference_no": req.reference_no,
        "remarks": req.remarks, "status": "approved",
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.other_income.insert_one(entry)
    entry.pop("_id", None)
    await create_audit_log(cid, "other_income", entry["id"], "create", user["id"], user["name"], after_data={"source": req.income_source, "amount": total})
    return {"message": "Income entry created", "entry": entry}

@router.get("/entries/{entry_id}")
async def get_entry(entry_id: str, user: dict = Depends(get_current_user)):
    e = await db.other_income.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not e: raise HTTPException(404, "Entry not found")
    return {"entry": e}

@router.put("/entries/{entry_id}")
async def update_entry(entry_id: str, req: OtherIncomeUpdate, user: dict = Depends(get_current_user)):
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    if "cash_amount" in update or "bank_amount" in update:
        existing = await db.other_income.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
        cash = update.get("cash_amount", existing.get("cash_amount", 0))
        bank = update.get("bank_amount", existing.get("bank_amount", 0))
        update["total_amount"] = cash + bank
    if "site_id" in update:
        site = await db.sites.find_one({"id": update["site_id"], "company_id": user["company_id"]}, {"_id": 0, "name": 1})
        if site: update["site_name"] = site["name"]
    update["updated_at"] = _now()
    await db.other_income.update_one({"id": entry_id, "company_id": user["company_id"]}, {"$set": update})
    return {"message": "Entry updated"}

@router.delete("/entries/{entry_id}")
async def delete_entry(entry_id: str, user: dict = Depends(get_current_user)):
    await db.other_income.delete_one({"id": entry_id, "company_id": user["company_id"]})
    return {"message": "Entry deleted"}

# ═══ 3 REPORTS ═══

async def _get_filtered(cid, site_id=None, income_source=None, payment_mode=None, date_from=None, date_to=None, received_from=None, min_amount=None, max_amount=None):
    q = {"company_id": cid, "status": "approved"}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        q["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if income_source: q["income_source"] = income_source
    if payment_mode: q["payment_mode"] = payment_mode
    if date_from: q["income_date"] = {"$gte": date_from}
    if date_to: q.setdefault("income_date", {})["$lte"] = date_to
    if received_from: q["received_from"] = {"$regex": received_from, "$options": "i"}
    if min_amount: q["total_amount"] = {"$gte": min_amount}
    if max_amount: q.setdefault("total_amount", {})["$lte"] = max_amount
    return await db.other_income.find(q, {"_id": 0}).sort("income_date", -1).to_list(10000)

@router.get("/reports/source-wise")
async def report_source_wise(site_id: Optional[str] = None, income_source: Optional[str] = None,
                              payment_mode: Optional[str] = None, date_from: Optional[str] = None,
                              date_to: Optional[str] = None, received_from: Optional[str] = None,
                              min_amount: Optional[float] = None, max_amount: Optional[float] = None,
                              user: dict = Depends(get_current_user)):
    entries = await _get_filtered(user["company_id"], site_id, income_source, payment_mode, date_from, date_to, received_from, min_amount, max_amount)
    by_source = defaultdict(lambda: {"total": 0, "cash": 0, "bank": 0, "count": 0, "sites": defaultdict(float)})
    for e in entries:
        src = e.get("income_source", "Other")
        by_source[src]["total"] += e.get("total_amount", 0)
        by_source[src]["cash"] += e.get("cash_amount", 0)
        by_source[src]["bank"] += e.get("bank_amount", 0)
        by_source[src]["count"] += 1
        by_source[src]["sites"][e.get("site_name", "?")] += e.get("total_amount", 0)
    data = []
    for src, d in sorted(by_source.items(), key=lambda x: x[1]["total"], reverse=True):
        data.append({"source": src, "total": round(d["total"], 2), "cash": round(d["cash"], 2), "bank": round(d["bank"], 2), "count": d["count"],
                      "sites": [{"site": s, "amount": round(a, 2)} for s, a in sorted(d["sites"].items())]})
    return {"report_name": "Source-wise Income", "tiles": {"total_income": round(sum(d["total"] for d in data), 2), "total_sources": len(data), "total_entries": len(entries)}, "data": data}

@router.get("/reports/all-source")
async def report_all_source(site_id: Optional[str] = None, income_source: Optional[str] = None,
                             payment_mode: Optional[str] = None, date_from: Optional[str] = None,
                             date_to: Optional[str] = None, received_from: Optional[str] = None,
                             min_amount: Optional[float] = None, max_amount: Optional[float] = None,
                             user: dict = Depends(get_current_user)):
    entries = await _get_filtered(user["company_id"], site_id, income_source, payment_mode, date_from, date_to, received_from, min_amount, max_amount)
    total = sum(e.get("total_amount", 0) for e in entries)
    cash = sum(e.get("cash_amount", 0) for e in entries)
    bank = sum(e.get("bank_amount", 0) for e in entries)
    by_site = defaultdict(float)
    by_source = defaultdict(float)
    for e in entries:
        by_site[e.get("site_name", "?")] += e.get("total_amount", 0)
        by_source[e.get("income_source", "?")] += e.get("total_amount", 0)
    top_source = max(by_source, key=by_source.get) if by_source else "N/A"
    top_site = max(by_site, key=by_site.get) if by_site else "N/A"
    return {
        "report_name": "All Source Income Summary",
        "tiles": {"total_income": round(total, 2), "cash_income": round(cash, 2), "bank_income": round(bank, 2), "entries": len(entries), "top_source": top_source, "top_site": top_site},
        "by_site": [{"site": s, "amount": round(a, 2)} for s, a in sorted(by_site.items(), key=lambda x: x[1], reverse=True)],
        "by_source": [{"source": s, "amount": round(a, 2)} for s, a in sorted(by_source.items(), key=lambda x: x[1], reverse=True)],
    }

@router.get("/reports/ledger")
async def report_ledger(site_id: Optional[str] = None, income_source: Optional[str] = None,
                         payment_mode: Optional[str] = None, date_from: Optional[str] = None,
                         date_to: Optional[str] = None, received_from: Optional[str] = None,
                         min_amount: Optional[float] = None, max_amount: Optional[float] = None,
                         user: dict = Depends(get_current_user)):
    entries = await _get_filtered(user["company_id"], site_id, income_source, payment_mode, date_from, date_to, received_from, min_amount, max_amount)
    total = sum(e.get("total_amount", 0) for e in entries)
    data = [{"date": e.get("income_date",""), "entry_no": e.get("entry_no",""), "site": e.get("site_name",""),
             "source": e.get("income_source",""), "received_from": e.get("received_from",""),
             "cash": e.get("cash_amount",0), "bank": e.get("bank_amount",0), "total": e.get("total_amount",0),
             "reference": e.get("reference_no",""), "remarks": e.get("remarks",""), "id": e.get("id","")} for e in entries]
    return {"report_name": "Other Income Ledger", "tiles": {"total_income": round(total, 2), "entries": len(data)}, "data": data}

@router.get("/reports/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {"reports": [
        {"id": 1, "name": "Source-wise Income", "endpoint": "/reports/source-wise"},
        {"id": 2, "name": "All Source Income Summary", "endpoint": "/reports/all-source"},
        {"id": 3, "name": "Other Income Ledger", "endpoint": "/reports/ledger"},
    ]}

"""
Detailed Reports Router — Full transaction views for every ERP module.
Canonical logic reference: /app/memory/canonical_logic.md
Each endpoint maps exactly to its ERP module (sidebar) with proper filters.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from deps import db, get_current_user

router = APIRouter(prefix="/api/detailed-reports", tags=["Detailed Reports"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def pm(val):
    """Parse comma-separated string into list."""
    if not val or not val.strip(): return []
    return [v.strip() for v in val.split(",") if v.strip()]


def date_q(q, field, df, dt):
    if df or dt:
        q[field] = {}
        if df: q[field]["$gte"] = df
        if dt: q[field]["$lte"] = dt


async def build_site_map(cid):
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


async def build_party_map(ids):
    if not ids: return {}
    docs = await db.parties.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(2000)
    return {d["id"]: d for d in docs}


async def _enrich(doc, cid, site_map=None):
    if site_map and doc.get("site_id"):
        doc["site_name"] = site_map.get(doc["site_id"], "—")
    elif doc.get("site_id"):
        s = await db.sites.find_one({"id": doc["site_id"]}, {"_id": 0, "name": 1})
        doc["site_name"] = s["name"] if s else "—"
    if doc.get("party_id"):
        p = await db.parties.find_one({"id": doc["party_id"]}, {"_id": 0, "name": 1, "party_type": 1, "phone": 1})
        if p:
            doc["party_name"]         = p["name"]
            doc["party_type_display"] = (p.get("party_type") or "").replace("_", " ").title()
    if doc.get("bank_account_id"):
        b = await db.bank_accounts.find_one({"id": doc["bank_account_id"]}, {"_id": 0, "bank_name": 1, "account_no": 1})
        doc["bank_display"] = f"{b['bank_name']} ···{str(b.get('account_no',''))[-4:]}" if b else None
    if doc.get("checked_by"):
        u = await db.users.find_one({"id": doc["checked_by"]}, {"_id": 0, "name": 1})
        doc["checked_by_name"] = u["name"] if u else None
    return doc


async def _summary_amount(q, coll, field):
    agg = await coll.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": f"${field}"}}}]).to_list(1)
    return round(agg[0]["t"] if agg else 0, 2)


# ── 1. BILLS ─────────────────────────────────────────────────────────────────
# Canonical: bills.bill_date, grand_total (with tax/discount), excludes site_transfer for P&L
@router.get("/bills")
async def detailed_bills(
    sites:        Optional[str] = None,
    party_ids:    Optional[str] = None,
    bill_types:   Optional[str] = None,  # supplier_bill,subcontractor_bill,labour_bill,staff_claim,office_expense,site_transfer_bill
    checked:      Optional[str] = None,
    date_from:    Optional[str] = None,
    date_to:      Optional[str] = None,
    amount_min:   Optional[float] = None,
    amount_max:   Optional[float] = None,
    keyword:      Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites):     q["site_id"]   = {"$in": pm(sites)}
    if pm(party_ids): q["party_id"]  = {"$in": pm(party_ids)}
    if pm(bill_types):q["bill_type"] = {"$in": pm(bill_types)}
    if checked and checked != "all": q["checked_status"] = checked
    date_q(q, "bill_date", date_from, date_to)
    if amount_min is not None or amount_max is not None:
        q["$or"] = [{"grand_total": {}}, {"total_amount": {}}]
        if amount_min: q.setdefault("grand_total", {})["$gte"] = amount_min
        if amount_max: q.setdefault("grand_total", {})["$lte"] = amount_max
    if keyword:
        q["$or"] = [{"bill_no": {"$regex": keyword, "$options": "i"}},
                    {"remarks": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.bills.count_documents(q)
    docs  = await db.bills.find(q, {"_id": 0}).sort("bill_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, cid, site_map)
        d["bill_type_display"] = (d.get("bill_type") or "").replace("_", " ").title()
    grand = await _summary_amount(q, db.bills, "grand_total")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total,
                        "unchecked_count": await db.bills.count_documents({**q, "checked_status":"unchecked"})}}


# ── 2. PAYMENTS ───────────────────────────────────────────────────────────────
# Canonical: payments.payment_date, amount. party_type in (supplier/labour/staff/subcontractor/lender)
@router.get("/payments")
async def detailed_payments(
    sites:          Optional[str] = None,
    party_ids:      Optional[str] = None,
    party_types:    Optional[str] = None,  # supplier,labour_contractor,subcontractor,staff,lender
    payment_modes:  Optional[str] = None,  # cash,bank,upi,cheque,neft,rtgs
    checked:        Optional[str] = None,
    date_from:      Optional[str] = None,
    date_to:        Optional[str] = None,
    amount_min:     Optional[float] = None,
    amount_max:     Optional[float] = None,
    keyword:        Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites):        q["site_id"]      = {"$in": pm(sites)}
    if pm(party_ids):    q["party_id"]     = {"$in": pm(party_ids)}
    if pm(party_types):  q["party_type"]   = {"$in": pm(party_types)}
    if pm(payment_modes):q["payment_mode"] = {"$in": pm(payment_modes)}
    if checked and checked != "all": q["checked_status"] = checked
    date_q(q, "payment_date", date_from, date_to)
    if amount_min is not None: q.setdefault("amount", {})["$gte"] = amount_min
    if amount_max is not None: q.setdefault("amount", {})["$lte"] = amount_max
    if keyword:
        q["$or"] = [{"payment_no": {"$regex": keyword, "$options": "i"}},
                    {"remarks": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.payments.count_documents(q)
    docs  = await db.payments.find(q, {"_id": 0}).sort("payment_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, cid, site_map)
    grand = await _summary_amount(q, db.payments, "amount")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total,
                        "unchecked_count": await db.payments.count_documents({**q, "checked_status":"unchecked"})}}


# ── 3. GOVT RECEIPTS ──────────────────────────────────────────────────────────
# Canonical: govt_receipts.receipt_date, gross_amount, with TDS/GST/retention
@router.get("/receipts")
async def detailed_receipts(
    sites:      Optional[str] = None,
    checked:    Optional[str] = None,
    date_from:  Optional[str] = None,
    date_to:    Optional[str] = None,
    amount_min: Optional[float] = None,
    amount_max: Optional[float] = None,
    keyword:    Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites): q["site_id"] = {"$in": pm(sites)}
    if checked and checked != "all": q["checked_status"] = checked
    date_q(q, "receipt_date", date_from, date_to)
    if amount_min is not None: q.setdefault("gross_amount", {})["$gte"] = amount_min
    if amount_max is not None: q.setdefault("gross_amount", {})["$lte"] = amount_max
    if keyword:
        q["$or"] = [{"receipt_no": {"$regex": keyword, "$options": "i"}},
                    {"ra_bill_no": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.govt_receipts.count_documents(q)
    docs  = await db.govt_receipts.find(q, {"_id": 0}).sort("receipt_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, cid, site_map)
    agg = await db.govt_receipts.aggregate([
        {"$match": q},
        {"$group": {"_id": None, "gross": {"$sum": "$gross_amount"}, "net": {"$sum": "$net_amount"},
                    "tds": {"$sum": "$tds_deduction"}, "gst": {"$sum": "$gst_deduction"}}}
    ]).to_list(1)
    sm = agg[0] if agg else {}
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": round(sm.get("gross",0),2),
                        "total_net":    round(sm.get("net",0),2),
                        "total_tds":    round(sm.get("tds",0),2),
                        "total_gst":    round(sm.get("gst",0),2),
                        "count": total}}


# ── 4. CHALLANS ───────────────────────────────────────────────────────────────
# Canonical: challans.challan_date, grand_total; types same as bills
@router.get("/challans")
async def detailed_challans(
    sites:          Optional[str] = None,
    party_ids:      Optional[str] = None,
    challan_types:  Optional[str] = None,
    challan_status: Optional[str] = None,  # pending,approved,converted
    checked:        Optional[str] = None,
    date_from:      Optional[str] = None,
    date_to:        Optional[str] = None,
    amount_min:     Optional[float] = None,
    amount_max:     Optional[float] = None,
    keyword:        Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites):           q["site_id"]      = {"$in": pm(sites)}
    if pm(party_ids):       q["party_id"]     = {"$in": pm(party_ids)}
    if pm(challan_types):   q["challan_type"] = {"$in": pm(challan_types)}
    if pm(challan_status):  q["status"]       = {"$in": pm(challan_status)}
    if checked and checked != "all": q["checked_status"] = checked
    date_q(q, "challan_date", date_from, date_to)
    if keyword: q["$or"] = [{"challan_no": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.challans.count_documents(q)
    docs  = await db.challans.find(q, {"_id": 0}).sort("challan_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, cid, site_map)
    grand = await db.challans.aggregate([
        {"$match": q},
        {"$group": {"_id": None, "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
    ]).to_list(1)
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": round(grand[0]["t"] if grand else 0, 2), "count": total}}


# ── 5. TOTAL EXPENSE (mapped to Other Expenses sidebar module) ─────────────────
# Canonical: aggregates ALL expense types matching the Other Expenses sidebar
@router.get("/total-expense")
async def detailed_total_expense(
    sites:          Optional[str] = None,
    expense_types:  Optional[str] = None,  # daily_kharch,salary,roznamcha,p2_commission,loan_interest,bg_charges
    date_from:      Optional[str] = None,
    date_to:        Optional[str] = None,
    amount_min:     Optional[float] = None,
    amount_max:     Optional[float] = None,
    keyword:        Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    """Aggregates ALL expense types — matches sidebar Other Expenses module exactly."""
    cid = user["company_id"]
    site_map = await build_site_map(cid)
    s_ids = pm(sites)
    e_types = pm(expense_types) or ["daily_kharch","salary","roznamcha","p2_commission","loan_interest","bg_charges"]

    all_rows = []

    # Daily Kharch (non-salary expenses)
    if "daily_kharch" in e_types:
        dkq = {"company_id": cid, "expense_type": {"$ne": "salary"}}
        if s_ids: dkq["site_id"] = {"$in": s_ids}
        date_q(dkq, "expense_date", date_from, date_to)
        docs = await db.expenses.find(dkq, {"_id": 0}).to_list(10000)
        for d in docs:
            d["expense_module"] = "Daily Kharch"
            d["expense_date_display"] = d.get("expense_date","")
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            all_rows.append(d)

    # Salary — from Salary Module (salary_payments + site_allocations)
    if "salary" in e_types:
        sal_pmt_q2: dict = {"company_id": cid}
        date_q(sal_pmt_q2, "payment_date", date_from, date_to)
        sal_pmts2 = await db.salary_payments.find(
            sal_pmt_q2, {"_id": 0, "id": 1, "pay_no": 1, "staff_id": 1, "staff_name": 1,
                         "amount": 1, "payment_date": 1, "month": 1, "payment_mode": 1}
        ).to_list(10000)
        # Build staff site allocation map
        staff_ids2 = {p["staff_id"] for p in sal_pmts2 if p.get("staff_id")}
        staff_alloc2: dict = {}
        if staff_ids2:
            sd = await db.salary_staff.find(
                {"id": {"$in": list(staff_ids2)}, "company_id": cid},
                {"_id": 0, "id": 1, "site_allocations": 1}
            ).to_list(500)
            staff_alloc2 = {s["id"]: s.get("site_allocations", []) for s in sd}
        for pmt in sal_pmts2:
            allocs = staff_alloc2.get(pmt.get("staff_id",""), [])
            # Apply site filter if requested
            if s_ids and allocs:
                allocs = [a for a in allocs if a.get("site_id") in s_ids]
                if not allocs:
                    continue
            # Determine primary site
            primary_site = allocs[0].get("site_id","") if allocs else ""
            d = {**pmt, "expense_module": "Salary", "expense_date": pmt.get("payment_date",""),
                 "site_name": site_map.get(primary_site, "Company Level"), "amount": pmt.get("amount",0)}
            all_rows.append(d)

    # Roznamcha/Wallet
    if "roznamcha" in e_types:
        rozq = {"company_id": cid}
        if s_ids: rozq["site_id"] = {"$in": s_ids}
        docs = await db.roznamcha_expenses.find(rozq, {"_id": 0}).to_list(10000)
        for d in docs:
            ed = d.get("entry_date") or d.get("expense_date","")
            if date_from and ed < date_from: continue
            if date_to   and ed > date_to:   continue
            d["expense_module"] = "Roznamcha"
            d["expense_date"] = ed
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            all_rows.append(d)

    # P2 Commission
    if "p2_commission" in e_types:
        p2q = {"company_id": cid}
        if s_ids: p2q["site_id"] = {"$in": s_ids}
        date_q(p2q, "deal_date", date_from, date_to)
        docs = await db.p2_deals.find(p2q, {"_id": 0}).to_list(10000)
        for d in docs:
            d["expense_module"] = "P2 Commission"
            d["amount"] = d.get("commission_amount", 0)
            d["expense_date"] = d.get("deal_date","")
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            all_rows.append(d)

    # Loan Interest (company-level, accrued from schedule)
    if "loan_interest" in e_types:
        loan_ids = [l["id"] for l in await db.loans_v2.find({"company_id": cid, "status":"active"}, {"_id":0,"id":1}).to_list(500)]
        if loan_ids:
            schq = {"loan_id": {"$in": loan_ids}}
            date_q(schq, "period_end_date", date_from, date_to)
            docs = await db.loan_schedule_v2.find(schq, {"_id": 0}).to_list(10000)
            for d in docs:
                d["expense_module"] = "Loan Interest"
                d["amount"] = d.get("interest_due_final", 0)
                d["expense_date"] = d.get("period_end_date","")
                d["site_name"] = "Company Level"
                all_rows.append(d)

    # BG Charges
    if "bg_charges" in e_types:
        bgq = {"company_id": cid}
        date_q(bgq, "charge_date", date_from, date_to)
        docs = await db.bg_expenses.find(bgq, {"_id": 0}).to_list(10000)
        for d in docs:
            d["expense_module"] = "BG Charges"
            d["expense_date"] = d.get("charge_date","")
            d["site_name"] = "Company Level"
            all_rows.append(d)

    # Amount filter + keyword filter
    if amount_min is not None: all_rows = [r for r in all_rows if (r.get("amount",0) or 0) >= amount_min]
    if amount_max is not None: all_rows = [r for r in all_rows if (r.get("amount",0) or 0) <= amount_max]
    if keyword: all_rows = [r for r in all_rows if keyword.lower() in str(r).lower()]

    # Sort by expense_date desc
    all_rows.sort(key=lambda x: x.get("expense_date",""), reverse=True)
    total = len(all_rows)
    docs  = all_rows[(page-1)*limit : page*limit]
    total_amt = round(sum(r.get("amount",0) or 0 for r in all_rows), 2)

    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": total_amt, "count": total}}


# ── 6. ROZNAMCHA / WALLET (maps to Roznamcha sidebar module) ─────────────────
@router.get("/roznamcha")
async def detailed_roznamcha(
    sites:      Optional[str] = None,
    categories: Optional[str] = None,
    date_from:  Optional[str] = None,
    date_to:    Optional[str] = None,
    amount_min: Optional[float] = None,
    amount_max: Optional[float] = None,
    keyword:    Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites):      q["site_id"]  = {"$in": pm(sites)}
    if pm(categories): q["category"] = {"$in": pm(categories)}
    all_docs = await db.roznamcha_expenses.find(q, {"_id": 0}).to_list(50000)
    # Date filter on entry_date or expense_date
    if date_from or date_to:
        def dr(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        all_docs = [d for d in all_docs if dr(d)]
    if amount_min is not None: all_docs = [d for d in all_docs if (d.get("amount",0) or 0) >= amount_min]
    if amount_max is not None: all_docs = [d for d in all_docs if (d.get("amount",0) or 0) <= amount_max]
    if keyword: all_docs = [d for d in all_docs if keyword.lower() in str(d.get("paid_to","")).lower() or keyword.lower() in str(d.get("category","")).lower()]
    all_docs.sort(key=lambda d: d.get("entry_date") or d.get("expense_date",""), reverse=True)
    total = len(all_docs)
    site_map = await build_site_map(cid)
    docs = all_docs[(page-1)*limit : page*limit]
    for d in docs: d["site_name"] = site_map.get(d.get("site_id",""), "—")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": round(sum(d.get("amount",0) for d in all_docs),2), "count": total}}


# ── 7. SALARY PAYMENTS (maps to Salary module) ───────────────────────────────
# Canonical: salary_payments.payment_date, amount; staff from salary_staff
@router.get("/salary-payments")
async def detailed_salary_payments(
    staff_ids:    Optional[str] = None,
    month:        Optional[str] = None,    # YYYY-MM to filter by salary month
    payment_modes:Optional[str] = None,
    date_from:    Optional[str] = None,
    date_to:      Optional[str] = None,
    keyword:      Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(staff_ids):     q["staff_id"]     = {"$in": pm(staff_ids)}
    if pm(payment_modes): q["payment_mode"] = {"$in": pm(payment_modes)}
    if month:
        q["salary_month"] = {"$regex": f"^{month}", "$options": "i"}
    date_q(q, "payment_date", date_from, date_to)
    if keyword: q["$or"] = [{"payment_no": {"$regex": keyword, "$options": "i"}}]

    total = await db.salary_payments.count_documents(q)
    docs  = await db.salary_payments.find(q, {"_id": 0}).sort("payment_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    # Enrich staff names
    staff_ids_in = {d.get("staff_id") for d in docs if d.get("staff_id")}
    staff_map = {}
    if staff_ids_in:
        stf = await db.salary_staff.find({"id": {"$in": list(staff_ids_in)}}, {"_id": 0, "id": 1, "name": 1, "designation": 1}).to_list(500)
        staff_map = {s["id"]: s for s in stf}
    for d in docs:
        sf = staff_map.get(d.get("staff_id",""))
        if sf:
            d["staff_name"]   = sf.get("name","")
            d["designation"]  = sf.get("designation","")
    grand = await _summary_amount(q, db.salary_payments, "amount")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total}}


# ── 8. OTHER INCOME (maps to Income from Other Source sidebar) ───────────────
# Canonical: other_income.income_date, total_amount, income_source
@router.get("/other-income")
async def detailed_other_income(
    sites:          Optional[str] = None,
    income_sources: Optional[str] = None,  # fd_interest,rental,consultation,service,other
    date_from:      Optional[str] = None,
    date_to:        Optional[str] = None,
    amount_min:     Optional[float] = None,
    amount_max:     Optional[float] = None,
    keyword:        Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites):          q["site_id"]      = {"$in": pm(sites)}
    if pm(income_sources): q["income_source"]= {"$in": pm(income_sources)}
    date_q(q, "income_date", date_from, date_to)
    if amount_min is not None: q.setdefault("total_amount", {})["$gte"] = amount_min
    if amount_max is not None: q.setdefault("total_amount", {})["$lte"] = amount_max
    if keyword: q["$or"] = [{"description": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.other_income.count_documents(q)
    docs  = await db.other_income.find(q, {"_id": 0}).sort("income_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        d["site_name"] = site_map.get(d.get("site_id",""), "—")
        d["income_source_display"] = (d.get("income_source") or "").replace("_"," ").title()
    grand = await _summary_amount(q, db.other_income, "total_amount")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total}}


# ── 9. SITE TRANSFERS (maps to Site Transfers sidebar module) ─────────────────
# Canonical: site_transfers_v2.transfer_date, total_amount; from/to site
@router.get("/site-transfers")
async def detailed_site_transfers(
    source_sites: Optional[str] = None,       # from-site filter
    dest_sites:   Optional[str] = None,        # to-site filter
    any_sites:    Optional[str] = None,        # any site (from or to)
    statuses:     Optional[str] = None,        # pending,approved,completed,rejected
    date_from:    Optional[str] = None,
    date_to:      Optional[str] = None,
    amount_min:   Optional[float] = None,
    amount_max:   Optional[float] = None,
    keyword:      Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(source_sites): q["source_site_id"]      = {"$in": pm(source_sites)}
    if pm(dest_sites):   q["destination_site_id"] = {"$in": pm(dest_sites)}
    if pm(any_sites) and not pm(source_sites) and not pm(dest_sites):
        q["$or"] = [{"source_site_id": {"$in": pm(any_sites)}},
                    {"destination_site_id": {"$in": pm(any_sites)}}]
    if pm(statuses):     q["status"] = {"$in": pm(statuses)}
    date_q(q, "transfer_date", date_from, date_to)
    if amount_min is not None: q.setdefault("total_amount", {})["$gte"] = amount_min
    if amount_max is not None: q.setdefault("total_amount", {})["$lte"] = amount_max
    if keyword: q["$or"] = [{"transfer_no": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.site_transfers_v2.count_documents(q)
    docs  = await db.site_transfers_v2.find(q, {"_id": 0}).sort("transfer_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        d["source_site_name"]      = site_map.get(d.get("source_site_id",""), "—")
        d["destination_site_name"] = site_map.get(d.get("destination_site_id",""), "—")
    grand = await _summary_amount(q, db.site_transfers_v2, "total_amount")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total}}


# ── 10. P2 DEALS (maps to P2 module) ─────────────────────────────────────────
# Canonical: p2_deals.deal_date, bill_amount, commission_amount, pending_amount
@router.get("/p2-deals")
async def detailed_p2_deals(
    sites:     Optional[str] = None,
    party_ids: Optional[str] = None,
    statuses:  Optional[str] = None,
    txn_type:  Optional[str] = None,   # deals | receipts | expenses (default: deals)
    date_from: Optional[str] = None,
    date_to:   Optional[str] = None,
    keyword:   Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    """P2 module — deals, receipts, and expenses with sub-type filter."""
    cid = user["company_id"]
    site_map = await build_site_map(cid)
    s_ids = pm(sites)

    # Sub-type: deals / receipts / expenses
    sub = (txn_type or "deals").strip().lower()

    if sub == "receipts":
        q = {"company_id": cid}
        if s_ids: q["site_id"] = {"$in": s_ids}
        if pm(party_ids): q["party_id"] = {"$in": pm(party_ids)}
        date_q(q, "receipt_date", date_from, date_to)
        if keyword: q["$or"] = [{"receipt_no": {"$regex": keyword, "$options": "i"}}]
        total = await db.p2_receipts.count_documents(q)
        docs  = await db.p2_receipts.find(q, {"_id": 0}).sort("receipt_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
        for d in docs:
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            d["txn_type_display"] = "P2 Receipt"
        grand = await _summary_amount(q, db.p2_receipts, "amount_received")
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": grand, "count": total, "sub_type": "receipts"}}

    elif sub == "expenses":
        q = {"company_id": cid}
        if s_ids: q["site_id"] = {"$in": s_ids}
        date_q(q, "expense_date", date_from, date_to)
        if keyword: q["$or"] = [{"description": {"$regex": keyword, "$options": "i"}}]
        total = await db.p2_expenses.count_documents(q)
        docs  = await db.p2_expenses.find(q, {"_id": 0}).sort("expense_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
        for d in docs:
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            d["txn_type_display"] = "P2 Expense"
        grand = await _summary_amount(q, db.p2_expenses, "amount")
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": grand, "count": total, "sub_type": "expenses"}}

    else:  # default: deals
        q = {"company_id": cid}
        if s_ids: q["site_id"] = {"$in": s_ids}
        if pm(party_ids): q["party_id"] = {"$in": pm(party_ids)}
        if pm(statuses):  q["status"]   = {"$in": pm(statuses)}
        date_q(q, "deal_date", date_from, date_to)
        if keyword: q["$or"] = [{"deal_no": {"$regex": keyword, "$options": "i"}},
                                  {"party_name": {"$regex": keyword, "$options": "i"}}]
        total = await db.p2_deals.count_documents(q)
        docs  = await db.p2_deals.find(q, {"_id": 0}).sort("deal_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
        for d in docs:
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
        agg = await db.p2_deals.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "tb": {"$sum": "$bill_amount"}, "tc": {"$sum": "$commission_amount"},
                        "tp": {"$sum": "$pending_amount"}, "tr": {"$sum": "$received_total"}}}
        ]).to_list(1)
        sm = agg[0] if agg else {}
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": round(sm.get("tb",0),2), "total_commission": round(sm.get("tc",0),2),
                             "total_pending": round(sm.get("tp",0),2), "total_received": round(sm.get("tr",0),2),
                             "count": total, "sub_type": "deals"}}


# ── LOANS (sidebar Loans module — loans_v2 system) ────────────────────────────
@router.get("/loans")
async def detailed_loans(
    loan_ids:   Optional[str] = None,   # filter by specific loan IDs
    statuses:   Optional[str] = None,   # active,closed
    txn_type:   Optional[str] = None,   # loans | disbursements | payments | schedule
    date_from:  Optional[str] = None,
    date_to:    Optional[str] = None,
    keyword:    Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    """Loans module — master, disbursements, repayments, interest schedule."""
    cid = user["company_id"]
    sub = (txn_type or "loans").strip().lower()

    # Build lender name map
    async def lender_name(loan):
        if loan.get("lender_party_id"):
            p = await db.parties.find_one({"id": loan["lender_party_id"]}, {"_id": 0, "name": 1})
            return p["name"] if p else "Party"
        if loan.get("lender_bank_id"):
            b = await db.bank_accounts.find_one({"id": loan["lender_bank_id"]}, {"_id": 0, "bank_name": 1})
            return b["bank_name"] if b else "Bank"
        return "Unknown"

    if sub == "disbursements":
        # Get loan IDs in scope
        lq = {"company_id": cid}
        if pm(statuses): lq["status"] = {"$in": pm(statuses)}
        loans = await db.loans_v2.find(lq, {"_id": 0, "id": 1}).to_list(500)
        ids = pm(loan_ids) or [l["id"] for l in loans]
        q = {"loan_id": {"$in": ids}}
        date_q(q, "date", date_from, date_to)
        total = await db.loan_disbursements_v2.count_documents(q)
        docs  = await db.loan_disbursements_v2.find(q, {"_id": 0}).sort("date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
        grand = await _summary_amount(q, db.loan_disbursements_v2, "amount")
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": grand, "count": total, "sub_type": "disbursements"}}

    elif sub == "payments":
        lq = {"company_id": cid}
        if pm(statuses): lq["status"] = {"$in": pm(statuses)}
        loans = await db.loans_v2.find(lq, {"_id": 0, "id": 1}).to_list(500)
        ids = pm(loan_ids) or [l["id"] for l in loans]
        q = {"loan_id": {"$in": ids}}
        date_q(q, "date", date_from, date_to)
        total = await db.loan_payments_v2.count_documents(q)
        docs  = await db.loan_payments_v2.find(q, {"_id": 0}).sort("date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
        agg = await db.loan_payments_v2.aggregate([{"$match": q}, {"$group": {"_id": None, "tp": {"$sum": "$amount_total"}, "ti": {"$sum": "$allocation_interest"}, "tpr": {"$sum": "$allocation_principal"}}}]).to_list(1)
        sm = agg[0] if agg else {}
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": round(sm.get("tp",0),2), "total_interest": round(sm.get("ti",0),2),
                             "total_principal": round(sm.get("tpr",0),2), "count": total, "sub_type": "payments"}}

    elif sub == "schedule":
        lq = {"company_id": cid}
        if pm(statuses): lq["status"] = {"$in": pm(statuses)}
        loans = await db.loans_v2.find(lq, {"_id": 0, "id": 1}).to_list(500)
        ids = pm(loan_ids) or [l["id"] for l in loans]
        q: dict = {"loan_id": {"$in": ids}}
        date_q(q, "period_end_date", date_from, date_to)
        if keyword: q["status"] = {"$regex": keyword, "$options": "i"}
        total = await db.loan_schedule_v2.count_documents(q)
        docs  = await db.loan_schedule_v2.find(q, {"_id": 0}).sort("period_end_date", 1).skip((page-1)*limit).limit(limit).to_list(limit)
        agg = await db.loan_schedule_v2.aggregate([{"$match": q}, {"$group": {"_id": None, "ta": {"$sum": "$interest_due_final"}, "tp": {"$sum": "$interest_paid"}}}]).to_list(1)
        sm = agg[0] if agg else {}
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": round(sm.get("ta",0),2), "total_paid": round(sm.get("tp",0),2), "count": total, "sub_type": "schedule"}}

    else:  # default: loan master
        q = {"company_id": cid}
        if pm(statuses): q["status"] = {"$in": pm(statuses)}
        if keyword: q["$or"] = [{"id": {"$regex": keyword, "$options": "i"}}]
        total = await db.loans_v2.count_documents(q)
        docs  = await db.loans_v2.find(q, {"_id": 0}).sort("start_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
        for d in docs:
            d["lender_name"] = await lender_name(d)
            # Add summary from schedule
            sched = await db.loan_schedule_v2.aggregate([
                {"$match": {"loan_id": d["id"]}},
                {"$group": {"_id": None, "total_accrued": {"$sum": "$interest_due_final"}, "total_paid": {"$sum": "$interest_paid"}, "periods": {"$sum": 1}}}
            ]).to_list(1)
            if sched:
                d["total_interest_accrued"] = round(sched[0].get("total_accrued",0),2)
                d["total_interest_paid"]    = round(sched[0].get("total_paid",0) or 0, 2)
                d["schedule_periods"]       = sched[0].get("periods",0)
        agg = await db.loans_v2.aggregate([{"$match": q}, {"$group": {"_id": None, "tl": {"$sum": "$loan_amount"}}}]).to_list(1)
        grand = agg[0]["tl"] if agg else 0
        return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
                "summary": {"total_amount": round(grand,2), "count": total, "sub_type": "loans"}}


# ── FD / BG (from fd_bg module) ───────────────────────────────────────────────
@router.get("/fd-bg")
async def detailed_fd_bg(
    instrument_type: Optional[str] = None,  # fd | bg | all
    statuses:       Optional[str] = None,   # ACTIVE,MATURED,CLOSED for FD; ACTIVE,EXPIRED,ENCASHED for BG
    sites:          Optional[str] = None,
    date_from:      Optional[str] = None,
    date_to:        Optional[str] = None,
    keyword:        Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    """FD and BG instruments from the FD/BG module."""
    cid = user["company_id"]
    site_map = await build_site_map(cid)
    s_ids    = pm(sites)
    itype    = (instrument_type or "all").strip().lower()
    all_rows = []

    if itype in ("fd", "all"):
        q = {"company_id": cid}
        if pm(statuses): q["status"] = {"$in": pm(statuses)}
        if s_ids: q["site_id"] = {"$in": s_ids}
        date_q(q, "start_date", date_from, date_to)
        if keyword: q["$or"] = [{"fd_no": {"$regex": keyword, "$options": "i"}}, {"bank_name": {"$regex": keyword, "$options": "i"}}]
        fds = await db.fd_master.find(q, {"_id": 0}).sort("start_date", -1).to_list(5000)
        for d in fds:
            d["instrument_type"] = "FD"
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            d["amount"] = d.get("principal_amount", 0)
        all_rows.extend(fds)

    if itype in ("bg", "all"):
        q = {"company_id": cid}
        if pm(statuses): q["status"] = {"$in": pm(statuses)}
        if s_ids: q["site_id"] = {"$in": s_ids}
        date_q(q, "issue_date", date_from, date_to)
        if keyword: q["$or"] = [{"bg_no": {"$regex": keyword, "$options": "i"}}, {"bank_name": {"$regex": keyword, "$options": "i"}}, {"beneficiary": {"$regex": keyword, "$options": "i"}}]
        bgs = await db.bg_master.find(q, {"_id": 0}).sort("issue_date", -1).to_list(5000)
        for d in bgs:
            d["instrument_type"] = "BG"
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            d["amount"] = d.get("bg_amount", 0)
        all_rows.extend(bgs)

    # Sort by date desc (use start_date or issue_date)
    all_rows.sort(key=lambda d: d.get("start_date") or d.get("issue_date",""), reverse=True)
    total = len(all_rows)
    docs  = all_rows[(page-1)*limit : page*limit]
    fd_total  = sum(d.get("principal_amount",0) for d in all_rows if d["instrument_type"]=="FD")
    bg_total  = sum(d.get("bg_amount",0)        for d in all_rows if d["instrument_type"]=="BG")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": round(fd_total+bg_total,2), "fd_total": round(fd_total,2),
                        "bg_total": round(bg_total,2), "count": total}}


# ── 11. INVENTORY TRANSACTIONS (maps to Inventory module) ────────────────────
# Canonical: stock_transactions.txn_date, total_amount; types: GRN/Consumption/Transfer/Adjustment
@router.get("/inventory-transactions")
async def detailed_inventory_transactions(
    sites:     Optional[str] = None,
    item_ids:  Optional[str] = None,
    txn_types: Optional[str] = None,  # GRN,Consumption,Transfer,Adjustment
    date_from: Optional[str] = None,
    date_to:   Optional[str] = None,
    keyword:   Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if pm(sites):     q["site_id"]     = {"$in": pm(sites)}
    if pm(item_ids):  q["item_id"]     = {"$in": pm(item_ids)}
    if pm(txn_types): q["txn_type"]    = {"$in": pm(txn_types)}
    date_q(q, "txn_date", date_from, date_to)
    if keyword: q["$or"] = [{"txn_no": {"$regex": keyword, "$options": "i"}},
                             {"item_name": {"$regex": keyword, "$options": "i"}}]

    site_map = await build_site_map(cid)
    total = await db.stock_transactions.count_documents(q)
    docs  = await db.stock_transactions.find(q, {"_id": 0}).sort("txn_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        d["site_name"] = site_map.get(d.get("site_id",""), "—")
    grand = await _summary_amount(q, db.stock_transactions, "total_amount")
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total}}


# ── FILTER OPTIONS — dynamic lists for frontend dropdowns ─────────────────────

@router.get("/filter-options/party-types")
async def party_type_options(
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Returns party list for a given type — used to populate party filter dropdowns."""
    cid = user["company_id"]
    q = {"company_id": cid, "status": "active"}
    if party_type: q["party_type"] = party_type
    parties = await db.parties.find(q, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).sort("name", 1).to_list(2000)
    return {"parties": parties}


@router.get("/filter-options/expense-categories")
async def expense_categories_options(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    cats = await db.expenses.distinct("category", {"company_id": cid})
    return {"categories": sorted([c for c in cats if c])}


@router.get("/filter-options/income-sources")
async def income_source_options(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    srcs = await db.other_income.distinct("income_source", {"company_id": cid})
    return {"sources": sorted([s for s in srcs if s])}


@router.get("/filter-options/staff")
async def staff_options(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    staff = await db.salary_staff.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1, "designation": 1}).sort("name", 1).to_list(1000)
    return {"staff": staff}


@router.get("/filter-options/items")
async def item_options(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    items = await db.items.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "unit": 1}).sort("name", 1).to_list(1000)
    return {"items": items}


@router.get("/filter-options/roznamcha-categories")
async def roznamcha_categories(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    cats = await db.roznamcha_expenses.distinct("category", {"company_id": cid})
    return {"categories": sorted([c for c in cats if c])}


# ── CATALOG ───────────────────────────────────────────────────────────────────

@router.get("/catalog")
async def detailed_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 13,
        "section_name": "Detailed Transaction Reports",
        "reports": [
            # Core Financial
            {"id": "bills",          "name": "Bills",             "group": "Core Financial", "endpoint": "/bills",       "description": "Every bill — supplier, subcon, labour, staff. Full line items, GST, party details"},
            {"id": "payments",       "name": "Payments",          "group": "Core Financial", "endpoint": "/payments",    "description": "Every payment — party, mode, bank, amount. Filter by party type"},
            {"id": "receipts",       "name": "Govt Receipts",     "group": "Core Financial", "endpoint": "/receipts",    "description": "Govt receipts — gross, TDS, GST, retention, net cheque"},
            {"id": "challans",       "name": "Challans",          "group": "Core Financial", "endpoint": "/challans",    "description": "Delivery challans with line items, party, conversion status"},
            # Expense Modules
            {"id": "other-expenses",  "name": "Other Expenses",    "group": "Expenses",       "endpoint": "/total-expense", "description": "All expense types — DK + Salary + Roznamcha + P2 + Loan Interest + BG (matches sidebar Other Expenses module)"},
            {"id": "roznamcha",      "name": "Roznamcha / Wallet","group": "Expenses",       "endpoint": "/roznamcha",   "description": "Wallet expense entries — wallet, site, category, paid to"},
            {"id": "salary-payments","name": "Salary Payments",   "group": "Expenses",       "endpoint": "/salary-payments","description": "Staff salary payments — staff, month, mode, amount"},
            # Income
            {"id": "other-income",   "name": "Other Income",      "group": "Income",         "endpoint": "/other-income","description": "Other income — FD interest, rental, consultation, service"},
            # Operations
            {"id": "site-transfers", "name": "Site Transfers",    "group": "Operations",     "endpoint": "/site-transfers","description": "Material transfers between sites — from site, to site, items, value"},
            {"id": "p2-deals",       "name": "P2 Deals",          "group": "Operations",     "endpoint": "/p2-deals",    "description": "P2 deal register with receipts and expenses — bill, commission, received, pending"},
            {"id": "loans",          "name": "Loans",             "group": "Finance",        "endpoint": "/loans",       "description": "Loan master, disbursements, repayments and interest schedule (sidebar Loans module)"},
            {"id": "fd-bg",          "name": "FD / BG",           "group": "Finance",        "endpoint": "/fd-bg",       "description": "Fixed deposits and bank guarantees — maturity, interest, linked BG"},
            # Inventory
            {"id": "inventory-transactions","name":"Inventory Transactions","group":"Inventory","endpoint":"/inventory-transactions","description":"Stock movements — GRN inward, consumption, transfers, adjustments"},
        ]
    }

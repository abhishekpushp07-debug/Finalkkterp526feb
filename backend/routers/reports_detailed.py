"""
Detailed Reports Router — Full transaction views for every ERP module.
Canonical logic reference: /app/memory/canonical_logic.md
Each endpoint maps exactly to its ERP module (sidebar) with proper filters.
"""
import re
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from deps import db, get_current_user

router = APIRouter(prefix="/api/detailed-reports", tags=["Detailed Reports"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def pm(val):
    """Parse comma-separated string into list."""
    if not val or not val.strip(): return []
    return [v.strip() for v in val.split(",") if v.strip()]


def scoped_sites(user, sites):
    """Requested sites within the actor's own sites (403 outside them); site-only actors default to their sites."""
    from transaction_queries import site_scope
    return site_scope(user, ",".join(pm(sites)) or None).get("site_id", {}).get("$in", [])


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
    if scoped_sites(user, sites): q["site_id"] = {"$in": scoped_sites(user, sites)}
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
    if scoped_sites(user, sites): q["site_id"] = {"$in": scoped_sites(user, sites)}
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
    from receipt_reports import receipt_report
    from financial_report_common import detailed
    return detailed(await receipt_report(user, date_from, date_to, sites, checked=checked,
        minimum=amount_min, maximum=amount_max, keyword=keyword), page, limit)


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
    if scoped_sites(user, sites): q["site_id"] = {"$in": scoped_sites(user, sites)}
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
    s_ids = scoped_sites(user, sites)
    from access_control.salary_scope import restricted_salary_sites, salary_payment_pipeline
    restricted = bool(restricted_salary_sites(user))
    e_types = pm(expense_types) or ["daily_kharch","salary","roznamcha","p2_commission","loan_interest","bg_charges"]

    all_rows = []

    # Daily Kharch (non-salary expenses)
    if "daily_kharch" in e_types:
        dkq = {"company_id": cid, "expense_type": {"$ne": "salary"}}
        if s_ids: dkq["site_id"] = {"$in": s_ids}
        date_q(dkq, "expense_date", date_from, date_to)
        docs = await db.expenses.find(dkq, {"_id": 0}).to_list(None)
        for d in docs:
            d["expense_module"] = "Daily Kharch"
            d["expense_date_display"] = d.get("expense_date","")
            d["site_name"] = site_map.get(d.get("site_id",""), "—")
            all_rows.append(d)

    # Salary — from Salary Module (salary_payments + site_allocations)
    if "salary" in e_types:
        sal_pmt_q2: dict = {"company_id": cid}
        date_q(sal_pmt_q2, "payment_date", date_from, date_to)
        sal_pmts2 = await db.salary_payments.aggregate(salary_payment_pipeline(user, sal_pmt_q2, share=True) + [{"$project": {
            "_id": 0, "id": 1, "pay_no": 1, "staff_id": 1, "staff_name": 1,
            "amount": 1, "payment_date": 1, "month": 1, "payment_mode": 1}}]).to_list(None)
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
            amount = pmt.get("amount", 0)
            # Apply site filter if requested: the selected sites' share, never the whole multi-site payment
            if s_ids and allocs:
                from routers.other_expenses import salary_site_shares
                shares = salary_site_shares(amount, allocs)
                allocs = [a for a in allocs if a.get("site_id") in s_ids]
                if not allocs:
                    continue
                amount = round(sum(v for k, v in shares.items() if k in s_ids), 2)
            # Determine primary site
            primary_site = allocs[0].get("site_id","") if allocs else ""
            d = {**pmt, "expense_module": "Salary", "expense_date": pmt.get("payment_date",""),
                 "site_name": site_map.get(primary_site, "Company Level"), "amount": amount}
            all_rows.append(d)

    # Roznamcha/Wallet
    if "roznamcha" in e_types:
        rozq = {"company_id": cid}
        if s_ids: rozq["site_id"] = {"$in": s_ids}
        docs = await db.roznamcha_expenses.find(rozq, {"_id": 0}).to_list(None)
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
        from p2_reporting import commission_postings
        for d in await commission_postings(user, date_from, date_to, s_ids or None):
            all_rows.append({"id": d["id"], "deal_no": d["deal_ref"], "counterparty_name": d["party"], "expense_module": "P2 Commission",
                             "description": d["event"], "amount": d["commission_amount"], "expense_date": d["date"],
                             "site_id": d["site_id"], "site_name": site_map.get(d["site_id"], "—")})

    # Loan Interest (company-level, accrued from schedule)
    if "loan_interest" in e_types:
        loan_q = {"company_id": cid, "status": "active", **({"site_id": {"$in": s_ids}} if restricted else {})}
        loan_ids = [l["id"] for l in await db.loans_v2.find(loan_q, {"_id":0,"id":1}).to_list(500)]
        if loan_ids:
            schq = {"loan_id": {"$in": loan_ids}}
            date_q(schq, "period_end_date", date_from, date_to)
            docs = await db.loan_schedule_v2.find(schq, {"_id": 0}).to_list(None)
            for d in docs:
                d["expense_module"] = "Loan Interest"
                d["amount"] = d.get("interest_due_final", 0)
                d["expense_date"] = d.get("period_end_date","")
                d["site_name"] = "Company Level"
                all_rows.append(d)

    # BG Charges
    if "bg_charges" in e_types:
        bgq = {"company_id": cid, **({"site_id": {"$in": s_ids}} if restricted else {})}
        date_q(bgq, "charge_date", date_from, date_to)
        docs = await db.bg_expenses.find(bgq, {"_id": 0}).to_list(None)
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
    if scoped_sites(user, sites): q["site_id"] = {"$in": scoped_sites(user, sites)}
    if pm(categories): q["category"] = {"$in": pm(categories)}
    all_docs = await db.roznamcha_expenses.find(q, {"_id": 0}).to_list(None)
    # Date filter on entry_date or expense_date
    if date_from or date_to:
        def dr(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        all_docs = [d for d in all_docs if dr(d)]
    if amount_min is not None: all_docs = [d for d in all_docs if (d.get("amount",0) or 0) >= amount_min]
    if amount_max is not None: all_docs = [d for d in all_docs if (d.get("amount",0) or 0) <= amount_max]
    if keyword: all_docs = [d for d in all_docs if keyword.lower() in " ".join(str(d.get(k) or "") for k in ("paid_to", "category", "purpose")).lower()]
    all_docs.sort(key=lambda d: d.get("entry_date") or d.get("expense_date",""), reverse=True)
    total = len(all_docs)
    site_map = await build_site_map(cid)
    docs = all_docs[(page-1)*limit : page*limit]
    entry_nos = {e["id"]: e.get("entry_no") for e in await db.roznamcha_entries.find(
        {"company_id": cid, "id": {"$in": [d.get("roznamcha_entry_id") for d in docs]}}, {"_id": 0, "id": 1, "entry_no": 1}).to_list(None)}
    for d in docs:
        d["site_name"] = site_map.get(d.get("site_id",""), "—")
        d["entry_no"] = entry_nos.get(d.get("roznamcha_entry_id"))
        d["kind"] = "reversal" if d.get("reverses_expense_id") else "expense"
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
    site_ids:     Optional[str] = None,
    sites:        Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    requested = pm(site_ids or sites)
    if pm(staff_ids):     q["staff_id"]     = {"$in": pm(staff_ids)}
    if pm(payment_modes): q["payment_mode"] = {"$in": pm(payment_modes)}
    if month:
        # The earning month lives on the payslip (or the arrears opening), never on the payout row.
        if not re.fullmatch(r"\d{4}-\d{2}", month):
            raise HTTPException(422, "Month must be YYYY-MM")
        slip_ids = await db.salary_slips.distinct("id", {"company_id": cid, "month": month})
        opening_ids = await db.opening_balances.distinct("id", {"company_id": cid, "kind": "salary_arrears", "effective_date": {"$regex": f"^{month}"}})
        q["slip_id"] = {"$in": slip_ids + opening_ids}
    date_q(q, "payment_date", date_from, date_to)
    if keyword: q["$or"] = [{"payment_no": {"$regex": re.escape(keyword), "$options": "i"}}]

    from access_control.salary_scope import salary_payment_pipeline
    from payment_sources import running_payout_split
    visible = salary_payment_pipeline(user, q, requested=",".join(requested) if requested else None)

    async def site_shares(rows):
        """Selected sites' paise of each payout on its slip's running paid total (as the salary ledgers/reports)."""
        slip_ids = list({r.get("slip_id") for r in rows})
        every = await db.salary_payments.find({"company_id": cid, "slip_id": {"$in": slip_ids}},
            {"_id": 0, "id": 1, "slip_id": 1, "amount": 1, "payment_date": 1, "created_at": 1, "site_costs": 1, "site_id": 1}).to_list(50000)
        parts = {}
        for slip_id in slip_ids:
            mine = [{**r, "site_costs": r.get("site_costs") or [{"site_id": r.get("site_id"), "allocation_pct": 100}]} for r in every if r.get("slip_id") == slip_id]
            parts.update(running_payout_split(mine))
        return {r["id"]: round(sum(v for site, v in parts.get(r["id"], []) if site in requested), 2) for r in rows}
    counted = await db.salary_payments.aggregate(visible + [{"$count": "n"}]).to_list(1)
    total = counted[0]["n"] if counted else 0
    docs  = await db.salary_payments.aggregate(visible + [{"$sort": {"payment_date": -1, "id": -1}}, {"$skip": (page-1)*limit},
                                                         {"$limit": limit}, {"$project": {"_id": 0}}]).to_list(limit)
    # Enrich staff names
    staff_ids_in = {d.get("staff_id") for d in docs if d.get("staff_id")}
    staff_map = {}
    if staff_ids_in:
        stf = await db.salary_staff.find({"id": {"$in": list(staff_ids_in)}}, {"_id": 0, "id": 1, "name": 1, "designation": 1}).to_list(500)
        staff_map = {s["id"]: s for s in stf}
    slips = {sl["id"]: sl for sl in await db.salary_slips.find({"company_id": cid, "id": {"$in": [d.get("slip_id") for d in docs]}},
        {"_id": 0, "id": 1, "month": 1, "designation": 1, "staff_name": 1}).to_list(limit)}
    openings = {o["id"]: o for o in await db.opening_balances.find({"company_id": cid, "id": {"$in": [d.get("slip_id") for d in docs]}},
        {"_id": 0, "id": 1, "effective_date": 1}).to_list(limit)}
    recovered = {r["_id"]: r["t"] for r in await db.staff_advance_settlements.aggregate([
        {"$match": {"company_id": cid, "salary_slip_id": {"$in": list(slips)}, "settlement_type": {"$regex": "^salary_recovery"}}},
        {"$group": {"_id": "$salary_slip_id", "t": {"$sum": "$amount"}}}]).to_list(limit)}
    for d in docs:
        sf = staff_map.get(d.get("staff_id",""))
        slip = slips.get(d.get("slip_id")) or {}
        if sf:
            d["staff_name"]   = sf.get("name","")
        # Earning month and designation as recorded on the payslip, not today's staff master.
        d["salary_month"] = slip.get("month") or (openings.get(d.get("slip_id"), {}).get("effective_date", "")[:7] + " arrears opening" if d.get("slip_id") in openings else None)
        d["designation"] = slip.get("designation") or (sf or {}).get("designation", "")
        d["entry"] = "Payout reversal" if d.get("amount", 0) < 0 else "Payout (later reversed)" if d.get("status") == "reversed" else "Payout"
        d["site_split"] = ", ".join(f"{c.get('site_name') or c.get('site_id')} {float(c.get('allocation_pct') or 0):g}%" for c in d.get("site_costs") or [])
        d["advance_recovered_on_slip"] = round(recovered.get(d.get("slip_id"), 0), 2)
    shares = None
    if requested:
        rows = await db.salary_payments.aggregate(visible + [{"$project": {"_id": 0, "id": 1, "slip_id": 1}}]).to_list(20000)
        by_id = await site_shares(rows)
        shares = round(sum(by_id.values()), 2)
        for d in docs:
            d["selected_site_share"] = by_id.get(d["id"], 0)
    summed = await db.salary_payments.aggregate(visible + [{"$group": {"_id": None, "t": {"$sum": "$amount"},
        "paid": {"$sum": {"$cond": [{"$gt": ["$amount", 0]}, "$amount", 0]}},
        "reversed": {"$sum": {"$cond": [{"$lt": ["$amount", 0]}, "$amount", 0]}}}}]).to_list(1)
    grand = round(summed[0]["t"] if summed else 0, 2)
    return {"cards": docs, "total": total, "page": page, "pages": max(1,(total+limit-1)//limit),
            "summary": {"total_amount": grand, "count": total, "gross_payouts": round(summed[0]["paid"] if summed else 0, 2),
                        "reversals": round(summed[0]["reversed"] if summed else 0, 2),
                        **({"selected_site_share": shares} if shares is not None else {})}}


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
    if scoped_sites(user, sites): q["site_id"] = {"$in": scoped_sites(user, sites)}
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
# Native dated transfer positions (same source as Site Transfer T06), scoped to the actor's sites.
@router.get("/site-transfers")
async def detailed_site_transfers(
    source_sites: Optional[str] = None,       # from-site filter
    dest_sites:   Optional[str] = None,        # to-site filter
    any_sites:    Optional[str] = None,        # any site (from or to)
    statuses:     Optional[str] = None,        # pending,in_transit,completed,cancelled
    date_from:    Optional[str] = None,
    date_to:      Optional[str] = None,
    amount_min:   Optional[float] = None,
    amount_max:   Optional[float] = None,
    keyword:      Optional[str] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    from transfer_report_views import transfer_view
    from financial_report_common import detailed
    payload = await transfer_view("register", user, {"source_sites": source_sites, "dest_sites": dest_sites,
        "site_ids": any_sites, "statuses": statuses, "date_from": date_from, "date_to": date_to, "amount_min": amount_min,
        "amount_max": amount_max, "keyword": keyword, "days_threshold": 3})
    return detailed(payload, page, limit)


# ── 10. P2 DEALS (maps to P2 module) ─────────────────────────────────────────
# Same scoped read model as P01–P05: Office-owned deals, positions as of date_to, dated commission postings.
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
    """P2 module — deals, receipts and commission postings for the user's accessible Office deals."""
    from p2_reporting import sources, period, inside, deal_row
    from supplier_settlement import money
    start, end = period(date_from, date_to)
    deals, _ = await sources(user, pm(party_ids) or None, end)
    if scoped_sites(user, sites):
        deals = [d for d in deals if (d.get("office_site_id") or d.get("site_id")) in scoped_sites(user, sites)]
    kw = (keyword or "").strip().lower()
    hit = lambda *values: not kw or any(kw in (v or "").lower() for v in values)
    common = lambda d: {"deal_no": d.get("deal_no"), "counterparty_name": d.get("counterparty_name"),
                        "site_name": d.get("office_site_name") or "—"}
    sub = (txn_type or "deals").strip().lower()
    if sub == "receipts":
        rows = [{**r, **common(d), "txn_type_display": "P2 Receipt"} for d in deals for r in d["_receipts"]
                if inside(r.get("receipt_date"), start, end) and hit(r.get("receipt_no"), r.get("reference_no"), d.get("deal_no"), d.get("counterparty_name"))]
        rows.sort(key=lambda r: (r["receipt_date"], r["id"]), reverse=True)
        summary = {"total_amount": money(sum(r["amount_received"] for r in rows)), "count": len(rows), "sub_type": "receipts"}
    elif sub == "expenses":
        rows = [{**e, **common(d), "txn_type_display": "P2 Commission contra" if e.get("reversal_of") else "P2 Commission"}
                for d in deals for e in d["_expenses"]
                if inside(e.get("expense_date"), start, end) and hit(e.get("purpose"), d.get("deal_no"), d.get("counterparty_name"))]
        rows.sort(key=lambda r: (r["expense_date"], r["id"]), reverse=True)
        summary = {"total_amount": money(sum(r["amount"] for r in rows)), "count": len(rows), "sub_type": "expenses"}
    else:
        wanted = {v.upper() for v in pm(statuses)}
        rows = []
        for d in deals:
            if not inside(d.get("deal_date"), start, end) or not hit(d.get("deal_no"), d.get("counterparty_name")):
                continue
            pos = deal_row(d, end)
            if wanted and pos["status"] not in wanted:
                continue
            card = {k: v for k, v in d.items() if not k.startswith("_")}
            rows.append({**card, **common(d), "declared_commission": d.get("commission_amount", 0), "commission_amount": pos["commission"],
                         "net_receivable_amount": pos["net_receivable"], "received_total": pos["received"],
                         "pending_amount": pos["pending"], "over_received_amount": pos["excess_collection"],
                         "status": pos["status"], "position_as_of": end})
        rows.sort(key=lambda r: (r["deal_date"], r["id"]), reverse=True)
        summary = {"total_amount": money(sum(r["bill_amount"] for r in rows)), "total_commission": money(sum(r["commission_amount"] for r in rows)),
                   "total_pending": money(sum(r["pending_amount"] or 0 for r in rows)), "total_received": money(sum(r["received_total"] for r in rows)),
                   "count": len(rows), "sub_type": "deals"}
    total = len(rows)
    return {"cards": rows[(page - 1) * limit: page * limit], "total": total, "page": page,
            "pages": max(1, (total + limit - 1) // limit), "summary": summary}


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
    user: dict = Depends(get_current_user), sites: Optional[str] = None
):
    from loan_reports import loan_report
    from financial_report_common import detailed
    from fastapi import HTTPException
    sub = (txn_type or "loans").strip().lower()
    sections = {"loans": "positions", "disbursements": "period_draws", "payments": "period_payments", "schedule": "schedule"}
    if sub not in sections:
        raise HTTPException(400, "Unknown loan report type")
    payload = await loan_report(user, date_from, date_to, sites, loan_ids, statuses=statuses, keyword=keyword)
    payload["sections"]["selected_view"] = {"type": sub}
    return detailed(payload, page, limit, sections[sub])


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
    from instrument_reports import instrument_report
    from financial_report_common import detailed, report
    from fastapi import HTTPException
    itype = (instrument_type or "all").lower()
    if itype not in ("fd", "bg", "all"):
        raise HTTPException(400, "Unknown instrument type")
    reports = [await instrument_report(user, kind, date_from, date_to, sites, statuses=statuses, keyword=keyword)
        for kind in (["fd_summary", "bg_summary"] if itype == "all" else ["fd_summary" if itype == "fd" else "bg_summary"])]
    summary = {f"{index}_{key}": value for index, result in zip((["fd", "bg"] if itype == "all" else [itype]), reports)
        for key, value in result["sections"]["summary"].items()}
    payload = report("FD / BG Source Positions", date_from, reports[0]["period"]["to"], summary,
        basis="Funded assets and guarantee exposure remain separate, never added as one financial balance.",
        positions=[row for result in reports for row in result["sections"]["positions"]],
        period_events=[row for result in reports for key in ("period_charges", "period_cash_movements") for row in result["sections"][key]],
        missing_history=[row for result in reports for row in result["sections"]["missing_history"]])
    return detailed(payload, page, limit)


# ── 11. INVENTORY TRANSACTIONS (D13) — every dated stock document once, same ledger as N02 ─────
INV_GROUPS = {
    "GRN": [{"txn_type": {"$in": ["grn_receive", "bill_receive"]}}],
    "Opening": [{"txn_type": "opening_stock"}],
    "Consumption": [{"txn_type": {"$in": ["consumption", "issue"]}}, {"txn_type": "return_in", "source_consumption_id": {"$nin": [None, ""]}}],
    "Transfer": [{"txn_type": {"$in": ["transfer_in", "transfer_out"]}}, {"txn_type": "return_in", "transfer_id": {"$nin": [None, ""]}}],
    "Adjustment": [{"txn_type": {"$in": ["adjustment_plus", "adjustment_minus"]}}],
}


@router.get("/inventory-transactions")
async def detailed_inventory_transactions(
    sites:     Optional[str] = None,
    item_ids:  Optional[str] = None,
    txn_types: Optional[str] = None,  # GRN,Opening,Consumption,Transfer,Adjustment or raw stock types
    date_from: Optional[str] = None,
    date_to:   Optional[str] = None,
    keyword:   Optional[str] = None,
    amount_min: Optional[float] = None,
    amount_max: Optional[float] = None,
    page: int = 1, limit: int = 25,
    user: dict = Depends(get_current_user)
):
    from stock_periods import IN_TYPES
    from stock_reports import label
    from supplier_settlement import money
    if page < 1 or not 1 <= limit <= 200:
        raise HTTPException(400, "Page must be positive; limit must be between1 and200")
    cid = user["company_id"]
    clauses = [{"company_id": cid}]
    scope = scoped_sites(user, sites)
    if scope: clauses.append({"site_id": {"$in": scope}})
    if pm(item_ids): clauses.append({"items.item_id": {"$in": pm(item_ids)}})
    if pm(txn_types):
        ors = [c for t in pm(txn_types) for c in INV_GROUPS.get(t, [{"txn_type": t}])]
        clauses.append({"$or": ors})
    dates = {}
    date_q(dates, "txn_date", date_from, date_to)
    if dates: clauses.append(dates)
    if keyword:
        text = {"$regex": re.escape(keyword.strip()), "$options": "i"}
        clauses.append({"$or": [{"txn_no": text}, {"items.item_name": text}, {"remarks": text}]})
    if amount_min is not None or amount_max is not None:
        clauses.append({"total_amount": {**({"$gte": amount_min} if amount_min is not None else {}), **({"$lte": amount_max} if amount_max is not None else {})}})
    q = {"$and": clauses}
    total = await db.stock_transactions.count_documents(q)
    docs = await db.stock_transactions.find(q, {"_id": 0}).sort([("txn_date", -1), ("created_at", -1), ("id", 1)]).skip((page - 1) * limit).limit(limit).to_list(limit)
    sums = await db.stock_transactions.aggregate([{"$match": q}, {"$group": {"_id": {"$in": ["$txn_type", IN_TYPES]},
        "value": {"$sum": {"$ifNull": ["$total_amount", 0]}}}}]).to_list(2)
    inward = money(next((r["value"] for r in sums if r["_id"]), 0))
    outward = money(next((r["value"] for r in sums if not r["_id"]), 0))
    site_map = await build_site_map(cid)
    party_ids = list({d["party_id"] for d in docs if d.get("party_id")})
    parties = {p["id"]: p["name"] for p in await db.parties.find({"company_id": cid, "id": {"$in": party_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(party_ids) or 1)}
    cards = []
    for d in docs:
        lines = d.get("items", [])
        known = [l.get("amount") if l.get("amount") is not None else (l["quantity"] * l["rate"] if l.get("rate") is not None else None) for l in lines]
        cards.append({"id": d["id"], "txn_no": d.get("txn_no"), "txn_date": d["txn_date"], "txn_type_display": label(d),
            "direction": "Inward" if d["txn_type"] in IN_TYPES else "Outward", "site_name": site_map.get(d.get("site_id", ""), "—"),
            "site_id": d.get("site_id"), "party_name": parties.get(d.get("party_id")), "items_count": len(lines),
            "total_amount": d.get("total_amount") if d.get("total_amount") is not None else (money(sum(known)) if None not in known else None),
            "checked_status": d.get("checked_status", "unchecked"), "remarks": d.get("remarks") or d.get("work_description") or "",
            "items": [{"item_name": l.get("item_name"), "unit": l.get("unit"), "quantity": l.get("quantity"), "rate": round(l["rate"], 4) if l.get("rate") is not None else None,
                "amount": known[n]} for n, l in enumerate(lines)]})
    return {"cards": cards, "total": total, "page": page, "pages": max(1, (total + limit - 1) // limit),
            "summary": {"count": total, "total_amount": money(inward + outward), "inward_value": inward, "outward_value": outward,
                        "net_value": money(inward - outward)}}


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

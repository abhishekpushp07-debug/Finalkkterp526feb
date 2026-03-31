"""Legacy Reports router: 9 original reports + Excel/PDF export"""
from fastapi import APIRouter, Depends, Query
from starlette.responses import StreamingResponse
from typing import Optional
from datetime import datetime, timezone
import io

from deps import db, get_current_user
from cache import report_cache, cache_key

router = APIRouter(prefix="/api", tags=["Reports Legacy"])

# ═══ REPORTS ═══

@router.get("/reports/dues-summary")
async def report_dues_summary(site_id: Optional[str] = None, party_type: Optional[str] = None, user: dict = Depends(get_current_user)):
    """CANONICAL FIX: grand_total + opening_balance + excludes site_transfer_bill.
    Flag: LEGACY_DUES_SUMMARY_CANONICAL_V2
    KPI FAST PATH: Uses $group aggregation instead of N+1 per-party queries."""
    company_id = user["company_id"]
    party_q = {"company_id": company_id, "status": "active"}
    if party_type: party_q["party_type"] = party_type
    parties = await db.parties.find(party_q, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "opening_balance": 1, "opening_balance_type": 1}).to_list(1000)

    if not parties:
        return {"parties": [], "total_billed": 0, "total_paid": 0, "total_outstanding": 0}

    party_ids = [p["id"] for p in parties]
    pm = {p["id"]: p for p in parties}

    # Single $group aggregation for bills (replaces N queries)
    bq = {"company_id": company_id, "party_id": {"$in": party_ids}, "bill_type": {"$ne": "site_transfer_bill"}}
    pq = {"company_id": company_id, "party_id": {"$in": party_ids}}
    if site_id:
        bq["site_id"] = site_id
        pq["site_id"] = site_id

    import asyncio as _asyncio
    bill_agg, pay_agg = await _asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {"_id": "$party_id", "billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}},
        ]).to_list(1000),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}}},
        ]).to_list(1000),
    )

    bill_map = {r["_id"]: r["billed"] for r in bill_agg}
    pay_map = {r["_id"]: r["paid"] for r in pay_agg}

    results = []
    for pid, p in pm.items():
        billed = bill_map.get(pid, 0)
        paid = pay_map.get(pid, 0)
        ob_type = p.get("opening_balance_type", "")
        opening = p.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        outstanding = opening + billed - paid
        if billed > 0 or paid > 0 or abs(outstanding) > 0:
            results.append({"party_id": pid, "party_name": p["name"], "party_type": p.get("party_type", ""), "billed": billed, "paid": paid, "outstanding": outstanding, "opening_balance": opening})
    results.sort(key=lambda x: abs(x["outstanding"]), reverse=True)
    return {"parties": results, "total_billed": sum(r["billed"] for r in results), "total_paid": sum(r["paid"] for r in results), "total_outstanding": sum(r["outstanding"] for r in results), "_source": "oracle_aligned"}

@router.get("/reports/bill-register")
async def report_bill_register(site_id: Optional[str] = None, party_type: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if party_type: query["party_type"] = party_type
    if from_date: query["bill_date"] = {"$gte": from_date}
    if to_date: query.setdefault("bill_date", {})["$lte"] = to_date
    bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).to_list(None)
    _sids = {b.get("site_id") for b in bills if b.get("site_id")}
    _pids = {b.get("party_id") for b in bills if b.get("party_id")}
    _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
    _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
    for b in bills:
        b["site_name"] = _sm.get(b.get("site_id"))
        b["party_name"] = _pm.get(b.get("party_id"))
    return {"bills": bills, "total": sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills), "count": len(bills)}

@router.get("/reports/payment-register")
async def report_payment_register(site_id: Optional[str] = None, party_type: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if party_type: query["party_type"] = party_type
    if from_date: query["payment_date"] = {"$gte": from_date}
    if to_date: query.setdefault("payment_date", {})["$lte"] = to_date
    payments = await db.payments.find(query, {"_id": 0}).sort("payment_date", -1).to_list(None)
    _sids = {p.get("site_id") for p in payments if p.get("site_id")}
    _pids = {p.get("party_id") for p in payments if p.get("party_id")}
    _bids = {p.get("bank_account_id") for p in payments if p.get("bank_account_id")}
    _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
    _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
    _bm = {b["id"]: b.get("bank_name", b.get("name", "")) for b in await db.bank_accounts.find({"id": {"$in": list(_bids)}}, {"_id": 0, "id": 1, "bank_name": 1, "name": 1}).to_list(100)} if _bids else {}
    for p in payments:
        p["site_name"] = _sm.get(p.get("site_id"))
        p["party_name"] = _pm.get(p.get("party_id"))
        if p.get("bank_account_id"):
            p["bank_name"] = _bm.get(p["bank_account_id"])
    cash_total = sum(p.get("amount", 0) for p in payments if p.get("is_cash"))
    bank_total = sum(p.get("amount", 0) for p in payments if not p.get("is_cash"))
    return {"payments": payments, "total": cash_total + bank_total, "cash_total": cash_total, "bank_total": bank_total, "count": len(payments)}

@router.get("/reports/expense-register")
async def report_expense_register(site_id: Optional[str] = None, category: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if category: query["category"] = category
    if from_date: query["expense_date"] = {"$gte": from_date}
    if to_date: query.setdefault("expense_date", {})["$lte"] = to_date
    expenses = await db.expenses.find(query, {"_id": 0}).sort("expense_date", -1).to_list(None)
    _sids = {e.get("site_id") for e in expenses if e.get("site_id")}
    _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
    for e in expenses:
        e["site_name"] = _sm.get(e.get("site_id"))
    cat_totals = {}
    for e in expenses:
        c = e.get("category", "Other")
        cat_totals[c] = cat_totals.get(c, 0) + e.get("amount", 0)
    return {"expenses": expenses, "total": sum(e.get("amount", 0) for e in expenses), "count": len(expenses), "category_totals": cat_totals}

@router.get("/reports/site-profit")
async def report_site_profit(from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    """CANONICAL FIX: uses profit_engine for correct P&L per site.
    Flags: LEGACY_SITE_PROFIT_CANONICAL_V2
    """
    company_id = user["company_id"]
    ck = cache_key("rpt:site-profit-v2", company_id, fd=from_date, td=to_date)
    cached = await report_cache.get(ck)
    if cached:
        return cached

    # Use canonical profit_engine — covers grand_total, excludes site_transfer_bill,
    # uses salary_payments (not expenses), interest from loan_schedule_v2
    from profit_engine import calculate_profit_by_site
    site_data = await calculate_profit_by_site(company_id, date_from=from_date, date_to=to_date)

    results = []
    for s in site_data:
        if s["revenue"] > 0 or s["total_expense"] > 0:
            results.append({
                "site_id":        s["site_id"],
                "site_name":      s["site_name"],
                "project_id":     s.get("project_id"),
                "total_bills":    s["supplier_bills"],
                "total_expenses": s["daily_kharch"],
                "total_cost":     s["total_expense"],
                "gross_receipts": s["revenue"],
                "net_receipts":   s["revenue"],
                "profit":         s["net_profit"],
                "margin":         s["net_margin_pct"],
            })
    results.sort(key=lambda x: x["profit"], reverse=True)
    result = {"sites": results, "total_cost": sum(r["total_cost"] for r in results), "total_receipts": sum(r["net_receipts"] for r in results), "total_profit": sum(r["profit"] for r in results)}
    await report_cache.set(ck, result, ttl=120)
    return result

@router.get("/reports/party-outstanding")
async def report_party_outstanding(party_type: Optional[str] = None, user: dict = Depends(get_current_user)):
    """CANONICAL FIX: grand_total + opening_balance + excludes site_transfer_bill.
    Flag: LEGACY_PARTY_OUTSTANDING_CANONICAL_V2"""
    company_id = user["company_id"]
    party_q = {"company_id": company_id, "status": "active"}
    if party_type: party_q["party_type"] = party_type
    parties = await db.parties.find(party_q, {"_id": 0}).to_list(1000)
    results = []
    for p in parties:
        # CANONICAL: grand_total, exclude site_transfer_bill
        bills    = await db.bills.find({"company_id": company_id, "party_id": p["id"], "bill_type": {"$ne": "site_transfer_bill"}}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(1000)
        payments = await db.payments.find({"company_id": company_id, "party_id": p["id"]}, {"_id": 0, "amount": 1}).to_list(1000)
        billed  = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        paid    = sum(x.get("amount", 0) for x in payments)
        ob_type = p.get("opening_balance_type", "")
        opening = p.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        outstanding = opening + billed - paid
        if abs(outstanding) > 0:
            results.append({"party_id": p["id"], "party_name": p["name"], "party_type": p.get("party_type", ""), "billed": billed, "paid": paid, "outstanding": outstanding})
    results.sort(key=lambda x: abs(x["outstanding"]), reverse=True)
    return {"parties": results, "total_payable": sum(r["outstanding"] for r in results if r["outstanding"] > 0), "total_receivable": abs(sum(r["outstanding"] for r in results if r["outstanding"] < 0))}

@router.get("/reports/bank-book")
async def report_bank_book(bank_account_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    banks = await db.bank_accounts.find({"company_id": company_id, "status": "active"}, {"_id": 0}).to_list(50)
    results = []
    for bank in banks:
        if bank_account_id and bank["id"] != bank_account_id: continue
        pq = {"company_id": company_id, "bank_account_id": bank["id"], "is_cash": False}
        rq = {"company_id": company_id, "bank_account_id": bank["id"]}
        if from_date: pq["payment_date"] = {"$gte": from_date}; rq["receipt_date"] = {"$gte": from_date}
        if to_date: pq.setdefault("payment_date", {})["$lte"] = to_date; rq.setdefault("receipt_date", {})["$lte"] = to_date
        payments = await db.payments.find(pq, {"_id": 0}).to_list(None)
        receipts = await db.govt_receipts.find(rq, {"_id": 0}).to_list(None)
        total_debit = sum(p.get("amount", 0) for p in payments)
        total_credit = sum(r.get("net_amount", 0) for r in receipts)
        results.append({"bank_id": bank["id"], "bank_name": bank.get("bank_name", bank.get("name", "")), "account_no": bank.get("account_no", bank.get("account_number", "")), "opening_balance": bank.get("opening_balance", 0), "total_debit": total_debit, "total_credit": total_credit, "closing_balance": bank.get("opening_balance", 0) + total_credit - total_debit, "transactions": len(payments) + len(receipts)})
    return {"banks": results, "total_balance": sum(r["closing_balance"] for r in results)}

@router.get("/reports/checking-summary")
async def report_checking_summary(user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    modules = {"challans": "Challans", "bills": "Bills", "payments": "Payments", "expenses": "Expenses", "govt_receipts": "Govt Receipts"}
    results = []
    for coll_name, label in modules.items():
        total = await db[coll_name].count_documents({"company_id": company_id})
        checked = await db[coll_name].count_documents({"company_id": company_id, "checked_status": "checked"})
        unchecked = await db[coll_name].count_documents({"company_id": company_id, "checked_status": "unchecked"})
        results.append({"module": label, "total": total, "checked": checked, "unchecked": unchecked, "rejected": total - checked - unchecked})
    return {"modules": results, "total_unchecked": sum(r["unchecked"] for r in results)}

@router.get("/reports/challan-register")
async def report_challan_register(site_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if from_date: query["challan_date"] = {"$gte": from_date}
    if to_date: query.setdefault("challan_date", {})["$lte"] = to_date
    challans = await db.challans.find(query, {"_id": 0}).sort("challan_date", -1).to_list(None)
    _sids = {c.get("site_id") for c in challans if c.get("site_id")}
    _pids = {c.get("party_id") for c in challans if c.get("party_id")}
    _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
    _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
    for c in challans:
        c["site_name"] = _sm.get(c.get("site_id"))
        if c.get("party_id"):
            c["party_name"] = _pm.get(c["party_id"])
    return {"challans": challans, "total": sum(c.get("total_amount", 0) for c in challans), "count": len(challans)}

# ═══ REPORT EXPORT ═══

@router.get("/reports/export/excel")
async def export_report_excel(report_type: str = Query(...), site_id: Optional[str] = None, party_type: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    import xlsxwriter
    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet(report_type.replace('-', ' ').title())
    header_fmt = workbook.add_format({'bold': True, 'bg_color': '#0EA5E9', 'font_color': 'white', 'border': 1})
    money_fmt = workbook.add_format({'num_format': '#,##0', 'border': 1})
    cell_fmt = workbook.add_format({'border': 1})
    company_id = user["company_id"]
    query = {"company_id": company_id}
    if site_id: query["site_id"] = site_id
    if report_type == "bill-register":
        if party_type: query["party_type"] = party_type
        if from_date: query["bill_date"] = {"$gte": from_date}
        if to_date: query.setdefault("bill_date", {})["$lte"] = to_date
        bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).to_list(None)
        headers = ["Bill No", "Date", "Type", "Site", "Party", "Amount", "Status"]
        for i, h in enumerate(headers): worksheet.write(0, i, h, header_fmt)
        _sids = {b.get("site_id") for b in bills if b.get("site_id")}
        _pids = {b.get("party_id") for b in bills if b.get("party_id")}
        _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
        _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
        for r, b in enumerate(bills, 1):
            site = _sm.get(b.get("site_id")); site = {"name": site} if site else None
            party = _pm.get(b.get("party_id")); party = {"name": party} if party else None
            worksheet.write(r, 0, b.get("bill_no", ""), cell_fmt); worksheet.write(r, 1, b.get("bill_date", ""), cell_fmt); worksheet.write(r, 2, (b.get("bill_type", "")).replace("_", " ").title(), cell_fmt); worksheet.write(r, 3, site["name"] if site else "", cell_fmt); worksheet.write(r, 4, party["name"] if party else "", cell_fmt); worksheet.write(r, 5, b.get("total_amount", 0), money_fmt); worksheet.write(r, 6, b.get("checked_status", ""), cell_fmt)
        worksheet.set_column(0, 6, 18)
    elif report_type == "payment-register":
        if party_type: query["party_type"] = party_type
        if from_date: query["payment_date"] = {"$gte": from_date}
        if to_date: query.setdefault("payment_date", {})["$lte"] = to_date
        payments = await db.payments.find(query, {"_id": 0}).sort("payment_date", -1).to_list(None)
        headers = ["Payment No", "Date", "Type", "Site", "Party", "Mode", "Amount", "Status"]
        for i, h in enumerate(headers): worksheet.write(0, i, h, header_fmt)
        _sids = {p.get("site_id") for p in payments if p.get("site_id")}
        _pids = {p.get("party_id") for p in payments if p.get("party_id")}
        _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
        _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
        for r, p in enumerate(payments, 1):
            site = _sm.get(p.get("site_id")); site = {"name": site} if site else None
            party = _pm.get(p.get("party_id")); party = {"name": party} if party else None
            worksheet.write(r, 0, p.get("payment_no", ""), cell_fmt); worksheet.write(r, 1, p.get("payment_date", ""), cell_fmt); worksheet.write(r, 2, (p.get("payment_type", "")).replace("_", " ").title(), cell_fmt); worksheet.write(r, 3, site["name"] if site else "", cell_fmt); worksheet.write(r, 4, party["name"] if party else "", cell_fmt); worksheet.write(r, 5, "Cash" if p.get("is_cash") else "Bank", cell_fmt); worksheet.write(r, 6, p.get("amount", 0), money_fmt); worksheet.write(r, 7, p.get("checked_status", ""), cell_fmt)
        worksheet.set_column(0, 7, 18)
    elif report_type == "dues-summary":
        party_q = {"company_id": company_id, "status": "active"}
        if party_type: party_q["party_type"] = party_type
        parties = await db.parties.find(party_q, {"_id": 0}).to_list(1000)
        headers = ["Party", "Type", "Billed", "Paid", "Outstanding"]
        for i, h in enumerate(headers): worksheet.write(0, i, h, header_fmt)
        row = 1
        for p in parties:
            bq = {"company_id": company_id, "party_id": p["id"], "bill_type": {"$ne": "site_transfer_bill"}}; pq = {"company_id": company_id, "party_id": p["id"]}
            if site_id: bq["site_id"] = site_id; pq["site_id"] = site_id
            b_list = await db.bills.find(bq, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(1000)
            p_list = await db.payments.find(pq, {"_id": 0, "amount": 1}).to_list(1000)
            billed = sum(x.get("grand_total", x.get("total_amount", 0)) for x in b_list); paid = sum(x.get("amount", 0) for x in p_list)
            ob_type = p.get("opening_balance_type", "")
            opening = p.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
            outstanding = opening + billed - paid
            if billed > 0 or paid > 0 or abs(outstanding) > 0:
                worksheet.write(row, 0, p["name"], cell_fmt); worksheet.write(row, 1, p.get("party_type", "").replace("_", " ").title(), cell_fmt); worksheet.write(row, 2, billed, money_fmt); worksheet.write(row, 3, paid, money_fmt); worksheet.write(row, 4, outstanding, money_fmt); row += 1
        worksheet.set_column(0, 4, 20)
    else:
        worksheet.write(0, 0, "Report type not supported for export", cell_fmt)
    workbook.close(); output.seek(0)
    filename = f"{report_type}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f"attachment; filename={filename}"})

@router.get("/reports/export/pdf")
async def export_report_pdf(report_type: str = Query(...), site_id: Optional[str] = None, party_type: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet(); elements = []
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0})
    elements.append(Paragraph(f"<b>{company['name'] if company else 'Company'}</b>", styles['Title']))
    elements.append(Paragraph(f"{report_type.replace('-', ' ').title()} Report", styles['Heading2'])); elements.append(Spacer(1, 10))
    company_id = user["company_id"]
    if report_type == "bill-register":
        query = {"company_id": company_id}
        if site_id: query["site_id"] = site_id
        if party_type: query["party_type"] = party_type
        if from_date: query["bill_date"] = {"$gte": from_date}
        if to_date: query.setdefault("bill_date", {})["$lte"] = to_date
        bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).to_list(None)
        data = [["Bill No", "Date", "Type", "Site", "Party", "Amount", "Status"]]
        _sids = {b.get("site_id") for b in bills if b.get("site_id")}
        _pids = {b.get("party_id") for b in bills if b.get("party_id")}
        _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
        _pm = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(_pids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)} if _pids else {}
        for b in bills:
            site = {"name": _sm.get(b.get("site_id"))}; party = {"name": _pm.get(b.get("party_id"))}
            # CANONICAL FIX: grand_total includes tax+freight+other charges (Flag: LEGACY_PDF_BILL_REGISTER_GRAND_TOTAL_V2)
            from feature_flags import flag_enabled
            bill_amt = b.get("grand_total", b.get("total_amount", 0)) if flag_enabled("LEGACY_PDF_BILL_REGISTER_GRAND_TOTAL_V2") else b.get("total_amount", 0)
            data.append([b.get("bill_no",""), b.get("bill_date",""), b.get("bill_type","").replace("_"," ").title(), site["name"] if site else "", party["name"] if party else "", f"Rs {bill_amt:,.0f}", b.get("checked_status","")])
        total_amt = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills) if flag_enabled("LEGACY_PDF_BILL_REGISTER_GRAND_TOTAL_V2") else sum(b.get("total_amount", 0) for b in bills)
        data.append(["", "", "", "", "TOTAL", f"Rs {total_amt:,.0f}", ""])
    elif report_type == "dues-summary":
        party_q = {"company_id": company_id, "status": "active"}
        if party_type: party_q["party_type"] = party_type
        parties = await db.parties.find(party_q, {"_id": 0}).to_list(1000)
        data = [["Party", "Type", "Billed", "Paid", "Outstanding"]]
        for p in parties:
            b_list = await db.bills.find({"company_id": company_id, "party_id": p["id"], "bill_type": {"$ne": "site_transfer_bill"}}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(1000)
            p_list = await db.payments.find({"company_id": company_id, "party_id": p["id"]}, {"_id": 0, "amount": 1}).to_list(1000)
            billed = sum(x.get("grand_total", x.get("total_amount", 0)) for x in b_list); paid = sum(x.get("amount", 0) for x in p_list)
            opening = p.get("opening_balance", 0)
            if p.get("opening_balance_type") == "dr": opening = -opening
            outstanding = opening + billed - paid
            if billed > 0 or paid > 0 or abs(outstanding) > 0:
                data.append([p["name"], p.get("party_type","").replace("_"," ").title(), f"Rs {billed:,.0f}", f"Rs {paid:,.0f}", f"Rs {outstanding:,.0f}"])
    else:
        data = [["Report type not supported for PDF export"]]
    if len(data) > 1:
        t = Table(data, repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0EA5E9')), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, 0), 9), ('FONTSIZE', (0, 1), (-1, -1), 8), ('GRID', (0, 0), (-1, -1), 0.5, colors.grey), ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#F8FAFC')]), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
        elements.append(t)
    doc.build(elements); output.seek(0)
    filename = f"{report_type}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.pdf"
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})

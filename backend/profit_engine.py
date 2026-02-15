"""
Profit Calculation Engine — THE single source of truth for expense/profit across all reports.

BUSINESS RULES:
1. Supplier expense = BILL value (accrual) — suppliers give credit, so bill = expense even if unpaid
2. Non-supplier expense = PAYMENT value (cash basis) — labour, subcontractor, staff, interest etc.
3. Daily Kharch (fuel, travel, petty) = expense from expenses collection
4. Challans = NEVER expense for profit (receiving record only)
5. Supplier payments = cashflow/dues only, NOT profit expense
6. Revenue = Govt receipts (configurable: gross or net basis)
"""
from typing import Optional
from collections import defaultdict
from deps import db


async def get_profit_settings(company_id: str) -> dict:
    """Get or create default profit calculation settings."""
    settings = await db.profit_settings.find_one({"company_id": company_id}, {"_id": 0})
    if settings:
        return settings
    # Default settings
    return {
        "company_id": company_id,
        "revenue_basis": "gross",  # "gross" or "net"
        "party_type_rules": {
            "supplier": "bill_based",
            "subcontractor": "payment_based",
            "labour_contractor": "payment_based",
            "staff": "payment_based",
            "lender": "payment_based",
            "other": "payment_based",
        },
        "cost_categories": {
            "supplier_bill": "direct_cost",
            "labour_payment": "direct_cost",
            "subcontractor_payment": "direct_cost",
            "staff_salary": "overhead",
            "staff_advance": "overhead",
            "staff_reimbursement": "overhead",
            "interest_payment": "interest",
            "loan_repayment": "exclude",
            "rent_payment": "overhead",
            "equipment_hire": "direct_cost",
            "vehicle_hire": "direct_cost",
            "petty_cash": "overhead",
            "security_deposit": "exclude",
            "emd_tender": "exclude",
            "insurance": "overhead",
            "govt_fee": "overhead",
            "miscellaneous": "overhead",
            "tax_payment": "overhead",
        },
        "daily_kharch_category": "overhead",
    }


async def get_payment_type_config(company_id: str) -> dict:
    """Get payment types with profit expense flags."""
    pts = await db.payment_types.find({"company_id": company_id}, {"_id": 0}).to_list(200)
    config = {}
    for pt in pts:
        config[pt["code"]] = {
            "name": pt["name"],
            "counts_in_profit": pt.get("counts_in_profit_expense", True),
            "cost_category": pt.get("cost_category", "overhead"),
        }
    # Defaults for types not in DB
    defaults = {
        "supplier_payment": {"counts_in_profit": False, "cost_category": "exclude"},  # supplier payment = cashflow only
        "loan_repayment": {"counts_in_profit": False, "cost_category": "exclude"},
        "security_deposit": {"counts_in_profit": False, "cost_category": "exclude"},
        "emd_tender": {"counts_in_profit": False, "cost_category": "exclude"},
    }
    for code, dflt in defaults.items():
        if code not in config:
            config[code] = {"name": code.replace("_", " ").title(), **dflt}
        elif not config[code].get("counts_in_profit") is False:
            # Only override if not explicitly set
            pass
    return config


def _apply_filters(q, sites, date_field, date_from, date_to, checked):
    """Apply standard filters to a query."""
    if sites:
        q["site_id"] = {"$in": sites}
    if date_from:
        q[date_field] = {"$gte": date_from}
    if date_to:
        q.setdefault(date_field, {})["$lte"] = date_to
    if checked and checked not in ("all", ""):
        q["checked_status"] = checked


async def calculate_profit(
    company_id: str,
    site_ids: list = None,
    project_ids: list = None,
    date_from: str = None,
    date_to: str = None,
    checked: str = "all",
    include_internal_transfers: bool = False,
) -> dict:
    """
    THE master profit calculation function. All reports must call this.
    Returns a complete breakdown.
    
    include_internal_transfers:
      False (default) = company-level: internal transfers eliminated (net zero)
      True = include internal transfer income/expense (for site-level views)
    """
    settings = await get_profit_settings(company_id)
    pt_config = await get_payment_type_config(company_id)
    revenue_basis = settings.get("revenue_basis", "gross")
    sites = site_ids or []

    # ── REVENUE: Govt Receipts ──
    rq = {"company_id": company_id}
    _apply_filters(rq, sites, "receipt_date", date_from, date_to, checked)
    if project_ids:
        rq["project_id"] = {"$in": project_ids}
    receipts = await db.govt_receipts.find(rq, {"_id": 0}).to_list(10000)
    gross_revenue = sum(r.get("gross_amount", 0) for r in receipts)
    net_revenue = sum(r.get("net_amount", 0) for r in receipts)
    revenue = gross_revenue if revenue_basis == "gross" else net_revenue

    # ── SUPPLIER EXPENSE: Bills from suppliers (accrual) ──
    # EXCLUDE site_to_site document_type — those are internal transfers
    bq = {"company_id": company_id, "party_type": "supplier", "document_type": {"$ne": "site_to_site"}}
    _apply_filters(bq, sites, "bill_date", date_from, date_to, checked)
    if project_ids:
        bq["project_id"] = {"$in": project_ids}
    supplier_bills = await db.bills.find(bq, {"_id": 0}).to_list(10000)
    supplier_bill_expense = sum(b.get("grand_total", b.get("total_amount", 0)) for b in supplier_bills)

    # ── NON-SUPPLIER EXPENSE: Payments (cash basis) ──
    # Exclude supplier_payment type — those are cashflow only
    pq = {"company_id": company_id}
    _apply_filters(pq, sites, "payment_date", date_from, date_to, checked)
    if project_ids:
        pq["project_id"] = {"$in": project_ids}
    all_payments = await db.payments.find(pq, {"_id": 0}).to_list(10000)

    non_supplier_payment_expense = 0
    payment_by_category = defaultdict(float)
    supplier_payments_total = 0
    excluded_payments_total = 0

    for p in all_payments:
        ptype = p.get("payment_type", "miscellaneous")
        amount = p.get("amount", 0)
        pc = pt_config.get(ptype, {"counts_in_profit": True, "cost_category": "overhead"})

        if ptype == "supplier_payment" or p.get("party_type") == "supplier":
            supplier_payments_total += amount
            continue

        if pc.get("counts_in_profit", True) is False:
            excluded_payments_total += amount
            continue

        non_supplier_payment_expense += amount
        cat = pc.get("cost_category", "overhead")
        payment_by_category[cat] += amount

    # ── DAILY KHARCH: Expenses collection (fuel, travel, petty) ──
    eq = {"company_id": company_id}
    _apply_filters(eq, sites, "expense_date", date_from, date_to, checked)
    if project_ids:
        eq["project_id"] = {"$in": project_ids}
    daily_kharch = await db.expenses.find(eq, {"_id": 0}).to_list(10000)
    daily_kharch_total = sum(e.get("amount", 0) for e in daily_kharch)

    # ── ROZNAMCHA EXPENSES (cash-based, non-supplier) ──
    rzq = {"company_id": company_id}
    if sites:
        rzq["site_id"] = {"$in": sites}
    if date_from:
        rzq["expense_date"] = {"$gte": date_from}
    if date_to:
        rzq.setdefault("expense_date", {})["$lte"] = date_to
    if checked and checked not in ("all", ""):
        rzq["checked_status"] = checked
    roznamcha_expenses = await db.roznamcha_expenses.find(rzq, {"_id": 0}).to_list(10000)
    roznamcha_expense_total = sum(e.get("amount", 0) for e in roznamcha_expenses)

    # ── P2 COMMISSION EXPENSES (Office Site overhead) ──
    p2q = {"company_id": company_id}
    if sites:
        p2q["site_id"] = {"$in": sites}
    if date_from:
        p2q["expense_date"] = {"$gte": date_from}
    if date_to:
        p2q.setdefault("expense_date", {})["$lte"] = date_to
    p2_expenses = await db.p2_expenses.find(p2q, {"_id": 0}).to_list(10000)
    p2_commission_total = sum(e.get("amount", 0) for e in p2_expenses)

    # ── BG CHARGES (site expenses) ──
    bgq = {"company_id": company_id}
    if sites:
        bgq["site_id"] = {"$in": sites}
    if date_from:
        bgq["expense_date"] = {"$gte": date_from}
    if date_to:
        bgq.setdefault("expense_date", {})["$lte"] = date_to
    bg_expenses = await db.bg_expenses.find(bgq, {"_id": 0}).to_list(10000)
    bg_charges_total = sum(e.get("amount", 0) for e in bg_expenses)

    # ── FD INTEREST INCOME ──
    fiq = {"company_id": company_id}
    if sites:
        fiq["site_id"] = {"$in": sites}
    if date_from:
        fiq["income_date"] = {"$gte": date_from}
    if date_to:
        fiq.setdefault("income_date", {})["$lte"] = date_to
    fd_incomes = await db.fd_income.find(fiq, {"_id": 0}).to_list(10000)
    fd_interest_income = sum(e.get("amount", 0) for e in fd_incomes)

    # ── CHALLAN TOTAL (diagnostic only, NOT expense) ──
    cq = {"company_id": company_id}
    _apply_filters(cq, sites, "challan_date", date_from, date_to, checked)
    if project_ids:
        cq["project_id"] = {"$in": project_ids}
    challans = await db.challans.find(cq, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(10000)
    challan_total = sum(c.get("grand_total", c.get("total_amount", 0)) for c in challans)

    # ── INTERNAL TRANSFERS (site-to-site) ──
    # Site-to-site bills: expense at destination, income at source
    # At company-level: eliminated by default (include_internal_transfers=False)
    internal_transfer_expense = 0  # destination site expense
    internal_transfer_income = 0   # source site income
    
    # Transfer bills (expense for destination site)
    stq = {"company_id": company_id, "document_type": "site_to_site"}
    if date_from: stq["bill_date"] = {"$gte": date_from}
    if date_to: stq.setdefault("bill_date", {})["$lte"] = date_to
    
    transfer_bills = await db.bills.find(stq, {"_id": 0, "grand_total": 1, "total_amount": 1, "site_id": 1, "source_site_id": 1, "destination_site_id": 1}).to_list(10000)
    
    for tb in transfer_bills:
        amt = tb.get("grand_total", tb.get("total_amount", 0))
        dest_id = tb.get("destination_site_id") or tb.get("site_id")
        src_id = tb.get("source_site_id")
        
        if sites:
            # Site-level view: show transfer impact for selected sites
            if dest_id in sites:
                internal_transfer_expense += amt
            if src_id in sites:
                internal_transfer_income += amt
        else:
            # Company-level: track both sides
            internal_transfer_expense += amt
            internal_transfer_income += amt

    # ── COST CATEGORIZATION ──
    # Supplier bills → default to direct_cost
    # EXCLUDE site_to_site bills from supplier_bill_expense (they're tracked separately)
    direct_cost = supplier_bill_expense + payment_by_category.get("direct_cost", 0)
    overhead = daily_kharch_total + roznamcha_expense_total + p2_commission_total + bg_charges_total + payment_by_category.get("overhead", 0)
    interest = payment_by_category.get("interest", 0)

    # Add internal transfer expense if enabled or if site-level view
    if include_internal_transfers:
        direct_cost += internal_transfer_expense
        revenue += internal_transfer_income

    # Add FD interest income
    revenue += fd_interest_income

    total_expense = direct_cost + overhead + interest
    gross_profit = revenue - direct_cost
    net_profit = revenue - total_expense

    return {
        "revenue": {
            "basis": revenue_basis,
            "gross_receipts": gross_revenue,
            "net_receipts": net_revenue,
            "internal_transfer_income": internal_transfer_income,
            "fd_interest_income": fd_interest_income,
            "total": revenue,
        },
        "expenses": {
            "supplier_bills": supplier_bill_expense,
            "non_supplier_payments": non_supplier_payment_expense,
            "daily_kharch": daily_kharch_total,
            "roznamcha_expenses": roznamcha_expense_total,
            "p2_commission": p2_commission_total,
            "bg_charges": bg_charges_total,
            "internal_transfer_expense": internal_transfer_expense,
            "total": total_expense,
        },
        "cost_breakdown": {
            "direct_cost": direct_cost,
            "overhead": overhead,
            "interest": interest,
        },
        "profit": {
            "gross_profit": gross_profit,
            "gross_margin_pct": round(gross_profit * 100 / revenue, 1) if revenue else 0,
            "net_profit": net_profit,
            "net_margin_pct": round(net_profit * 100 / revenue, 1) if revenue else 0,
        },
        "internal_transfers": {
            "expense_at_destination": internal_transfer_expense,
            "income_at_source": internal_transfer_income,
            "net_impact_company": 0 if not include_internal_transfers else (internal_transfer_income - internal_transfer_expense),
            "included_in_profit": include_internal_transfers,
        },
        "cashflow_only": {
            "supplier_payments": supplier_payments_total,
            "excluded_payments": excluded_payments_total,
        },
        "diagnostic": {
            "challan_total_NOT_expense": challan_total,
        },
        "counts": {
            "receipts": len(receipts),
            "supplier_bills": len(supplier_bills),
            "payments": len(all_payments),
            "daily_kharch": len(daily_kharch),
            "challans_excluded": len(challans),
            "internal_transfers": len(transfer_bills),
        },
    }


async def calculate_profit_by_site(
    company_id: str,
    date_from: str = None,
    date_to: str = None,
    checked: str = "all",
) -> list:
    """Calculate profit for each site individually. Internal transfers included at site level."""
    sites = await db.sites.find({"company_id": company_id, "status": "active"}, {"_id": 0}).to_list(500)
    results = []
    for site in sites:
        p = await calculate_profit(company_id, site_ids=[site["id"]], date_from=date_from, date_to=date_to, checked=checked, include_internal_transfers=True)
        results.append({
            "site_id": site["id"],
            "site_name": site["name"],
            "revenue": p["revenue"]["total"],
            "internal_transfer_income": p["internal_transfers"]["income_at_source"],
            "supplier_bills": p["expenses"]["supplier_bills"],
            "non_supplier_payments": p["expenses"]["non_supplier_payments"],
            "daily_kharch": p["expenses"]["daily_kharch"],
            "internal_transfer_expense": p["internal_transfers"]["expense_at_destination"],
            "total_expense": p["expenses"]["total"],
            "direct_cost": p["cost_breakdown"]["direct_cost"],
            "overhead": p["cost_breakdown"]["overhead"],
            "interest": p["cost_breakdown"]["interest"],
            "gross_profit": p["profit"]["gross_profit"],
            "gross_margin_pct": p["profit"]["gross_margin_pct"],
            "net_profit": p["profit"]["net_profit"],
            "net_margin_pct": p["profit"]["net_margin_pct"],
        })
    return sorted(results, key=lambda x: x["net_profit"], reverse=True)

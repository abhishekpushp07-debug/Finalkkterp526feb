"""
CANONICAL ORACLE LAYER — Site Pe ERP
======================================
Single source of truth for ALL financial computations.

RULES:
  - Reads ONLY from DB collections listed here. Never writes.
  - Does NOT import from frozen modules. Only reads DB directly.
  - Every function returns (value, definition) where definition
    is a human-readable formula string for debug mode.
  - All functions accept: company_id, date_from, date_to, site_ids

FORMULAS (match Company Report KPIs exactly):
  revenue       = SUM(govt_receipts.gross_amount) − retention = effective_revenue
  bills         = SUM(bills.grand_total) WHERE bill_type != 'site_transfer_bill'
  transfers     = SUM(bills.grand_total) WHERE bill_type == 'site_transfer_bill'
  non_sup_pmts  = SUM(payments.amount)  WHERE party_type != 'supplier'
  supplier_pmts = SUM(payments.amount)  WHERE party_type == 'supplier'
  daily_kharch  = SUM(expenses.amount)  WHERE expense_type != 'salary'
  salary        = SUM(salary_payments.amount)  [READ-ONLY from salary module]
  interest      = SUM(loan_schedule_v2.interest_due_final) for active loans_v2
  bg_charges    = SUM(bg_expenses.amount)
  roznamcha     = SUM(roznamcha_expenses.amount)
  p2_comm       = SUM(p2_deals.commission_amount)
  govt_expense  = TDS + GST + Other deductions from gross receipt (NOT retention)
  overhead      = daily_kharch + salary + roznamcha + p2_comm + bg_charges + govt_expense
  gross_profit  = effective_revenue - bills - non_sup_pmts - overhead
  net_profit    = (effective_revenue + other_income) - bills - non_sup_pmts - overhead - interest
  outstanding   = SUM(bills.grand_total) - SUM(payments.amount) + opening_balance
                  WHERE bill_type != 'site_transfer_bill' per party

BUSINESS RULES (User-defined):
  Rule 1: Site transfers don't affect company profit, only site-level status
  Rule 2: Profit always from effective revenue (Gross - Retention)
  Rule 3: Govt deductions (TDS+GST+Other) are real expenses; Retention is receivable
  Rule 5: Supplier payments not double-counted; overhead doesn't overlap with payments
  Rule 6: Every entry attached to a site; no site = office
"""
from typing import Optional, List, Tuple
from collections import defaultdict
from deps import db

CANONICAL_VERSION = "2.0.0"


# ──────────────────────────────────────────────────────────────────
# Internal query helpers
# ──────────────────────────────────────────────────────────────────

def _dq(q: dict, field: str, date_from: Optional[str], date_to: Optional[str]):
    """Apply date range filter."""
    if date_from or date_to:
        q[field] = {}
        if date_from: q[field]["$gte"] = date_from
        if date_to:   q[field]["$lte"] = date_to


def _sq(q: dict, site_ids: Optional[List[str]]):
    """Apply site filter."""
    if site_ids:
        q["site_id"] = {"$in": site_ids}


# ──────────────────────────────────────────────────────────────────
# C1: Revenue
# ──────────────────────────────────────────────────────────────────

async def canonical_net_receipts(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Net government receipts after all deductions."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "receipt_date", date_from, date_to)
    docs = await db.govt_receipts.find(q, {"_id": 0, "net_amount": 1, "gross_amount": 1,
                                           "tds_deduction": 1, "gst_deduction": 1,
                                           "retention_deduction": 1, "other_deduction": 1}).to_list(10000)
    gross    = sum(d.get("gross_amount", 0)       for d in docs)
    tds      = sum(d.get("tds_deduction", 0)      for d in docs)
    gst      = sum(d.get("gst_deduction", 0)      for d in docs)
    ret      = sum(d.get("retention_deduction", 0)for d in docs)
    other    = sum(d.get("other_deduction", 0)    for d in docs)
    net      = sum(d.get("net_amount", 0)         for d in docs)
    effective_revenue = round(gross - ret, 2)
    return round(net, 2), {
        "function": "canonical_net_receipts",
        "formula": "SUM(govt_receipts.net_amount)",
        "collection": "govt_receipts",
        "exclusions": [],
        "gross": gross, "tds": tds, "gst_tds": gst,
        "retention": ret, "other_deductions": other,
        "effective_revenue": effective_revenue,
        "govt_expense": round(tds + gst + other, 2),
        "count": len(docs),
    }


async def canonical_other_income(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Other income (FD interest, misc, etc.)."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "income_date", date_from, date_to)
    docs = await db.other_income.find(q, {"_id": 0, "total_amount": 1}).to_list(10000)
    total = sum(d.get("total_amount", 0) for d in docs)
    return round(total, 2), {
        "function": "canonical_other_income",
        "formula": "SUM(other_income.total_amount)",
        "collection": "other_income",
        "count": len(docs),
    }


async def canonical_total_revenue(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Total revenue = effective_revenue (Gross - Retention) + other_income."""
    _, rev_d = await canonical_net_receipts(company_id, date_from, date_to, site_ids)
    eff_rev = rev_d["effective_revenue"]
    oi,  d2 = await canonical_other_income(company_id, date_from, date_to, site_ids)
    total = round(eff_rev + oi, 2)
    return total, {
        "function": "canonical_total_revenue",
        "formula": "effective_revenue(Gross-Retention) + other_income",
        "effective_revenue": eff_rev,
        "other_income": oi,
        "total": total,
        "breakdown": {"other_income": d2},
    }


# ──────────────────────────────────────────────────────────────────
# C2: Bills
# ──────────────────────────────────────────────────────────────────

async def canonical_bills(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
    include_transfers: bool = False,
) -> Tuple[float, dict]:
    """
    External bills total (canonical P&L amount).
    EXCLUDES site_transfer_bill by default (internal transfers are not P&L).
    Uses grand_total (includes tax/charges). Falls back to total_amount.
    """
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "bill_date", date_from, date_to)
    if not include_transfers:
        q["bill_type"] = {"$ne": "site_transfer_bill"}

    docs = await db.bills.find(q, {"_id": 0, "bill_type": 1, "grand_total": 1,
                                   "total_amount": 1, "site_id": 1, "party_id": 1}).to_list(10000)
    total = sum(d.get("grand_total", d.get("total_amount", 0)) for d in docs)

    by_type: dict = defaultdict(float)
    for d in docs:
        by_type[d.get("bill_type", "other")] += d.get("grand_total", d.get("total_amount", 0))

    return round(total, 2), {
        "function": "canonical_bills",
        "formula": "SUM(bills.grand_total) WHERE bill_type != 'site_transfer_bill'",
        "collection": "bills",
        "amount_field": "grand_total (falls back to total_amount)",
        "exclusions": ["site_transfer_bill"] if not include_transfers else [],
        "count": len(docs),
        "by_type": dict(by_type),
    }


async def canonical_transfer_bills(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Site-to-site transfer bills (internal only, excluded from P&L)."""
    q = {"company_id": company_id, "bill_type": "site_transfer_bill"}
    _sq(q, site_ids)
    _dq(q, "bill_date", date_from, date_to)
    docs = await db.bills.find(q, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(10000)
    total = sum(d.get("grand_total", d.get("total_amount", 0)) for d in docs)
    return round(total, 2), {
        "function": "canonical_transfer_bills",
        "formula": "SUM(bills.grand_total) WHERE bill_type == 'site_transfer_bill'",
        "note": "Internal transfers — excluded from P&L, shown separately",
        "count": len(docs),
    }


# ──────────────────────────────────────────────────────────────────
# C3: Payments
# ──────────────────────────────────────────────────────────────────

async def canonical_payments(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
    party_type_filter: Optional[str] = None,  # 'supplier' | 'non_supplier' | None=all
) -> Tuple[float, dict]:
    """Payment totals by party type.
    EXCLUDES source_module='salary' and source_module='loan' to prevent double counting.
    Salary is already counted in canonical_salary (overhead).
    Loan repayment cash is already reflected via canonical_interest (accrued).
    """
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "payment_date", date_from, date_to)
    if party_type_filter == "supplier":
        q["party_type"] = "supplier"
    elif party_type_filter == "non_supplier":
        q["party_type"] = {"$ne": "supplier"}
    # Exclude dual-write payments (already counted in overhead/interest)
    q["source_module"] = {"$nin": ["salary", "loan"]}

    docs = await db.payments.find(q, {"_id": 0, "amount": 1, "party_type": 1, "is_cash": 1}).to_list(10000)
    total   = sum(d.get("amount", 0) for d in docs)
    by_type = defaultdict(float)
    for d in docs:
        by_type[d.get("party_type", "other")] += d.get("amount", 0)
    cash_total = sum(d.get("amount", 0) for d in docs if d.get("is_cash"))
    bank_total = sum(d.get("amount", 0) for d in docs if not d.get("is_cash"))

    return round(total, 2), {
        "function": "canonical_payments",
        "formula": f"SUM(payments.amount) WHERE party_type={party_type_filter or 'all'} AND source_module NOT IN (salary, loan)",
        "collection": "payments",
        "exclusions": ["source_module=salary (counted in overhead)", "source_module=loan (counted in interest)"],
        "count": len(docs),
        "by_party_type": dict(by_type),
        "cash": cash_total, "bank": bank_total,
    }


# ──────────────────────────────────────────────────────────────────
# C4: Daily Kharch
# ──────────────────────────────────────────────────────────────────

async def canonical_daily_kharch(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """
    Daily Kharch = non-salary expenses.
    EXCLUDES expense_type='salary' (salary uses salary_payments as canonical source).
    """
    q = {"company_id": company_id, "expense_type": {"$ne": "salary"}}
    _sq(q, site_ids)
    _dq(q, "expense_date", date_from, date_to)
    docs = await db.expenses.find(q, {"_id": 0, "amount": 1, "category": 1}).to_list(10000)
    total = sum(d.get("amount", 0) for d in docs)
    by_cat = defaultdict(float)
    for d in docs:
        by_cat[d.get("category", "Other")] += d.get("amount", 0)
    return round(total, 2), {
        "function": "canonical_daily_kharch",
        "formula": "SUM(expenses.amount) WHERE expense_type != 'salary'",
        "collection": "expenses",
        "exclusions": ["expense_type=salary (use salary_payments for salary)"],
        "count": len(docs),
        "by_category": dict(by_cat),
    }


# ──────────────────────────────────────────────────────────────────
# C5: Salary (READ-ONLY from Salary Module)
# ──────────────────────────────────────────────────────────────────

async def canonical_salary(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> Tuple[float, dict]:
    """
    Salary total from Salary Module.
    READ-ONLY. Source: salary_payments collection.
    DO NOT use expenses WHERE expense_type='salary' — that is wrong.
    DO NOT modify salary_payments or salary_v2 router.
    """
    q = {"company_id": company_id}
    _dq(q, "payment_date", date_from, date_to)
    docs = await db.salary_payments.find(q, {"_id": 0, "amount": 1, "staff_id": 1}).to_list(10000)
    total = sum(d.get("amount", 0) for d in docs)
    return round(total, 2), {
        "function": "canonical_salary",
        "formula": "SUM(salary_payments.amount)",
        "collection": "salary_payments",  # FROZEN MODULE — read-only
        "wrong_source_banned": "expenses WHERE expense_type='salary'",
        "count": len(docs),
    }


# ──────────────────────────────────────────────────────────────────
# C6: Loan Interest (READ-ONLY from Loan Module)
# ──────────────────────────────────────────────────────────────────

async def canonical_interest(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> Tuple[float, dict]:
    """
    Loan interest accrued.
    READ-ONLY from Loan Module (loans_v2 + loan_schedule_v2).
    DO NOT use interest_entries (orphaned/legacy).
    Interest is COMPANY-LEVEL cost, not attributed to individual sites.
    """
    loan_ids = [l["id"] for l in await db.loans_v2.find(
        {"company_id": company_id, "status": "active"}, {"_id": 0, "id": 1}
    ).to_list(500)]

    if not loan_ids:
        return 0.0, {
            "function": "canonical_interest",
            "formula": "SUM(loan_schedule_v2.interest_due_final) for active loans_v2",
            "note": "No active loans",
            "loan_ids": [],
        }

    q = {"loan_id": {"$in": loan_ids}}
    if date_from or date_to:
        q["period_end_date"] = {}
        if date_from: q["period_end_date"]["$gte"] = date_from
        if date_to:   q["period_end_date"]["$lte"] = date_to

    agg = await db.loan_schedule_v2.aggregate([
        {"$match": q},
        {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}, "count": {"$sum": 1}}}
    ]).to_list(1)

    total = round(agg[0]["total"] if agg else 0, 2)
    count = agg[0]["count"] if agg else 0

    return total, {
        "function": "canonical_interest",
        "formula": "SUM(loan_schedule_v2.interest_due_final) for active loans_v2",
        "collections": ["loans_v2", "loan_schedule_v2"],
        "wrong_source_banned": "interest_entries (orphaned/legacy)",
        "loan_count": len(loan_ids),
        "schedule_entries": count,
        "note": "Company-level cost only. Not attributed to individual sites.",
    }


# ──────────────────────────────────────────────────────────────────
# C7: BG Charges
# ──────────────────────────────────────────────────────────────────

async def canonical_bg_charges(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Bank Guarantee charges. Site-tagged (not company-level)."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "expense_date", date_from, date_to)
    docs = await db.bg_expenses.find(q, {"_id": 0, "amount": 1, "site_id": 1}).to_list(10000)
    total = sum(d.get("amount", 0) for d in docs)
    return round(total, 2), {
        "function": "canonical_bg_charges",
        "formula": "SUM(bg_expenses.amount)",
        "collection": "bg_expenses",
        "note": "Site-tagged. Not company-level.",
        "count": len(docs),
    }


# ──────────────────────────────────────────────────────────────────
# C8: Roznamcha/Wallet Expenses
# ──────────────────────────────────────────────────────────────────

async def canonical_roznamcha(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Wallet/Roznamcha expenses."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    docs = await db.roznamcha_expenses.find(q, {"_id": 0, "amount": 1,
                                                "entry_date": 1, "expense_date": 1}).to_list(10000)
    if date_from or date_to:
        def _in_range(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        docs = [d for d in docs if _in_range(d)]
    total = sum(d.get("amount", 0) for d in docs)
    return round(total, 2), {
        "function": "canonical_roznamcha",
        "formula": "SUM(roznamcha_expenses.amount)",
        "collection": "roznamcha_expenses",
        "date_field": "entry_date or expense_date",
        "count": len(docs),
    }


# ──────────────────────────────────────────────────────────────────
# C9: P2 Commission (READ-ONLY from P2 module)
# ──────────────────────────────────────────────────────────────────

async def canonical_p2_commission(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """P2 commission cost. READ-ONLY from P2 module."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "deal_date", date_from, date_to)
    docs = await db.p2_deals.find(q, {"_id": 0, "commission_amount": 1}).to_list(10000)
    total = sum(d.get("commission_amount", 0) for d in docs)
    return round(total, 2), {
        "function": "canonical_p2_commission",
        "formula": "SUM(p2_deals.commission_amount)",
        "collection": "p2_deals",  # FROZEN MODULE — read-only
        "count": len(docs),
    }


# ──────────────────────────────────────────────────────────────────
# C10: Govt Expense (Rule 3: TDS + GST + Other deductions from Gross Receipt)
# ──────────────────────────────────────────────────────────────────

async def canonical_govt_expense(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Govt deductions (TDS + GST + Other) as expense. Retention excluded (receivable)."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "receipt_date", date_from, date_to)
    docs = await db.govt_receipts.find(q, {"_id": 0, "tds_deduction": 1,
                                           "gst_deduction": 1, "other_deduction": 1}).to_list(10000)
    tds   = sum(d.get("tds_deduction", 0) for d in docs)
    gst   = sum(d.get("gst_deduction", 0) for d in docs)
    other = sum(d.get("other_deduction", 0) for d in docs)
    total = round(tds + gst + other, 2)
    return total, {
        "function": "canonical_govt_expense",
        "formula": "SUM(tds_deduction + gst_deduction + other_deduction) from govt_receipts",
        "collection": "govt_receipts",
        "note": "Rule 3: TDS/GST/Other are permanent deductions (expense). Retention excluded (receivable).",
        "tds": round(tds, 2), "gst": round(gst, 2), "other": round(other, 2),
        "count": len(docs),
    }


# ──────────────────────────────────────────────────────────────────
# C11: Overhead (now includes Govt Expense)
# ──────────────────────────────────────────────────────────────────

async def canonical_overhead(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Total overhead = dk + salary + roznamcha + p2_commission + bg_charges + govt_expense."""
    dk,    dk_d  = await canonical_daily_kharch(company_id, date_from, date_to, site_ids)
    sal,   sal_d = await canonical_salary(company_id, date_from, date_to)
    roz,   roz_d = await canonical_roznamcha(company_id, date_from, date_to, site_ids)
    p2,    p2_d  = await canonical_p2_commission(company_id, date_from, date_to, site_ids)
    bg,    bg_d  = await canonical_bg_charges(company_id, date_from, date_to, site_ids)
    ge,    ge_d  = await canonical_govt_expense(company_id, date_from, date_to, site_ids)
    total = round(dk + sal + roz + p2 + bg + ge, 2)
    return total, {
        "function": "canonical_overhead",
        "formula": "dk + salary + roznamcha + p2_commission + bg_charges + govt_expense",
        "breakdown": {"dk": dk, "salary": sal, "roznamcha": roz, "p2_commission": p2,
                      "bg_charges": bg, "govt_expense": ge},
        "total": total,
    }


# ──────────────────────────────────────────────────────────────────
# C12 + C13: Gross Profit + Net Profit
# ──────────────────────────────────────────────────────────────────

async def canonical_gross_profit(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """
    Gross Profit = effective_revenue - bills - non_supplier_payments - overhead.
    effective_revenue = Gross - Retention (Rule 2+3: govt deductions in overhead, not revenue).
    """
    _, rev_d = await canonical_net_receipts(company_id, date_from, date_to, site_ids)
    eff_rev  = rev_d["effective_revenue"]
    bills,   _ = await canonical_bills(company_id, date_from, date_to, site_ids)
    nsup,    _ = await canonical_payments(company_id, date_from, date_to, site_ids, "non_supplier")
    overhead,_ = await canonical_overhead(company_id, date_from, date_to, site_ids)
    gp = round(eff_rev - bills - nsup - overhead, 2)
    return gp, {
        "function": "canonical_gross_profit",
        "formula": "effective_revenue(Gross-Retention) - bills - non_supplier_payments - overhead(incl.govt_expense)",
        "note": "Revenue = Gross - Retention. Govt deductions (TDS+GST+Other) are in overhead. Profit stays same.",
        "effective_revenue": eff_rev, "bills": bills,
        "non_supplier_payments": nsup, "overhead": overhead,
    }


async def canonical_net_profit(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """
    Net Profit = (effective_revenue + other_income) - bills - non_supplier_payments - overhead - interest.
    effective_revenue = Gross - Retention.
    """
    _, rev_d = await canonical_net_receipts(company_id, date_from, date_to, site_ids)
    eff_rev  = rev_d["effective_revenue"]
    oi,      _ = await canonical_other_income(company_id, date_from, date_to, site_ids)
    total_rev  = round(eff_rev + oi, 2)
    bills,     _ = await canonical_bills(company_id, date_from, date_to, site_ids)
    nsup,      _ = await canonical_payments(company_id, date_from, date_to, site_ids, "non_supplier")
    overhead,  _ = await canonical_overhead(company_id, date_from, date_to, site_ids)
    interest,  _ = await canonical_interest(company_id, date_from, date_to)
    np = round(total_rev - bills - nsup - overhead - interest, 2)
    return np, {
        "function": "canonical_net_profit",
        "formula": "(effective_revenue + other_income) - bills - non_supplier_payments - overhead(incl.govt_expense) - interest",
        "effective_revenue": eff_rev, "other_income": oi, "total_revenue": total_rev,
        "bills": bills, "non_supplier_payments": nsup, "overhead": overhead, "interest": interest,
    }


# ──────────────────────────────────────────────────────────────────
# C13: Party Outstanding
# ──────────────────────────────────────────────────────────────────

async def canonical_party_outstanding(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
    party_types: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """
    Total outstanding payable to all parties.
    Formula: SUM(bills.grand_total) - SUM(payments.amount) + opening_balance per party.
    EXCLUDES site_transfer_bill.
    INCLUDES opening_balance.
    """
    # Fetch parties
    pq: dict = {"company_id": company_id, "status": "active"}
    if party_types:
        pq["party_type"] = {"$in": party_types}
    parties = await db.parties.find(pq, {"_id": 0, "id": 1, "name": 1,
                                         "opening_balance": 1, "opening_balance_type": 1,
                                         "party_type": 1}).to_list(5000)

    # Batch fetch all bills + payments
    bq: dict = {"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}}
    if site_ids: bq["site_id"] = {"$in": site_ids}
    if date_from or date_to: bq.setdefault("bill_date", {}); bq["bill_date"] = {}; \
        (date_from and bq["bill_date"].__setitem__("$gte", date_from)) or None; \
        (date_to   and bq["bill_date"].__setitem__("$lte", date_to))   or None
    all_bills = await db.bills.find(bq, {"_id": 0, "party_id": 1,
                                        "grand_total": 1, "total_amount": 1}).to_list(50000)
    bills_by_party: dict = defaultdict(float)
    for b in all_bills:
        bills_by_party[b["party_id"]] += b.get("grand_total", b.get("total_amount", 0))

    payq: dict = {"company_id": company_id}
    if site_ids: payq["site_id"] = {"$in": site_ids}
    if date_from or date_to: payq.setdefault("payment_date", {}); payq["payment_date"] = {}; \
        (date_from and payq["payment_date"].__setitem__("$gte", date_from)) or None; \
        (date_to   and payq["payment_date"].__setitem__("$lte", date_to))   or None
    all_pmts = await db.payments.find(payq, {"_id": 0, "party_id": 1, "amount": 1}).to_list(50000)
    pmts_by_party: dict = defaultdict(float)
    for p in all_pmts:
        pmts_by_party[p["party_id"]] += p.get("amount", 0)

    total_payable = 0.0
    party_details = []
    for party in parties:
        pid = party["id"]
        ob_type = party.get("opening_balance_type", "")
        ob = party.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        billed = bills_by_party.get(pid, 0)
        paid   = pmts_by_party.get(pid, 0)
        due    = round(billed - paid + ob, 2)
        if abs(due) > 0:
            party_details.append({"party": party["name"], "type": party.get("party_type"),
                                   "billed": billed, "paid": paid, "ob": ob, "due": due})
            if due > 0:
                total_payable += due

    return round(total_payable, 2), {
        "function": "canonical_party_outstanding",
        "formula": "SUM(bills.grand_total - payments.amount + opening_balance) per party, excl site_transfer_bill",
        "exclusions": ["site_transfer_bill"],
        "includes": ["opening_balance"],
        "parties_with_due": len(party_details),
        "total_payable": total_payable,
    }


# ──────────────────────────────────────────────────────────────────
# MASTER SNAPSHOT: all canonical values in one call
# ──────────────────────────────────────────────────────────────────

async def canonical_snapshot(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> dict:
    """
    Compute ALL canonical values in one call.
    Used by integration tests and debug mode.
    Returns a dict with all values + definitions.
    """
    net_rev, d1   = await canonical_net_receipts(company_id, date_from, date_to, site_ids)
    eff_rev       = d1["effective_revenue"]
    oi,      d2   = await canonical_other_income(company_id, date_from, date_to, site_ids)
    total_rev     = round(eff_rev + oi, 2)
    bills,   d3   = await canonical_bills(company_id, date_from, date_to, site_ids)
    xfer,    d4   = await canonical_transfer_bills(company_id, date_from, date_to, site_ids)
    all_pmts, d5  = await canonical_payments(company_id, date_from, date_to, site_ids)
    nsup,    d6   = await canonical_payments(company_id, date_from, date_to, site_ids, "non_supplier")
    sup_pmt, d7   = await canonical_payments(company_id, date_from, date_to, site_ids, "supplier")
    dk,      d8   = await canonical_daily_kharch(company_id, date_from, date_to, site_ids)
    sal,     d9   = await canonical_salary(company_id, date_from, date_to)
    interest,d10  = await canonical_interest(company_id, date_from, date_to)
    bg,      d11  = await canonical_bg_charges(company_id, date_from, date_to, site_ids)
    roz,     d12  = await canonical_roznamcha(company_id, date_from, date_to, site_ids)
    p2,      d13  = await canonical_p2_commission(company_id, date_from, date_to, site_ids)
    ge,      d14  = await canonical_govt_expense(company_id, date_from, date_to, site_ids)
    overhead      = round(dk + sal + roz + p2 + bg + ge, 2)
    gross_profit  = round(eff_rev - bills - nsup - overhead, 2)
    net_profit    = round(total_rev - bills - nsup - overhead - interest, 2)
    outstanding,d15 = await canonical_party_outstanding(company_id, date_from, date_to, site_ids)

    return {
        "canonical_version":  CANONICAL_VERSION,
        "filters": {
            "company_id":  company_id,
            "date_from":   date_from,
            "date_to":     date_to,
            "site_ids":    site_ids,
        },
        "values": {
            "net_receipts":     net_rev,
            "effective_revenue": eff_rev,
            "other_income":     oi,
            "total_revenue":    total_rev,
            "bills_external":   bills,
            "bills_transfers":  xfer,
            "payments_total":   all_pmts,
            "payments_supplier":sup_pmt,
            "payments_nonsup":  nsup,
            "daily_kharch":     dk,
            "salary":           sal,
            "interest":         interest,
            "bg_charges":       bg,
            "roznamcha":        roz,
            "p2_commission":    p2,
            "govt_expense":     ge,
            "overhead":         overhead,
            "gross_profit":     gross_profit,
            "net_profit":       net_profit,
            "total_outstanding":outstanding,
        },
        "definitions": {
            "net_receipts": d1,
            "other_income": d2,
            "bills":        d3,
            "transfers":    d4,
            "payments":     d5,
            "daily_kharch": d8,
            "salary":       d9,
            "interest":     d10,
            "bg_charges":   d11,
            "roznamcha":    d12,
            "p2_commission":d13,
            "govt_expense": d14,
        },
    }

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
from profit_rules import GOVT_INCOME_EXPR, GOVT_COST_EXPR
from typing import Optional, List, Tuple
from collections import defaultdict
from payment_mirrors import CASH_MIRROR_MODULES
from deps import db
from rejected_rule import counted, counting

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
    agg_pipeline = [
        {"$match": q},
        {"$group": {
            "_id": None,
            "gross": {"$sum": {"$ifNull": ["$gross_amount", 0]}},
            "tds": {"$sum": {"$ifNull": ["$tds_deduction", 0]}},
            "gst": {"$sum": {"$ifNull": ["$gst_deduction", 0]}},
            "ret": {"$sum": {"$ifNull": ["$retention_deduction", 0]}},
            "other": {"$sum": {"$ifNull": ["$other_deduction", 0]}},
            "net": {"$sum": {"$ifNull": ["$net_amount", 0]}},
            "recognized": {"$sum": GOVT_INCOME_EXPR},
            "classified_expense": {"$sum": GOVT_COST_EXPR},
            "count": {"$sum": 1},
        }},
    ]
    agg = await db.govt_receipts.aggregate(counted(agg_pipeline)).to_list(1)
    if agg:
        r = agg[0]
        gross, tds, gst, ret, other, net = r["gross"], r["tds"], r["gst"], r["ret"], r["other"], r["net"]
        doc_count = r["count"]
    else:
        gross = tds = gst = ret = other = net = 0
        doc_count = 0
    effective_revenue = round(agg[0]["recognized"] if agg else 0, 2)
    return round(net, 2), {
        "function": "canonical_net_receipts",
        "formula": "SUM(govt_receipts.net_amount)",
        "collection": "govt_receipts",
        "exclusions": [],
        "gross": gross, "tds": tds, "gst_tds": gst,
        "retention": ret, "other_deductions": other,
        "effective_revenue": effective_revenue,
        "govt_expense": round(agg[0]["classified_expense"] if agg else 0, 2),
        "recognition_basis": "V2 explicit source recognition plus dated settlements; legacy gross minus retention preserved",
        "count": doc_count,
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
    agg = await db.other_income.aggregate(counted([
        {"$match": q},
        {"$group": {"_id": None, "total": {"$sum": "$total_amount"}, "count": {"$sum": 1}}},
    ])).to_list(1)
    total = agg[0]["total"] if agg else 0
    doc_count = agg[0]["count"] if agg else 0
    fd_rows = await db.fd_income.aggregate([
        {"$match": counting(q)}, {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        {"$project": {"_id": 0, "total": 1, "count": 1}}], maxTimeMS=10000).to_list(1)
    fd_interest = fd_rows[0]["total"] if fd_rows else 0
    total += fd_interest
    return round(total, 2), {
        "function": "canonical_other_income",
        "formula": "SUM(other_income.total_amount) + SUM(fd_income.amount including dated reversals)",
        "collection": "other_income + fd_income",
        "fd_actual_interest": round(fd_interest, 2),
        "count": doc_count,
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

    # Use aggregate to avoid to_list(10000) truncation on large collections
    agg_pipeline = [
        {"$match": counting(q)},
        {"$group": {
            "_id": {"$ifNull": ["$bill_type", "other"]},
            "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
            "count": {"$sum": 1},
        }},
    ]
    agg_result = await db.bills.aggregate(agg_pipeline).to_list(100)
    total = sum(r["total"] for r in agg_result)
    doc_count = sum(r["count"] for r in agg_result)
    by_type = {r["_id"]: round(r["total"], 2) for r in agg_result}

    return round(total, 2), {
        "function": "canonical_bills",
        "formula": "SUM(bills.grand_total) WHERE bill_type != 'site_transfer_bill'",
        "collection": "bills",
        "amount_field": "grand_total (falls back to total_amount)",
        "exclusions": ["site_transfer_bill"] if not include_transfers else [],
        "count": doc_count,
        "by_type": by_type,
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
    agg = await db.bills.aggregate([
        {"$match": counting(q)},
        {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}},
    ]).to_list(1)
    total = round(agg[0]["total"] if agg else 0, 2)
    doc_count = agg[0]["count"] if agg else 0
    return total, {
        "function": "canonical_transfer_bills",
        "formula": "SUM(bills.grand_total) WHERE bill_type == 'site_transfer_bill'",
        "note": "Internal transfers — excluded from P&L, shown separately",
        "count": doc_count,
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
    cost_only: bool = False,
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
    q["source_module"] = {"$nin": CASH_MIRROR_MODULES}
    if cost_only:
        # Owner rule 2026-11-23: a wallet payment to a non-supplier individual is kharcha here (its wallet row no longer is).
        from profit_rules import COST_MIRROR_MODULES, WALLET_SPEND, OWN_ENGINE_TYPES
        q["source_module"] = {"$nin": COST_MIRROR_MODULES}
        q["cost_basis"] = {"$ne": "liability_settlement"}
        q["$nor"] = [{"source_module": WALLET_SPEND, "party_type": {"$in": OWN_ENGINE_TYPES}}]

    # Use aggregate to avoid to_list(10000) truncation on large collections
    agg_pipeline = [
        {"$match": q},
        {"$group": {
            "_id": {
                "party_type": {"$ifNull": ["$party_type", "other"]},
                "is_cash": {"$ifNull": ["$is_cash", False]},
            },
            "total": {"$sum": "$amount"},
            "count": {"$sum": 1},
        }},
    ]
    agg_result = await db.payments.aggregate(counted(agg_pipeline)).to_list(100)
    total = sum(r["total"] for r in agg_result)
    doc_count = sum(r["count"] for r in agg_result)
    by_type = defaultdict(float)
    cash_total = 0.0
    bank_total = 0.0
    for r in agg_result:
        by_type[r["_id"]["party_type"]] += r["total"]
        if r["_id"]["is_cash"]:
            cash_total += r["total"]
        else:
            bank_total += r["total"]

    return round(total, 2), {
        "function": "canonical_payments",
        "formula": f"SUM(payments.amount) WHERE party_type={party_type_filter or 'all'} AND source_module NOT IN (salary, loan)",
        "collection": "payments",
        "exclusions": ["source_module=salary (counted in overhead)", "source_module=loan (counted in interest)"],
        "count": doc_count,
        "by_party_type": dict(by_type),
        "cash": round(cash_total, 2), "bank": round(bank_total, 2),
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
    # Use aggregate to avoid to_list(10000) truncation on large collections
    agg_pipeline = [
        {"$match": q},
        {"$group": {
            "_id": {"$ifNull": ["$category", "Other"]},
            "total": {"$sum": "$amount"},
            "count": {"$sum": 1},
        }},
    ]
    agg_result = await db.expenses.aggregate(counted(agg_pipeline)).to_list(500)
    total = sum(r["total"] for r in agg_result)
    doc_count = sum(r["count"] for r in agg_result)
    by_cat = {r["_id"]: round(r["total"], 2) for r in agg_result}
    return round(total, 2), {
        "function": "canonical_daily_kharch",
        "formula": "SUM(expenses.amount) WHERE expense_type != 'salary'",
        "collection": "expenses",
        "exclusions": ["expense_type=salary (use salary_payments for salary)"],
        "count": doc_count,
        "by_category": by_cat,
    }


# ──────────────────────────────────────────────────────────────────
# C5: Salary (READ-ONLY from Salary Module)
# ──────────────────────────────────────────────────────────────────

async def canonical_salary(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """V2 accrued gross payroll cost; explicitly preserved legacy cash basis."""
    from staff_financials import salary_cost_total
    total, definition = await salary_cost_total(company_id, date_from, date_to, site_ids, share=True)
    return total, {"function": "canonical_salary", **definition}


# ──────────────────────────────────────────────────────────────────
# C6: Loan Interest (READ-ONLY from Loan Module)
# ──────────────────────────────────────────────────────────────────

async def canonical_interest(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """
    Loan interest accrued.
    READ-ONLY from Loan Module (loans_v2 + loan_schedule_v2).
    DO NOT use interest_entries (orphaned/legacy).
    Uses recorded loan site attribution; unassigned legacy cost stays company-level.
    """
    from loan_interest_cost import accrued_loan_cost
    return await accrued_loan_cost(company_id, date_from, date_to, site_ids)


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
    agg = await db.bg_expenses.aggregate([
        {"$match": counting(q)},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
    ]).to_list(1)
    total = round(agg[0]["total"] if agg else 0, 2)
    doc_count = agg[0]["count"] if agg else 0
    return total, {
        "function": "canonical_bg_charges",
        "formula": "SUM(bg_expenses.amount)",
        "collection": "bg_expenses",
        "note": "Site-tagged. Not company-level.",
        "count": doc_count,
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
    """Wallet category kharch only: money given to a party from a wallet is that party's payment, never a second cost."""
    q = {"company_id": company_id, "party_id": {"$in": [None, ""]}}
    _sq(q, site_ids)
    # Roznamcha: use entry_date if available, else expense_date (same as original Python logic)
    pipeline = [{"$match": q}]
    if date_from or date_to:
        # Compute effective date: entry_date takes priority over expense_date
        pipeline.append({"$addFields": {
            "_eff_date": {"$ifNull": ["$entry_date", "$expense_date"]}
        }})
        date_cond = {}
        if date_from: date_cond["$gte"] = date_from
        if date_to:   date_cond["$lte"] = date_to
        pipeline.append({"$match": {"_eff_date": date_cond}})
    pipeline.append({"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}})
    agg = await db.roznamcha_expenses.aggregate(counted(pipeline)).to_list(1)
    total = round(agg[0]["total"] if agg else 0, 2)
    doc_count = agg[0]["count"] if agg else 0
    return total, {
        "function": "canonical_roznamcha",
        "formula": "SUM(roznamcha_expenses.amount) WHERE no party (category kharch)",
        "collection": "roznamcha_expenses",
        "date_field": "entry_date (priority) or expense_date (fallback)",
        "count": doc_count,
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
    """Historical commission contract, read-only and assigned to the office site."""
    from p2_reconciliation import commission_cost
    total, definition = await commission_cost(company_id, date_from, date_to, site_ids)
    return total, {"function": "canonical_p2_commission", **definition}


# ──────────────────────────────────────────────────────────────────
# C10: Govt Expense (Rule 3: TDS + GST + Other deductions from Gross Receipt)
# ──────────────────────────────────────────────────────────────────

async def canonical_govt_expense(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Explicit source-classified expense; preserve the previous basis for legacy rows."""
    q = {"company_id": company_id}
    _sq(q, site_ids)
    _dq(q, "receipt_date", date_from, date_to)
    agg = await db.govt_receipts.aggregate(counted([
        {"$match": q},
        {"$group": {
            "_id": None,
            "tds": {"$sum": {"$ifNull": ["$tds_deduction", 0]}},
            "gst": {"$sum": {"$ifNull": ["$gst_deduction", 0]}},
            "other": {"$sum": {"$ifNull": ["$other_deduction", 0]}},
            "classified": {"$sum": GOVT_COST_EXPR},
            "count": {"$sum": 1},
        }},
    ])).to_list(1)
    if agg:
        tds, gst, other = agg[0]["tds"], agg[0]["gst"], agg[0]["other"]
        doc_count = agg[0]["count"]
    else:
        tds = gst = other = 0
        doc_count = 0
    total = round(agg[0]["classified"] if agg else 0, 2)
    return total, {
        "function": "canonical_govt_expense",
        "formula": "SUM(TDS + GST + Other) on the receipt date (owner rule: every deduction is kharcha; a refund is income when it comes)",
        "collection": "govt_receipts",
        "note": "Owner rule: every TDS / GST / other deduction is kharcha on the receipt date; retention is income only when it comes.",
        "tds": round(tds, 2), "gst": round(gst, 2), "other": round(other, 2),
        "count": doc_count,
    }


# ──────────────────────────────────────────────────────────────────
# C11: Overhead (now includes Govt Expense)
# ──────────────────────────────────────────────────────────────────

async def canonical_fd_loss(company_id, date_from=None, date_to=None, site_ids=None):
    query = {"company_id": company_id}
    _sq(query, site_ids)
    _dq(query, "movement_date", date_from, date_to)
    rows = await db.fd_cash_movements.aggregate([
        {"$match": counting(query)}, {"$group": {"_id": None, "total": {"$sum": "$principal_loss"}}},
        {"$project": {"_id": 0, "total": 1}}], maxTimeMS=10000).to_list(1)
    return round(rows[0]["total"] if rows else 0, 2), {"basis": "dated_explicit_deposit_principal_loss_including_contras_not_principal_cash"}


async def canonical_pc(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """PC (govt officers) entries; a reversal is a minus row."""
    from profit_rules import pc_by_site
    rows = await pc_by_site(company_id, date_from, date_to, site_ids)
    return round(sum(r["total"] for r in rows.values()), 2), {
        "function": "canonical_pc", "formula": "SUM(pc_entries.amount)", "collection": "pc_entries",
        "count": sum(r["count"] for r in rows.values())}


async def canonical_overhead(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
) -> Tuple[float, dict]:
    """Total overhead = dk + salary + roznamcha + p2_commission + bg_charges + govt_expense."""
    dk,    dk_d  = await canonical_daily_kharch(company_id, date_from, date_to, site_ids)
    sal,   sal_d = await canonical_salary(company_id, date_from, date_to, site_ids)
    roz,   roz_d = await canonical_roznamcha(company_id, date_from, date_to, site_ids)
    p2,    p2_d  = await canonical_p2_commission(company_id, date_from, date_to, site_ids)
    bg,    bg_d  = await canonical_bg_charges(company_id, date_from, date_to, site_ids)
    ge,    ge_d  = await canonical_govt_expense(company_id, date_from, date_to, site_ids)
    fd_loss, _ = await canonical_fd_loss(company_id, date_from, date_to, site_ids)
    pc, _ = await canonical_pc(company_id, date_from, date_to, site_ids)
    total = round(dk + sal + roz + p2 + bg + ge + fd_loss + pc, 2)
    return total, {
        "function": "canonical_overhead",
        "formula": "dk + salary + roznamcha(category kharch) + p2_commission + bg_charges + govt_expense + pc",
        "breakdown": {"dk": dk, "salary": sal, "roznamcha": roz, "p2_commission": p2,
                      "bg_charges": bg, "govt_expense": ge, "fd_principal_loss": fd_loss, "pc": pc},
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
    nsup,    _ = await canonical_payments(company_id, date_from, date_to, site_ids, "non_supplier", cost_only=True)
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
    nsup,      _ = await canonical_payments(company_id, date_from, date_to, site_ids, "non_supplier", cost_only=True)
    overhead,  _ = await canonical_overhead(company_id, date_from, date_to, site_ids)
    interest,  _ = await canonical_interest(company_id, date_from, date_to, site_ids)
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
                                         "party_type": 1}).to_list(None)

    # Batch fetch bills by party using aggregate (avoids to_list truncation)
    bq: dict = {"company_id": company_id, "bill_type": {"$ne": "site_transfer_bill"}}
    if site_ids: bq["site_id"] = {"$in": site_ids}
    if date_from or date_to: bq.setdefault("bill_date", {}); bq["bill_date"] = {}; \
        (date_from and bq["bill_date"].__setitem__("$gte", date_from)) or None; \
        (date_to   and bq["bill_date"].__setitem__("$lte", date_to))   or None
    bills_agg = await db.bills.aggregate([
        {"$match": counting(bq)},
        {"$group": {"_id": "$party_id", "total": {"$sum": {"$subtract": [{"$ifNull": ["$grand_total", "$total_amount"]}, {"$ifNull": ["$withholding_amount", 0]}]}}}},
    ]).to_list(None)
    bills_by_party: dict = {r["_id"]: r["total"] for r in bills_agg}

    payq: dict = {"company_id": company_id}
    if site_ids: payq["site_id"] = {"$in": site_ids}
    if date_from or date_to: payq.setdefault("payment_date", {}); payq["payment_date"] = {}; \
        (date_from and payq["payment_date"].__setitem__("$gte", date_from)) or None; \
        (date_to   and payq["payment_date"].__setitem__("$lte", date_to))   or None
    pmts_agg = await db.payments.aggregate(counted([
        {"$match": payq},
        {"$group": {"_id": "$party_id", "total": {"$sum": "$amount"}}},
    ])).to_list(None)
    pmts_by_party: dict = {r["_id"]: r["total"] for r in pmts_agg}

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
    nsup_cost, _  = await canonical_payments(company_id, date_from, date_to, site_ids, "non_supplier", cost_only=True)
    sup_pmt, d7   = await canonical_payments(company_id, date_from, date_to, site_ids, "supplier")
    dk,      d8   = await canonical_daily_kharch(company_id, date_from, date_to, site_ids)
    sal,     d9   = await canonical_salary(company_id, date_from, date_to, site_ids)
    interest,d10  = await canonical_interest(company_id, date_from, date_to, site_ids)
    bg,      d11  = await canonical_bg_charges(company_id, date_from, date_to, site_ids)
    roz,     d12  = await canonical_roznamcha(company_id, date_from, date_to, site_ids)
    p2,      d13  = await canonical_p2_commission(company_id, date_from, date_to, site_ids)
    ge,      d14  = await canonical_govt_expense(company_id, date_from, date_to, site_ids)
    fd_loss, d16  = await canonical_fd_loss(company_id, date_from, date_to, site_ids)
    pc,      d17  = await canonical_pc(company_id, date_from, date_to, site_ids)
    overhead      = round(dk + sal + roz + p2 + bg + ge + fd_loss + pc, 2)
    gross_profit  = round(eff_rev - bills - nsup_cost - overhead, 2)
    net_profit    = round(total_rev - bills - nsup_cost - overhead - interest, 2)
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
            "non_supplier_cash_cost": nsup_cost,
            "daily_kharch":     dk,
            "salary":           sal,
            "interest":         interest,
            "bg_charges":       bg,
            "roznamcha":        roz,
            "p2_commission":    p2,
            "govt_expense":     ge,
            "fd_principal_loss": fd_loss,
            "pc":               pc,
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
            "fd_principal_loss": d16,
            "pc":           d17,
        },
    }

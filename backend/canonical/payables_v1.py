"""
B2-B SSOT Canonical Payables v1
================================
Single source of truth for the 5 core payable totals.
Calls oracle.py helpers ONLY — never re-implements sums inline.

Rules (locked):
  R1: No formula changes.
  R2: No breaking changes to existing endpoints.
  R3: Feature flag CANON_PAYABLES_V1 default OFF.
  R4: Rollback = 1-line flag disable.
  R5: Proof-only acceptance (parity artifact must show 0 diffs).
  R6: Tenant-safety — all queries company_id scoped.

Known drift (documented, not fixed here):
  DRIFT-1: oracle.canonical_payments(non_supplier) uses party_type != 'supplier'
           but reports_simple uses party_type NOT IN get_payable_party_types()
           which includes ['supplier','subcontractor','labour_contractor'].
           Result: oracle "non_supplier" INCLUDES subcontractor/labour payments.
           The endpoint EXCLUDES them from non_supplier_cost.
"""
import logging
from typing import Optional, List
from report_logic_canonical.oracle import (
    canonical_bills,
    canonical_payments,
    canonical_party_outstanding,
    canonical_daily_kharch,
    canonical_salary,
    canonical_roznamcha,
    canonical_p2_commission,
    canonical_bg_charges,
    canonical_interest,
    canonical_net_receipts,
    canonical_other_income,
    CANONICAL_VERSION,
)
from deps import db
from site_status import counted_sites

logger = logging.getLogger("canonical.payables_v1")

PAYABLES_V1_VERSION = "1.0.0"


async def compute_payables_core_v1(
    company_id: str,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[List[str]] = None,
    include_office: bool = True,
    debug: bool = False,
) -> dict:
    """
    Core payables computation using ONLY oracle.py canonical helpers.

    Returns normalized dict with the 5 key totals:
      1. purchase_total   — SUM(bills.grand_total) excl site_transfer_bill
      2. paid_total       — SUM(payments.amount) all types
      3. outstanding_total— bills - payments + opening_balance per party
      4. office           — office site breakdown
      5. by_site          — per-site purchase/paid/outstanding

    All values come from oracle.py — no inline DB queries.
    """
    # Resolve sites for office filtering
    all_sites = await db.sites.find(
        counted_sites({"company_id": company_id}),
        {"_id": 0, "id": 1, "name": 1, "is_office": 1}
    ).to_list(500)

    target_sites = all_sites
    if site_ids:
        target_sites = [s for s in all_sites if s["id"] in site_ids]
    if not include_office:
        target_sites = [s for s in target_sites if not s.get("is_office")]

    active_ids = [s["id"] for s in target_sites]
    # Pass None to oracle when no site filter (query all company data)
    oracle_site_ids = active_ids if site_ids else None

    # === 1. Total Purchase (canonical_bills) ===
    purchase_total, purchase_def = await canonical_bills(
        company_id, date_from, date_to, oracle_site_ids
    )

    # === 2. Total Paid (canonical_payments) ===
    paid_total, paid_def = await canonical_payments(
        company_id, date_from, date_to, oracle_site_ids
    )
    paid_supplier, _ = await canonical_payments(
        company_id, date_from, date_to, oracle_site_ids, "supplier"
    )
    # NOTE: DRIFT-1 — oracle non_supplier uses != 'supplier' only
    paid_non_supplier, _ = await canonical_payments(
        company_id, date_from, date_to, oracle_site_ids, "non_supplier"
    )

    # === 3. Total Outstanding (canonical_party_outstanding) ===
    outstanding_total, outstanding_def = await canonical_party_outstanding(
        company_id, date_from, date_to, oracle_site_ids
    )

    # === 4. Revenue ===
    net_receipts, _ = await canonical_net_receipts(
        company_id, date_from, date_to, oracle_site_ids
    )
    other_income, _ = await canonical_other_income(
        company_id, date_from, date_to, oracle_site_ids
    )
    total_revenue = round(net_receipts + other_income, 2)

    # === 5. Overhead components ===
    daily_kharch, _ = await canonical_daily_kharch(
        company_id, date_from, date_to, oracle_site_ids
    )
    salary, _ = await canonical_salary(company_id, date_from, date_to)
    roznamcha, _ = await canonical_roznamcha(
        company_id, date_from, date_to, oracle_site_ids
    )
    p2_commission, _ = await canonical_p2_commission(
        company_id, date_from, date_to, oracle_site_ids
    )
    bg_charges, _ = await canonical_bg_charges(
        company_id, date_from, date_to, oracle_site_ids
    )
    interest, _ = await canonical_interest(company_id, date_from, date_to)

    overhead = round(daily_kharch + salary + roznamcha + p2_commission + bg_charges, 2)

    # === 6. Site-wise breakdown ===
    by_site = []
    for site in target_sites:
        sid = site["id"]
        s_bills, _ = await canonical_bills(company_id, date_from, date_to, [sid])
        s_paid, _ = await canonical_payments(company_id, date_from, date_to, [sid])
        s_paid_sup, _ = await canonical_payments(company_id, date_from, date_to, [sid], "supplier")
        s_paid_nonsup, _ = await canonical_payments(company_id, date_from, date_to, [sid], "non_supplier")
        s_dk, _ = await canonical_daily_kharch(company_id, date_from, date_to, [sid])
        s_roznamcha, _ = await canonical_roznamcha(company_id, date_from, date_to, [sid])
        s_p2, _ = await canonical_p2_commission(company_id, date_from, date_to, [sid])
        s_bg, _ = await canonical_bg_charges(company_id, date_from, date_to, [sid])
        s_other_cost = round(s_dk + s_roznamcha + s_p2 + s_bg, 2)
        by_site.append({
            "site_id": sid,
            "site_name": site["name"],
            "is_office": site.get("is_office", False),
            "purchase": s_bills,
            "paid_total": s_paid,
            "paid_supplier": s_paid_sup,
            "paid_non_supplier": s_paid_nonsup,
            "other_cost": s_other_cost,
        })

    # Gross Profit: ALWAYS excludes office site costs (matching endpoint rule)
    bills_excl_office = sum(s["purchase"] for s in by_site if not s["is_office"])
    payments_excl_office = sum(s["paid_non_supplier"] for s in by_site if not s["is_office"])
    other_cost_excl_office = sum(s["other_cost"] for s in by_site if not s["is_office"])
    gross_profit = round(net_receipts - bills_excl_office - payments_excl_office - other_cost_excl_office - interest - salary, 2)

    # Net Profit: uses ALL site totals (including office)
    net_profit = round(total_revenue - purchase_total - paid_non_supplier - overhead - interest, 2)

    # Office breakdown
    office_purchase = sum(s["purchase"] for s in by_site if s["is_office"])
    office_paid = sum(s["paid_total"] for s in by_site if s["is_office"])

    core = {
        "version": PAYABLES_V1_VERSION,
        "canonical_version": CANONICAL_VERSION,
        "company_id": company_id,
        "filters": {
            "date_from": date_from,
            "date_to": date_to,
            "site_ids": site_ids,
            "include_office": include_office,
        },
        "purchase_total": purchase_total,
        "paid_total": paid_total,
        "paid_supplier": paid_supplier,
        "paid_non_supplier": paid_non_supplier,
        "outstanding_total": outstanding_total,
        "net_receipts": net_receipts,
        "other_income": other_income,
        "total_revenue": total_revenue,
        "daily_kharch": daily_kharch,
        "salary": salary,
        "roznamcha": roznamcha,
        "p2_commission": p2_commission,
        "bg_charges": bg_charges,
        "interest": interest,
        "overhead": overhead,
        "gross_profit": gross_profit,
        "net_profit": net_profit,
        "by_site": by_site,
        "office": {
            "purchase": office_purchase,
            "paid": office_paid,
        },
        "known_drifts": [
            {
                "id": "DRIFT-1",
                "field": "paid_non_supplier",
                "oracle_rule": "party_type != 'supplier'",
                "endpoint_rule": "party_type NOT IN get_payable_party_types() ['supplier','subcontractor','labour_contractor']",
                "impact": "Oracle non_supplier INCLUDES subcontractor/labour payments; endpoint EXCLUDES them",
                "severity": "HIGH",
            }
        ],
    }

    if debug:
        core["debug"] = {
            "purchase_def": purchase_def,
            "paid_def": paid_def,
            "outstanding_def": outstanding_def,
        }

    return core


async def run_parity_check_v1(
    company_id: str,
    old_grand_totals: dict,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> dict:
    """
    Run parity check: compute canonical totals and compare with old endpoint's grand_totals.
    Returns parity result dict with PASS/FAIL per field and first diff path.
    """
    canonical = await compute_payables_core_v1(
        company_id, date_from, date_to, debug=True
    )

    # Map canonical fields to old endpoint fields for comparison
    comparisons = [
        {
            "field": "purchase_total",
            "canonical_key": "purchase_total",
            "old_key": "total_bill_value",
            "canonical_val": canonical["purchase_total"],
            "old_val": old_grand_totals.get("total_bill_value", 0),
        },
        {
            "field": "net_receipts",
            "canonical_key": "net_receipts",
            "old_key": "net_govt_receipt",
            "canonical_val": canonical["net_receipts"],
            "old_val": old_grand_totals.get("net_govt_receipt", 0),
        },
        {
            "field": "total_revenue",
            "canonical_key": "total_revenue",
            "old_key": "total_revenue",
            "canonical_val": canonical["total_revenue"],
            "old_val": old_grand_totals.get("total_revenue", 0),
        },
        {
            "field": "other_income",
            "canonical_key": "other_income",
            "old_key": "total_other_income",
            "canonical_val": canonical["other_income"],
            "old_val": old_grand_totals.get("total_other_income", 0),
        },
        {
            "field": "paid_non_supplier",
            "canonical_key": "paid_non_supplier",
            "old_key": "non_supplier_cost",
            "canonical_val": canonical["paid_non_supplier"],
            "old_val": old_grand_totals.get("non_supplier_cost", 0),
            "known_drift": "DRIFT-1",
        },
        {
            "field": "company_other_cost",
            "canonical_key": "overhead+interest",
            "old_key": "company_other_cost",
            "canonical_val": round(canonical["overhead"] + canonical["interest"], 2),
            "old_val": old_grand_totals.get("company_other_cost", 0),
        },
        {
            "field": "net_profit",
            "canonical_key": "net_profit",
            "old_key": "net_profit",
            "canonical_val": canonical["net_profit"],
            "old_val": old_grand_totals.get("net_profit", 0),
        },
        {
            "field": "gross_profit",
            "canonical_key": "gross_profit",
            "old_key": "gross_profit",
            "canonical_val": canonical["gross_profit"],
            "old_val": old_grand_totals.get("gross_profit", 0),
        },
    ]

    results = []
    pass_count = 0
    fail_count = 0
    drift_count = 0

    for comp in comparisons:
        diff = round(abs(comp["canonical_val"] - comp["old_val"]), 2)
        is_match = diff < 0.01
        has_known_drift = "known_drift" in comp

        if is_match:
            status = "PASS"
            pass_count += 1
        elif has_known_drift:
            status = "KNOWN_DRIFT"
            drift_count += 1
        else:
            status = "FAIL"
            fail_count += 1

        results.append({
            "field": comp["field"],
            "canonical": comp["canonical_val"],
            "old_endpoint": comp["old_val"],
            "diff": diff,
            "status": status,
            "known_drift": comp.get("known_drift"),
        })

    return {
        "company_id": company_id,
        "canonical_version": CANONICAL_VERSION,
        "payables_version": PAYABLES_V1_VERSION,
        "date_range": {"from": date_from, "to": date_to},
        "comparisons": results,
        "summary": {
            "pass": pass_count,
            "fail": fail_count,
            "known_drift": drift_count,
            "total": len(results),
        },
        "first_diff_path": next(
            (r["field"] for r in results if r["status"] == "FAIL"), None
        ),
        "canonical_snapshot": {
            "purchase_total": canonical["purchase_total"],
            "paid_total": canonical["paid_total"],
            "paid_supplier": canonical["paid_supplier"],
            "paid_non_supplier": canonical["paid_non_supplier"],
            "outstanding_total": canonical["outstanding_total"],
            "overhead": canonical["overhead"],
            "gross_profit": canonical["gross_profit"],
            "net_profit": canonical["net_profit"],
        },
    }

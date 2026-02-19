"""
Phase 7 + 8: Manual Test vs ERP — The TRUTH Test

This script:
1. Directly computes expected values from raw DB data (canonical formulas)
2. Calls ERP API endpoints
3. Compares actual vs expected
4. Reports PASS/FAIL with discrepancy details

This is what phases 1-5 did NOT do (they were code-level audits only).
This script does LIVE DATA VERIFICATION.

Run: python tests/test_manual_vs_erp.py
"""
import asyncio
import os
import json
import sys
import math
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, "/app/backend")

from motor.motor_asyncio import AsyncIOMotorClient

mongo_url = os.environ.get("MONGO_URL")
db_name   = os.environ.get("DB_NAME")
client    = AsyncIOMotorClient(mongo_url)
db        = client[db_name]

# ─── KNOWN TEST COMPANY ────────────────────────────────────────────────────
TEST_PHONE    = "7004186276"
TEST_CODE     = "5524"
TEST_COMPANY  = None  # filled in setup

RESULTS = []


def record(name, expected, actual, tolerance=1.0, note=""):
    if actual is None:
        RESULTS.append({"test": name, "status": "SKIP", "expected": expected, "actual": None, "diff": None, "note": note or "API returned None"})
        print(f"  ⚠️  [SKIP] {name} — actual is None")
        return
    if expected is None:
        RESULTS.append({"test": name, "status": "SKIP", "expected": None, "actual": actual, "diff": None, "note": note or "expected is None"})
        print(f"  ⚠️  [SKIP] {name} — expected is None")
        return
    diff = abs(expected - actual)
    ok   = diff <= tolerance
    status = "PASS" if ok else "FAIL"
    RESULTS.append({
        "test": name,
        "status": status,
        "expected": round(expected, 2),
        "actual":   round(actual,   2),
        "diff":     round(diff,     2),
        "note":     note,
    })
    icon = "✅" if ok else "❌"
    print(f"  {icon} [{status}] {name}")
    if not ok:
        print(f"       expected={expected:,.2f}  actual={actual:,.2f}  diff={diff:,.2f}  note={note}")


# ═══════════════════════════════════════════════════════════════════════════
# SETUP: get company_id
# ═══════════════════════════════════════════════════════════════════════════

async def get_company_id():
    # Try company_code, then by name
    company = (
        await db.companies.find_one({"company_code": TEST_CODE}, {"_id": 0, "id": 1, "name": 1}) or
        await db.companies.find_one({"name": "Mkt"}, {"_id": 0, "id": 1, "name": 1})
    )
    if not company:
        raise RuntimeError(f"Company {TEST_CODE} not found in DB")
    print(f"\n\U0001f3e2 Testing company: {company['name']} (id={company['id']})\n")
    return company["id"]


# ═══════════════════════════════════════════════════════════════════════════
# MANUAL COMPUTATION FUNCTIONS (canonical formulas directly on DB)
# ═══════════════════════════════════════════════════════════════════════════

async def manual_revenue(cid):
    """Revenue = SUM(govt_receipts.net_amount) + SUM(other_income.total_amount)"""
    recs = await db.govt_receipts.find({"company_id": cid}, {"_id": 0, "net_amount": 1, "gross_amount": 1}).to_list(10000)
    oi   = await db.other_income.find({"company_id": cid}, {"_id": 0, "total_amount": 1}).to_list(10000)
    gross_revenue = sum(r.get("gross_amount", 0) for r in recs)
    net_revenue   = sum(r.get("net_amount", 0) for r in recs)
    other_income  = sum(d.get("total_amount", 0) for d in oi)
    return {"gross": gross_revenue, "net": net_revenue, "other_income": other_income, "total": net_revenue + other_income}


async def manual_bills(cid):
    """Bills = SUM(grand_total) WHERE bill_type != site_transfer_bill"""
    all_bills = await db.bills.find({"company_id": cid}, {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1}).to_list(10000)
    external  = [b for b in all_bills if b.get("bill_type") != "site_transfer_bill"]
    transfers = [b for b in all_bills if b.get("bill_type") == "site_transfer_bill"]
    ext_total = sum(b.get("grand_total", b.get("total_amount", 0)) for b in external)
    xfer_total= sum(b.get("grand_total", b.get("total_amount", 0)) for b in transfers)
    return {
        "external_count": len(external), "transfer_count": len(transfers),
        "external_total": ext_total, "transfer_total": xfer_total,
        "all_count": len(all_bills)
    }


async def manual_payments(cid):
    """Payments: supplier vs non-supplier"""
    pmts = await db.payments.find({"company_id": cid}, {"_id": 0, "party_type": 1, "amount": 1}).to_list(10000)
    supplier    = sum(p.get("amount", 0) for p in pmts if p.get("party_type") == "supplier")
    non_supplier= sum(p.get("amount", 0) for p in pmts if p.get("party_type") != "supplier")
    return {"total": supplier + non_supplier, "supplier": supplier, "non_supplier": non_supplier}


async def manual_salary(cid):
    """Salary = SUM(salary_payments.amount) — NOT expenses"""
    pmts = await db.salary_payments.find({"company_id": cid}, {"_id": 0, "amount": 1}).to_list(10000)
    return sum(p.get("amount", 0) for p in pmts)


async def manual_interest(cid):
    """Interest = SUM(loan_schedule_v2.interest_due_final) for active loans"""
    loan_ids = [l["id"] for l in await db.loans_v2.find(
        {"company_id": cid, "status": "active"}, {"_id": 0, "id": 1}
    ).to_list(500)]
    if not loan_ids:
        return 0.0
    agg = await db.loan_schedule_v2.aggregate([
        {"$match": {"loan_id": {"$in": loan_ids}}},
        {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}}}
    ]).to_list(1)
    return round(agg[0]["total"] if agg else 0.0, 2)


async def manual_dk(cid):
    """Daily Kharch = SUM(expenses.amount) WHERE expense_type != salary"""
    exps = await db.expenses.find({"company_id": cid, "expense_type": {"$ne": "salary"}}, {"_id": 0, "amount": 1}).to_list(10000)
    return sum(e.get("amount", 0) for e in exps)


async def manual_p2_commission(cid, date_from=None, date_to=None):
    """P2 Commission = SUM(p2_deals.commission_amount)"""
    q = {"company_id": cid}
    docs = await db.p2_deals.find(q, {"_id": 0, "commission_amount": 1}).to_list(10000)
    return sum(d.get("commission_amount", 0) for d in docs)


async def manual_bg_charges(cid):
    """BG Charges = SUM(bg_expenses.amount) — canonical P&L source"""
    docs = await db.bg_expenses.find({"company_id": cid}, {"_id": 0, "amount": 1}).to_list(10000)
    return sum(d.get("amount", 0) for d in docs)


async def manual_roznamcha(cid):
    """Roznamcha = SUM(roznamcha_expenses.amount)"""
    docs = await db.roznamcha_expenses.find({"company_id": cid}, {"_id": 0, "amount": 1}).to_list(10000)
    return sum(d.get("amount", 0) for d in docs)


async def manual_party_outstanding(cid, party_id):
    """Party due = SUM(bills.grand_total) - SUM(payments.amount) + opening_balance"""
    party  = await db.parties.find_one({"id": party_id, "company_id": cid}, {"_id": 0})
    if not party:
        return None
    bills  = await db.bills.find({"company_id": cid, "party_id": party_id, "bill_type": {"$ne": "site_transfer_bill"}}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(5000)
    pmts   = await db.payments.find({"company_id": cid, "party_id": party_id}, {"_id": 0, "amount": 1}).to_list(5000)
    billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
    paid   = sum(p.get("amount", 0) for p in pmts)
    ob_type= party.get("opening_balance_type", "")
    ob     = party.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
    return {"billed": billed, "paid": paid, "opening_balance": ob, "due": billed - paid + ob, "party_name": party.get("name")}


# ═══════════════════════════════════════════════════════════════════════════
# PHASE 7: MANUAL vs ERP (live data comparison)
# ═══════════════════════════════════════════════════════════════════════════

async def phase7_manual_vs_erp(cid):
    print("\n" + "═"*60)
    print("PHASE 7: MANUAL TEST vs ERP (Live Data Verification)")
    print("   Note: Phases 1-5 did code-level audits only.")
    print("   This is the FIRST live data verification.")
    print("═"*60)

    # ── 1. Revenue ─────────────────────────────────────────────
    print("\n📌 Block 1: Revenue")
    rev = await manual_revenue(cid)

    import aiohttp
    async with aiohttp.ClientSession() as session:
        # Login
        async with session.post(
            f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/auth/login",
            json={"phone": TEST_PHONE, "company_code": TEST_CODE}
        ) as r:
            auth = await r.json()
            token = auth.get("token", "")

        headers = {"Authorization": f"Bearer {token}"}

        # D3: Net Profit (has revenue in tiles)
        async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/simple-reports/company/net-profit", headers=headers) as r:
            d3 = await r.json(content_type=None)

        # Expense summary (canonical)
        async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/expense-reports/summary", headers=headers) as r:
            exp_summary = await r.json(content_type=None)

        # C5 Lender Interest
        async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/simple-reports/people/lender-interest", headers=headers) as r:
            c5 = await r.json(content_type=None)

        # Bills Analysis
        async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/reports/financial/bills-analysis", headers=headers) as r:
            r2 = await r.json(content_type=None)

        # Outstanding payables
        async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/reports/financial/outstanding-payables", headers=headers) as r:
            r11 = await r.json(content_type=None)

        # Outstanding summary (R41)
        async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/reports/parties/outstanding-summary", headers=headers) as r:
            r41 = await r.json(content_type=None)

    # ── Manual computations ────────────────────────────────────────────────
    bills_data   = await manual_bills(cid)
    pmts_data    = await manual_payments(cid)
    salary_total = await manual_salary(cid)
    interest     = await manual_interest(cid)
    dk           = await manual_dk(cid)
    bg           = await manual_bg_charges(cid)
    roz          = await manual_roznamcha(cid)
    p2_comm      = await manual_p2_commission(cid)

    # Manual P&L (matches profit_engine: overhead includes p2_commission)
    manual_overhead     = dk + salary_total + roz + bg + p2_comm
    # CANONICAL: gross_profit uses net_receipts ONLY (not other_income)
    # net_profit uses total_revenue (net_receipts + other_income)
    manual_gross_profit = rev["net"] - bills_data["external_total"] - pmts_data["non_supplier"] - manual_overhead
    manual_net_profit   = rev["total"] - bills_data["external_total"] - pmts_data["non_supplier"] - manual_overhead - interest

    # NOTE: R2 uses period=fy (April 1 onwards). Use FY bills for comparison.
    from datetime import datetime, timezone
    fy_start = "2025-04-01"  # current FY start
    fy_bills_raw = await db.bills.find(
        {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": fy_start}},
        {"_id": 0, "grand_total": 1, "total_amount": 1}
    ).to_list(10000)
    fy_bills_total = sum(b.get("grand_total", b.get("total_amount", 0)) for b in fy_bills_raw)

    # ── Comparisons: Revenue ──────────────────────────────────────────────
    record(
        "Net Receipts (manual DB vs back-calc from gross_profit)",
        rev["net"],
        d3["tiles"]["gross_profit"] + bills_data["external_total"] + pmts_data["non_supplier"] + manual_overhead,
        tolerance=2.0,
        note="gross_profit = net_receipts - bills - non_sup - overhead (other_income is excluded from gross_profit)"
    )

    # ── Comparisons: Bills ────────────────────────────────────────────────
    print("\n📌 Block 2: Bills")
    r2_ext = r2.get("sections", {}).get("summary", {}).get("external_bills_total", 0)
    r2_xfer= r2.get("sections", {}).get("summary", {}).get("internal_transfers", 0)
    record("External bills total: FY-filtered manual vs R2 (FY period)",
           fy_bills_total, r2_ext,
           note="Both FY Apr-2025+, grand_total, excl site_transfer_bill")
    record("Transfer bills total (manual all-time vs R2)",
           bills_data["transfer_total"], r2_xfer)

    # ── Comparisons: Expense Summary ──────────────────────────────────────
    print("\n📌 Block 3: Expense Breakdown")
    record("Supplier bills (manual vs expense_summary)",
           bills_data["external_total"],
           exp_summary.get("summary", {}).get("supplier_bills_accrual", 0))
    record("Non-supplier payments (manual vs expense_summary)",
           pmts_data["non_supplier"],
           exp_summary.get("summary", {}).get("non_supplier_payments_cash", 0))
    record("Daily Kharch (manual DB vs expense_summary)",
           dk, exp_summary.get("summary", {}).get("daily_kharch", 0))

    # ── Comparisons: D3 Net Profit ────────────────────────────────────────
    print("\n📌 Block 4: P&L — Gross Profit, Net Profit")
    record("Gross Profit (manual formula vs D3.tiles)",
           manual_gross_profit, d3["tiles"]["gross_profit"], tolerance=2.0)
    record("Overhead (manual vs D3.tiles)",
           manual_overhead, d3["tiles"]["overhead"], tolerance=2.0)
    record("Interest Accrued (manual loan_schedule_v2 vs D3.tiles)",
           interest, d3["tiles"]["interest"], tolerance=0.5)
    record("Net Profit (manual formula vs D3.tiles)",
           manual_net_profit, d3["tiles"]["net_profit"], tolerance=2.0)

    # ── Comparisons: Lender Interest (C5) ─────────────────────────────────
    print("\n📌 Block 5: Lender Interest")
    record("Interest accrued (manual loan_schedule_v2 vs C5 report tile)",
           interest, c5.get("tiles", {}).get("total_interest_due", 0), tolerance=0.5)

    # ── Comparisons: Outstanding Payables ────────────────────────────────
    print("\n📌 Block 6: Outstanding Payables")
    r11_total = r11.get("sections", {}).get("summary", {}).get("total_outstanding", 0)
    r41_payable= r41.get("sections", {}).get("summary", {}).get("total_payable", 0)
    # Both should be same (all payables)
    record("Outstanding total: R11 (financial) vs R41 (party summary)",
           r11_total, r41_payable, tolerance=2.0,
           note="R11=financial/outstanding-payables, R41=parties/outstanding-summary")

    # Per-party manual check
    parties = await db.parties.find({"company_id": cid, "status": "active", "party_type": "supplier"}, {"_id": 0, "id": 1, "name": 1}).to_list(20)
    print("\n📌 Block 7: Per-party outstanding (manual vs R11)")
    r11_by_party = {p.get("party_name", p.get("party_id")): p.get("outstanding", 0)
                    for p in r11.get("sections", {}).get("by_party", [])}
    for party in parties[:5]:
        man = await manual_party_outstanding(cid, party["id"])
        if man and (man["billed"] > 0 or abs(man["due"]) > 0):
            erp_due = r11_by_party.get(party["name"], 0)
            record(f"Party '{party['name']}' outstanding (manual vs R11)",
                   max(0, man["due"]), erp_due, tolerance=1.0)

    # ── Comparisons: Salary ───────────────────────────────────────────────
    print("\n📌 Block 8: Salary")
    record("Salary total (manual salary_payments vs D3.overhead component)",
           salary_total, d3["tiles"]["overhead"] - dk - roz - bg - p2_comm, tolerance=2.0,
           note="overhead = dk + salary + roznamcha + bg + p2_commission")


# ═══════════════════════════════════════════════════════════════════════════
# PHASE 8: CROSS-REPORT RECONCILIATION
# ═══════════════════════════════════════════════════════════════════════════

async def phase8_cross_report_reconciliation(cid):
    print("\n" + "═"*60)
    print("PHASE 8: CROSS-REPORT RECONCILIATION")
    print("   Rule: Same metric from different endpoints MUST match.")
    print("   Note: D3/Quick Reports = all-time. R1/R7/Full Reports = FY by default.")
    print("═"*60)

    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/auth/login",
            json={"phone": TEST_PHONE, "company_code": TEST_CODE}
        ) as r:
            token = (await r.json(content_type=None)).get("token", "")

        headers = {"Authorization": f"Bearer {token}"}

        async def get(path):
            async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}{path}", headers=headers) as r:
                try:
                    return await r.json(content_type=None)
                except Exception:
                    return {}

        # All-time versions of reports (no period filter)
        d3          = await get("/api/simple-reports/company/net-profit")
        r7_alltime  = await get("/api/reports/financial/profitability?period=all&from_date=2020-01-01&to_date=2099-12-31")
        r1_alltime  = await get("/api/reports/financial/summary?period=all&from_date=2020-01-01&to_date=2099-12-31")
        exp_sum     = await get("/api/expense-reports/summary")   # all-time
        r11         = await get("/api/reports/financial/outstanding-payables")
        r41         = await get("/api/reports/parties/outstanding-summary")
        b2          = await get("/api/simple-reports/sites/cost-split")
        exp_by_site = await get("/api/expense-reports/by-site")
        c5          = await get("/api/simple-reports/people/lender-interest")
        other_exp   = await get("/api/other-expenses/summary")

    bills_data  = await manual_bills(cid)

    print("\n📌 Block 1: Net Profit — D3 (all-time) vs R7 (all-time forced)")
    d3_np  = d3.get("tiles", {}).get("net_profit", None)
    r7_np  = r7_alltime.get("sections", {}).get("summary", {}).get("net_profit", None)
    r1_np  = r1_alltime.get("sections", {}).get("overview", {}).get("net_profit", None)
    record("Net Profit: D3 (all-time) vs R7 (all-time, profitability)",
           d3_np, r7_np, tolerance=2.0,
           note="Both use calculate_profit, no date filter")
    record("Net Profit: D3 (all-time) vs R1 (all-time, financial summary)",
           d3_np, r1_np, tolerance=2.0)

    print("\n📌 Block 2: Supplier bills — manual vs Expense Summary")
    r1_bills  = r1_alltime.get("sections", {}).get("overview", {}).get("supplier_bills_expense", None)
    exp_bills = exp_sum.get("summary", {}).get("supplier_bills_accrual", None)
    record("Supplier bills: manual vs Expense Summary (all-time)",
           bills_data["external_total"], exp_bills, tolerance=2.0)
    record("Supplier bills: manual vs R1 Financial Summary (all-time)",
           bills_data["external_total"], r1_bills, tolerance=2.0)

    print("\n📌 Block 3: Outstanding — R11 vs R41 (all-time)")
    r11_total  = r11.get("sections", {}).get("summary", {}).get("total_outstanding", 0)
    r41_payable= r41.get("sections", {}).get("summary", {}).get("total_payable", 0)
    record("Outstanding payables: R11 vs R41 (should match — no date filter)",
           r11_total, r41_payable, tolerance=2.0)

    print("\n📌 Block 4: Site Cost Split vs Expense By Site (different scope — informational)")
    b2_total       = sum(r.get("total", 0) for r in b2.get("table", []))
    exp_site_total = exp_by_site.get("total", 0)
    # B2 includes supplier bills + labour bills + DK (no non-sup payments)
    # expense/by-site includes all 3 canonical sources (incl non-sup payments)
    # So exp_site_total should be >= b2_total
    if exp_site_total >= b2_total:
        print(f"  ✅ [INFO] exp/by-site ({exp_site_total:,.0f}) >= b2_total ({b2_total:,.0f}) ✓ (exp includes non-sup payments)")
    else:
        record("exp/by-site should be >= B2 (has more sources)", b2_total, exp_site_total, tolerance=0)

    print("\n📌 Block 5: Interest consistency — C5 vs D3 vs Other Expenses")
    interest_c5    = c5.get("tiles", {}).get("total_interest_due", 0)
    interest_d3    = d3.get("tiles", {}).get("interest", None)
    oe_grand_total = other_exp.get("tiles", {}).get("grand_total", 0)
    record("Interest: C5 (loan_schedule_v2) vs D3 interest tile",
           interest_c5, interest_d3, tolerance=0.5)


# ═══════════════════════════════════════════════════════════════════════════
# PHASE 6: Module Hardening
# ═══════════════════════════════════════════════════════════════════════════

async def phase6_module_hardening(cid):
    print("\n" + "═"*60)
    print("PHASE 6: Module Hardening — Salary CTC + FD/BG + Roznamcha")
    print("═"*60)

    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{os.environ.get('API_URL', 'http://localhost:8001')}/api/auth/login",
            json={"phone": TEST_PHONE, "company_code": TEST_CODE}
        ) as r:
            token = (await r.json()).get("token", "")

        headers = {"Authorization": f"Bearer {token}"}

        async def get(path):
            async with session.get(f"{os.environ.get('API_URL', 'http://localhost:8001')}{path}", headers=headers) as r:
                try:
                    return await r.json(content_type=None)
                except Exception:
                    return {}

        # Salary CTC
        ctc_site  = await get("/api/salary-v2/ctc-reports/site-wise")
        ctc_month = await get("/api/salary-v2/ctc-reports/month-wise")
        ctc_period= await get("/api/salary-v2/ctc-reports/period-wise")

        # FD/BG
        fd_summary = await get("/api/fd-bg-reports/fd-summary")
        bg_summary = await get("/api/fd-bg-reports/bg-summary")
        bg_charges = await get("/api/fd-bg-reports/bg-charges")

        # Roznamcha reports
        roz_wallet = await get("/api/roznamcha-reports/wallet-balances")
        roz_site   = await get("/api/roznamcha-reports/site-expenses")

    print("\n📌 Block 1: Salary CTC module sources")
    # CTC uses salary_slips — verify source is correct (NOT expenses)
    salary_module_total = await manual_salary(cid)
    ctc_gross = ctc_period.get("tiles", {}).get("total_gross", None)

    if ctc_gross is not None:
        record("Salary CTC gross vs salary_payments canonical total",
               salary_module_total, ctc_gross, tolerance=10.0,
               note="CTC uses salary_slips.gross; salary_payments uses payment amounts. May differ if slips exist but payments not yet made.")
    else:
        print("  ⚠️  Salary CTC period report has no data (no slips in this company)")

    # Verify CTC totals: site-wise total == period total
    ctc_site_total  = sum(d.get("ctc", 0) for d in ctc_site.get("data", []))
    ctc_period_total= ctc_period.get("tiles", {}).get("total_ctc", 0)
    if ctc_site_total > 0 or ctc_period_total > 0:
        record("Salary CTC: site-wise total == period total",
               ctc_period_total, ctc_site_total, tolerance=1.0,
               note="Reconciliation: sum of site totals must equal period total")
    else:
        print("  ⚠️  Salary CTC has no data — no salary slips found")

    print("\n📌 Block 2: FD/BG — data integrity")
    # BG charges: total from bg_charges register vs bg_summary total
    bc_total = bg_charges.get("tiles", {}).get("total_charges", 0)
    bs_total = bg_summary.get("tiles", {}).get("total_charges", 0)
    if bc_total > 0 or bs_total > 0:
        record("BG charges: charges register total vs bg_summary total",
               bs_total, bc_total, tolerance=1.0)
    else:
        print("  ⚠️  No BG charges data")

    # BG charges from bg_expenses collection (canonical for P&L) vs bg_charges report
    bg_canonical = await manual_bg_charges(cid)
    if bg_canonical > 0 or bc_total > 0:
        record("BG charges: canonical bg_expenses.amount vs bg-charges report",
               bg_canonical, bc_total, tolerance=1.0,
               note="bg_expenses = canonical source for P&L; bg_charges = register of charges")

    print("\n📌 Block 3: Roznamcha — source integrity")
    roz_canonical = await manual_roznamcha(cid)
    # site-expenses tiles: total_expenses = COUNT, total_spent = AMOUNT
    roz_tiles_total = roz_site.get("tiles", {}).get("total_spent", roz_site.get("tiles", {}).get("total_expenses", 0))
    if roz_canonical > 0 or roz_tiles_total > 0:
        record("Roznamcha: canonical roznamcha_expenses.amount vs site-expenses tiles total",
               roz_canonical, roz_tiles_total, tolerance=5.0,
               note="roznamcha_expenses is the canonical P&L source")
    else:
        print("  ⚠️  Roznamcha has 0 data — site-expenses tiles total is 0 too. Data entry may be via transfers only.")


# ═══════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════

async def main():
    import subprocess, os as _os
    result = subprocess.run(
        ["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"],
        capture_output=True, text=True
    )
    api_url = result.stdout.strip().split("=", 1)[-1] if result.stdout else "http://localhost:8001"
    _os.environ["API_URL"] = api_url

    print(f"\n🔗 API: {api_url}")
    print(f"📦 DB:  {db_name}")

    cid = await get_company_id()

    await phase6_module_hardening(cid)
    await phase7_manual_vs_erp(cid)
    await phase8_cross_report_reconciliation(cid)

    # ── Summary ────────────────────────────────────────────────────────────
    print("\n" + "═"*60)
    print("FULL AUDIT SUMMARY")
    print("═"*60)
    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")
    print(f"  Total tests : {total}")
    print(f"  ✅ Passed   : {passed}")
    print(f"  ❌ Failed   : {failed}")

    if failed:
        print("\n  FAILURES:")
        for r in RESULTS:
            if r["status"] == "FAIL":
                print(f"   ❌ {r['test']}")
                print(f"      expected={r['expected']:,.2f}  actual={r['actual']:,.2f}  diff={r['diff']:,.2f}")
                if r["note"]:
                    print(f"      note: {r['note']}")

    # Save report
    import os
    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/manual_vs_erp.json", "w") as f:
        json.dump({
            "run_at": datetime.now(timezone.utc).isoformat(),
            "company": TEST_CODE,
            "total": total, "passed": passed, "failed": failed,
            "results": RESULTS
        }, f, indent=2)
    print("\n  Report saved: /app/test_reports/manual_vs_erp.json")
    return failed == 0


if __name__ == "__main__":
    ok = asyncio.run(main())
    sys.exit(0 if ok else 1)

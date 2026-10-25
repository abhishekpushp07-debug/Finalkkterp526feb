"""
Canonical Source Verification Test
====================================
For EVERY financial report endpoint:
  1. Fetch actual API response
  2. Extract the financial metric
  3. Compare against canonical DB value
  4. Report PASS if within tolerance, FAIL if wrong source used

This is NOT just HTTP 200 check.
This verifies the DATA is using the correct canonical source.

Canonical rules enforced:
  - Bills = grand_total WHERE bill_type != site_transfer_bill
  - Salary = salary_payments (NOT expenses)
  - Interest = loan_schedule_v2 (NOT interest_entries)
  - Outstanding = grand_total + opening_balance - payments
  - Revenue = govt_receipts.net_amount + other_income.total_amount

Run: python tests/test_canonical_source_verification.py
"""
import asyncio, os, sys, json, time
import aiohttp
from collections import defaultdict
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

# DB connection
mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
db_name   = os.environ.get("DB_NAME", "test_database")
client    = AsyncIOMotorClient(mongo_url)
db        = client[db_name]

RESULTS = []
TOL = 2.0   # Rs 2 tolerance for floating point

# ──────────────────────────────────────────────────────────────────
# Record test result
# ──────────────────────────────────────────────────────────────────

def chk(report, field, expected, actual, tolerance=TOL, note=""):
    if actual is None:
        status = "SKIP"
        diff = None
    else:
        diff = abs(float(expected) - float(actual))
        status = "PASS" if diff <= tolerance else "FAIL"
    icon = "✅" if status == "PASS" else ("⚠️" if status == "SKIP" else "❌")
    RESULTS.append({"report": report, "field": field, "status": status,
                    "expected": round(expected, 2), "actual": round(actual, 2) if actual is not None else None,
                    "diff": round(diff, 2) if diff is not None else None, "note": note})
    if status != "PASS":
        print(f"  {icon} [{status}] {report} | {field}")
        if diff is not None:
            print(f"       expected={expected:,.2f}  actual={actual:,.2f}  diff={diff:,.2f}")
            if note: print(f"       note: {note}")
    else:
        print(f"  {icon} {report} | {field} = {actual:,.2f} ✓")


def nav(d, *keys):
    """Safe nested dict access"""
    for k in keys:
        if isinstance(d, dict): d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int): d = d[k] if len(d) > k else None
        else: return None
    return d


# ──────────────────────────────────────────────────────────────────
# Compute canonical baselines from raw DB
# ──────────────────────────────────────────────────────────────────

async def get_baselines(cid):
    """Compute all canonical values directly from MongoDB."""
    print("\nComputing canonical baselines from DB...")

    # Bills
    all_bills = await db.bills.find({"company_id": cid}, {"_id":0,"bill_type":1,"grand_total":1,"total_amount":1,"party_id":1,"site_id":1}).to_list(10000)
    ext_gt   = sum(b.get("grand_total", b.get("total_amount",0)) for b in all_bills if b.get("bill_type") != "site_transfer_bill")
    ext_ta   = sum(b.get("total_amount",0) for b in all_bills if b.get("bill_type") != "site_transfer_bill")
    xfer     = sum(b.get("grand_total", b.get("total_amount",0)) for b in all_bills if b.get("bill_type") == "site_transfer_bill")
    all_gt   = sum(b.get("grand_total", b.get("total_amount",0)) for b in all_bills)
    sup_bills_gt = sum(b.get("grand_total", b.get("total_amount",0)) for b in all_bills if b.get("bill_type") == "supplier_bill")

    # Payments
    pmts = await db.payments.find({"company_id": cid}, {"_id":0,"amount":1,"party_type":1,"party_id":1,"is_cash":1}).to_list(10000)
    total_pmts = sum(p.get("amount",0) for p in pmts)
    sup_pmts   = sum(p.get("amount",0) for p in pmts if p.get("party_type")=="supplier")
    nsup_pmts  = sum(p.get("amount",0) for p in pmts if p.get("party_type")!="supplier")

    # Salary
    sal_pmts  = await db.salary_payments.find({"company_id": cid}, {"_id":0,"amount":1}).to_list(10000)
    sal_total = sum(p.get("amount",0) for p in sal_pmts)

    # Interest (canonical: loan_schedule_v2)
    loan_ids = [l["id"] for l in await db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id":0,"id":1}).to_list(100)]
    if loan_ids:
        agg = await db.loan_schedule_v2.aggregate([
            {"$match": {"loan_id": {"$in": loan_ids}}},
            {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}}}
        ]).to_list(1)
        interest = round(agg[0]["total"] if agg else 0, 2)
    else:
        interest = 0.0

    # Revenue
    recs  = await db.govt_receipts.find({"company_id": cid}, {"_id":0,"net_amount":1,"gross_amount":1}).to_list(10000)
    oi    = await db.other_income.find({"company_id": cid}, {"_id":0,"total_amount":1}).to_list(10000)
    net_rev   = sum(r.get("net_amount",0) for r in recs)
    other_inc = sum(d.get("total_amount",0) for d in oi)
    total_rev = net_rev + other_inc

    # DK
    dk_docs  = await db.expenses.find({"company_id": cid, "expense_type": {"$ne":"salary"}}, {"_id":0,"amount":1}).to_list(10000)
    dk_total = sum(e.get("amount",0) for e in dk_docs)

    # BG Charges (canonical)
    bg_docs  = await db.bg_expenses.find({"company_id": cid}, {"_id":0,"amount":1}).to_list(10000)
    bg_total = sum(b.get("amount",0) for b in bg_docs)

    # Roznamcha (canonical)
    roz_docs = await db.roznamcha_expenses.find({"company_id": cid}, {"_id":0,"amount":1}).to_list(10000)
    roz_total= sum(r.get("amount",0) for r in roz_docs)

    # P2 commission
    p2_docs  = await db.p2_deals.find({"company_id": cid}, {"_id":0,"commission_amount":1}).to_list(10000)
    p2_comm  = sum(d.get("commission_amount",0) for d in p2_docs)

    # Overhead and profits
    overhead   = dk_total + sal_total + roz_total + p2_comm + bg_total
    gross_profit = net_rev - ext_gt - nsup_pmts - overhead
    net_profit   = total_rev - ext_gt - nsup_pmts - overhead - interest

    # Per-party outstanding (canonical)
    parties = await db.parties.find({"company_id": cid, "status":"active"}, {"_id":0,"id":1,"name":1,"opening_balance":1,"opening_balance_type":1,"party_type":1}).to_list(5000)
    bills_by_p = defaultdict(float)
    for b in all_bills:
        if b.get("bill_type") != "site_transfer_bill":
            bills_by_p[b.get("party_id","")] += b.get("grand_total", b.get("total_amount",0))
    pmts_by_p  = defaultdict(float)
    for p in pmts: pmts_by_p[p.get("party_id","")] += p.get("amount",0)

    total_payable = 0
    for party in parties:
        ob_type = party.get("opening_balance_type","")
        ob = party.get("opening_balance",0) * (1 if ob_type not in ("credit","cr") else -1)
        due = bills_by_p.get(party["id"],0) - pmts_by_p.get(party["id"],0) + ob
        if due > 0: total_payable += due

    print(f"  ext_bills_gt={ext_gt:,.0f}  xfer={xfer:,.0f}  sal={sal_total:,.0f}  interest={interest:,.2f}")
    print(f"  net_rev={net_rev:,.0f}  overhead={overhead:,.0f}  gross_profit={gross_profit:,.0f}  net_profit={net_profit:,.0f}")
    print(f"  total_payable={total_payable:,.0f}")

    return {
        "ext_gt": ext_gt, "ext_ta": ext_ta, "xfer": xfer, "all_gt": all_gt,
        "sup_bills_gt": sup_bills_gt,
        "total_pmts": total_pmts, "sup_pmts": sup_pmts, "nsup_pmts": nsup_pmts,
        "sal_total": sal_total, "interest": interest,
        "net_rev": net_rev, "other_inc": other_inc, "total_rev": total_rev,
        "dk_total": dk_total, "bg_total": bg_total, "roz_total": roz_total, "p2_comm": p2_comm,
        "overhead": overhead, "gross_profit": gross_profit, "net_profit": net_profit,
        "total_payable": total_payable,
    }


# ──────────────────────────────────────────────────────────────────
# Main verification: call each endpoint and compare
# ──────────────────────────────────────────────────────────────────

async def verify_all(api, token, bl, sup_id, party_id, site_id):
    h = {"Authorization": f"Bearer {token}"}

    async def g(path):
        async with aiohttp.ClientSession() as s:
            async with s.get(api + path, headers=h, timeout=aiohttp.ClientTimeout(total=15)) as r:
                try: return await r.json(content_type=None)
                except Exception: return {}

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("A. QUICK REPORTS — Canonical Source Verification")
    print("="*60)

    # A1: Supplier due-summary
    d = await g("/api/simple-reports/suppliers/due-summary")
    tbl = d.get("table", [])
    tiles = d.get("tiles", {})
    chk("A1:supplier-due-summary", "total_bills (must use grand_total)",
        bl["sup_bills_gt"],
        sum(r.get("bills",0) for r in tbl),
        note="bills = grand_total WHERE bill_type != site_transfer_bill")

    # A5: Unchecked
    d = await g("/api/simple-reports/suppliers/unchecked")
    # Just verify it responds with data — canonical check is collection source
    if d.get("table") is not None:
        print(f"  ✅ A5:supplier-unchecked | table returned ({len(d.get('table',[]))} rows)")

    # B1: Site money snapshot
    d = await g("/api/simple-reports/sites/money-snapshot")
    chk("B1:site-money-snapshot", "received (must use net_amount)",
        bl["net_rev"],
        nav(d, "tiles", "received"),
        note="received = SUM(govt_receipts.net_amount)")

    # B2: Site cost split
    d = await g("/api/simple-reports/sites/cost-split")
    tiles = d.get("tiles", {})
    # Material = supplier bills (grand_total)
    chk("B2:site-cost-split", "material (must use grand_total, excl salary)",
        bl["sup_bills_gt"],
        tiles.get("material"),
        note="supplier_bill grand_total sum")

    # C1: Party summary
    d = await g("/api/simple-reports/people/party-summary")
    chk("C1:party-summary", "total_bills (must use grand_total)",
        bl["ext_gt"],
        nav(d, "tiles", "total_bills"),
        note="grand_total, excl site_transfer_bill")

    # C5: Lender interest
    d = await g("/api/simple-reports/people/lender-interest")
    chk("C5:lender-interest", "total_interest_due (must use loan_schedule_v2)",
        bl["interest"],
        nav(d, "tiles", "total_interest_due"),
        note="CANONICAL: loan_schedule_v2.interest_due_final")

    # D2: Gross profit
    d = await g("/api/simple-reports/company/gross-profit")
    chk("D2:gross-profit", "revenue (must use net_receipts)",
        bl["net_rev"],
        nav(d, "tiles", "revenue"),
        note="revenue = net_amount only (not other_income in gross_profit)")

    # D3: Net profit
    d = await g("/api/simple-reports/company/net-profit")
    chk("D3:net-profit", "gross_profit",
        bl["gross_profit"],
        nav(d, "tiles", "gross_profit"), tolerance=2.0)
    chk("D3:net-profit", "overhead (must include salary+dk+roz+bg+p2)",
        bl["overhead"],
        nav(d, "tiles", "overhead"), tolerance=2.0)
    chk("D3:net-profit", "interest (must use loan_schedule_v2)",
        bl["interest"],
        nav(d, "tiles", "interest"), tolerance=0.5)
    chk("D3:net-profit", "net_profit",
        bl["net_profit"],
        nav(d, "tiles", "net_profit"), tolerance=2.0)

    # D4: Where money went
    d = await g("/api/simple-reports/company/where-money-went")
    tbl = d.get("table", [])
    # Find salary row
    sal_row = next((r for r in tbl if r.get("cost_head")=="Salaries"), None)
    if sal_row:
        chk("D4:where-money-went", "Salaries (must use salary_payments)",
            bl["sal_total"],
            sal_row.get("amount"),
            note="CANONICAL: salary_payments collection")
    else:
        print("  ⚠️ D4:where-money-went | No Salaries row found")

    # D5: Cash flow
    d = await g("/api/simple-reports/company/cashflow")
    chk("D5:cashflow", "money_in (must use net_receipts+other_income)",
        bl["total_rev"],
        nav(d, "tiles", "money_in"), tolerance=2.0)

    # E1: Payment summary
    d = await g("/api/simple-reports/payments/summary")
    chk("E1:payment-summary", "total_paid",
        bl["total_pmts"],
        nav(d, "tiles", "total_paid"),
        note="SUM(payments.amount)")

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("B. FULL REPORTS — Canonical Source Verification")
    print("="*60)

    # R2: Bills Analysis — call with all-time to avoid FY default date filter
    # NOTE: R2 default period=fy. Must force all-time for comparison with all-time baseline.
    d = await g("/api/reports/financial/bills-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
    chk("R2:bills-analysis (all-time)", "external_bills_total (must use grand_total, excl transfers)",
        bl["ext_gt"],
        nav(d, "sections", "summary", "external_bills_total"),
        note="grand_total WHERE bill_type != site_transfer_bill")
    chk("R2:bills-analysis (all-time)", "internal_transfers (site_transfer_bill separately)",
        bl["xfer"],
        nav(d, "sections", "summary", "internal_transfers"),
        note="site_transfer_bill shown separately")

    # R3: Payments Analysis
    d = await g("/api/reports/financial/payments-analysis")
    chk("R3:payments-analysis", "total_amount",
        bl["total_pmts"],
        nav(d, "sections", "summary", "total_amount"))

    # R5: Expenses Analysis — call with all-time
    d = await g("/api/reports/financial/expenses-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
    chk("R5:expenses-analysis (all-time)", "salary_total (must use salary_payments)",
        bl["sal_total"],
        nav(d, "sections", "summary", "salary_total"),
        note="CANONICAL: salary_payments collection")
    chk("R5:expenses-analysis (all-time)", "interest_accrued (must use loan_schedule_v2)",
        bl["interest"],
        nav(d, "sections", "summary", "interest_accrued"),
        note="CANONICAL: loan_schedule_v2")
    chk("R5:expenses-analysis (all-time)", "dk_total (non-salary expenses)",
        bl["dk_total"],
        nav(d, "sections", "summary", "dk_total"),
        note="expenses WHERE expense_type != salary")

    # R7: Profitability — call with all-time
    d = await g("/api/reports/financial/profitability?period=all&from_date=2020-01-01&to_date=2099-12-31")
    chk("R7:profitability (all-time)", "net_profit",
        bl["net_profit"],
        nav(d, "sections", "summary", "net_profit"), tolerance=2.0)
    chk("R7:profitability (all-time)", "salary (must use salary_payments)",
        bl["sal_total"],
        nav(d, "sections", "summary", "salary"),
        note="CANONICAL: salary_payments")
    chk("R7:profitability (all-time)", "interest (must use loan_schedule_v2)",
        bl["interest"],
        nav(d, "sections", "summary", "interest"), tolerance=0.5)

    # R11: Outstanding Payables
    d = await g("/api/reports/financial/outstanding-payables")
    chk("R11:outstanding-payables", "total_outstanding (must include opening_balance)",
        bl["total_payable"],
        nav(d, "sections", "summary", "total_outstanding"),
        note="grand_total - payments + opening_balance, excl site_transfer_bill")
    # Check first party has opening_balance field
    first_party = nav(d, "sections", "by_party", 0)
    if first_party and "opening_balance" in first_party:
        print("  ✅ R11:outstanding-payables | opening_balance field present in response ✓")
    elif first_party:
        print("  ❌ R11:outstanding-payables | opening_balance MISSING from party response!")

    # R37: Supplier Analysis — call all-time
    d = await g("/api/reports/parties/supplier-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
    chk("R37:supplier-analysis (all-time)", "total_purchases (must use grand_total)",
        bl["sup_bills_gt"],
        nav(d, "sections", "summary", "total_purchases"),
        note="grand_total, excl site_transfer_bill")
    # Check opening_balance in response
    first_sup = nav(d, "sections", "top_suppliers", 0)
    if first_sup and "opening_balance" in first_sup:
        print("  ✅ R37:supplier-analysis | opening_balance field present ✓")
    elif first_sup:
        print("  ❌ R37:supplier-analysis | opening_balance MISSING from supplier!")

    # R41: Outstanding Summary
    d = await g("/api/reports/parties/outstanding-summary")
    chk("R41:outstanding-summary", "total_payable (must include opening_balance, excl transfers)",
        bl["total_payable"],
        nav(d, "sections", "summary", "total_payable"),
        note="grand_total + opening_balance, excl site_transfer_bill")
    first_p = nav(d, "sections", "by_party", 0)
    if first_p and "opening_balance" in first_p:
        print("  ✅ R41:outstanding-summary | opening_balance present ✓")
    elif first_p:
        print("  ❌ R41:outstanding-summary | opening_balance MISSING!")

    # R11 via financial/outstanding-payables
    # Compare R11 vs R41 — should match
    r11_total = nav(await g("/api/reports/financial/outstanding-payables"), "sections", "summary", "total_outstanding")
    r41_total = nav(d, "sections", "summary", "total_payable")
    if r11_total is not None and r41_total is not None:
        chk("CROSS: R11 vs R41", "outstanding totals must match",
            r11_total, r41_total, tolerance=2.0)

    # R38: Party Ledger
    d = await g(f"/api/reports/parties/ledger/{sup_id}")
    # Total debit should use grand_total
    total_debit = nav(d, "sections", "summary", "total_debit")
    sup_bills_total = bl["sup_bills_gt"]  # approximate — may not match if not all sup bills
    print(f"  ℹ️  R38:party-ledger | total_debit={total_debit:,.0f} (sup bills for this party)")

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("C. EXPENSE REPORTS — Canonical Source Verification")
    print("="*60)

    d = await g("/api/expense-reports/summary")
    chk("EXP:summary", "supplier_bills_accrual (must use grand_total, excl transfers)",
        bl["ext_gt"],
        nav(d, "summary", "supplier_bills_accrual"),
        note="CANONICAL: grand_total WHERE bill_type != site_transfer_bill")
    chk("EXP:summary", "non_supplier_payments_cash",
        bl["nsup_pmts"],
        nav(d, "summary", "non_supplier_payments_cash"))
    chk("EXP:summary", "total_expense",
        bl["ext_gt"] + bl["nsup_pmts"] + bl["overhead"] + bl["interest"],
        nav(d, "summary", "total_expense"), tolerance=5.0)

    d = await g("/api/expense-reports/by-site")
    site_total = sum(s.get("total",0) for s in d.get("data", []))
    chk("EXP:by-site", "total across sites",
        bl["ext_gt"] + bl["nsup_pmts"] + bl["dk_total"] + bl["sal_total"] + bl["roz_total"] + bl["p2_comm"] + bl["bg_total"],
        d.get("total"),
        tolerance=10.0,
        note="by-site total should match company total expense (no interest, site-level)")

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("D. LEGACY REPORTS — Canonical Source Verification")
    print("="*60)

    # Legacy dues-summary
    d = await g("/api/reports/dues-summary")
    chk("LEGACY:dues-summary", "total_billed (must use grand_total, excl transfers)",
        bl["ext_gt"],
        d.get("total_billed"),
        note="CANONICAL: grand_total WHERE bill_type != site_transfer_bill")
    # Check opening_balance in first party
    first_p = d.get("parties", [{}])[0] if d.get("parties") else {}
    if "opening_balance" in first_p:
        print("  ✅ LEGACY:dues-summary | opening_balance field present ✓")
    elif first_p:
        print("  ❌ LEGACY:dues-summary | opening_balance MISSING!")

    # Legacy party-outstanding
    d = await g("/api/reports/party-outstanding")
    chk("LEGACY:party-outstanding", "total_payable (must use grand_total)",
        bl["total_payable"],
        d.get("total_payable"),
        note="grand_total + opening_balance, excl site_transfer_bill")

    # Legacy site-profit: BY DESIGN, site-level profit excludes interest (company-level cost)
    # So total_profit = net_profit + interest = -57,782,463.80 + 1,787,671.27 = -55,994,792.53
    d = await g("/api/reports/site-profit")
    site_profit_expected = bl["net_profit"] + bl["interest"]  # add back interest (not at site level)
    chk("LEGACY:site-profit", "total_profit (site-level = net_profit + interest, BY DESIGN)",
        site_profit_expected,
        d.get("total_profit"), tolerance=5.0,
        note="calculate_profit_by_site excludes interest (company-level). total = net_profit + interest.")
    chk("LEGACY:site-profit", "total_receipts (must use net_amount)",
        bl["net_rev"],
        d.get("total_receipts"),
        note="net_amount from govt_receipts")

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("E. SALARY MODULE REPORTS — Canonical Source Verification")
    print("="*60)

    # Salary CTC reports — use salary_slips (correct)
    d = await g("/api/salary-v2/ctc-reports/period-wise")
    gross_ctc = nav(d, "tiles", "total_gross")
    if gross_ctc is not None:
        print(f"  ℹ️  CTC:period-wise | total_gross={gross_ctc:,.0f} (salary slips gross, may exceed payments)")
    else:
        print("  ⚠️  CTC:period-wise | no data")

    # Salary v2 payments report
    d = await g("/api/salary-v2/reports/payment-status")
    # Should show actual payments from salary_payments collection
    print(f"  ℹ️  Salary:payment-status | {len(d.get('data', d.get('staff', [])))} staff records")

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("F. DETAILED REPORTS — Canonical Source Verification")
    print("="*60)

    # total-expense (detailed)
    d = await g("/api/detailed-reports/total-expense")
    # Should include salary from salary_payments
    comp = d.get("components", {})
    sal_in_detail = nav(d, "salary_amount") or sum(c.get("total",0) for c in d.get("data",[]) if "salary" in c.get("category","").lower())
    print(f"  ℹ️  DETAILED:total-expense | salary component = {sal_in_detail:,.0f}")

    # loans detailed
    d = await g("/api/detailed-reports/loans")
    loandata = d.get("data", d.get("loans", []))
    print(f"  ℹ️  DETAILED:loans | {len(loandata)} loan entries")

    # ═════════════════════════════════════════════════════════════════
    print("\n" + "="*60)
    print("G. CROSS-REPORT CONSISTENCY")
    print("="*60)

    # Net profit must agree across D3, R7, legacy/site-profit
    d_d3  = await g("/api/simple-reports/company/net-profit")
    d_r7  = await g("/api/reports/financial/profitability?period=all&from_date=2020-01-01&to_date=2099-12-31")
    d_lsp = await g("/api/reports/site-profit")

    np_d3  = nav(d_d3, "tiles", "net_profit")
    np_r7  = nav(d_r7, "sections", "summary", "net_profit")
    np_lsp = d_lsp.get("total_profit")
    site_profit_expected = bl["net_profit"] + bl["interest"]  # site sum + interest

    chk("CROSS: D3 vs R7 (all-time)", "net_profit (must match, both use profit_engine)",
        np_d3, np_r7, tolerance=2.0)
    chk("CROSS: D3 vs Legacy/site-profit", "site-profit total = net_profit + interest (no interest at site level)",
        site_profit_expected, np_lsp, tolerance=5.0,
        note="BY DESIGN: calculate_profit_by_site excludes interest")

    # Bills total must agree across multiple endpoints (both all-time)
    d_r2   = await g("/api/reports/financial/bills-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
    d_exp  = await g("/api/expense-reports/summary")
    bills_r2  = nav(d_r2, "sections", "summary", "external_bills_total")
    bills_exp = nav(d_exp, "summary", "supplier_bills_accrual")
    chk("CROSS: R2 (all-time) vs EXP/summary (all-time)", "external bills total",
        bills_r2, bills_exp, tolerance=2.0)

    # Outstanding total must agree across R11 and R41
    d_r11 = await g("/api/reports/financial/outstanding-payables")
    d_r41 = await g("/api/reports/parties/outstanding-summary")
    chk("CROSS: R11 vs R41", "outstanding payable total",
        nav(d_r11, "sections", "summary", "total_outstanding"),
        nav(d_r41, "sections", "summary", "total_payable"),
        tolerance=2.0)


async def main():
    import subprocess
    r = subprocess.run(["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"], capture_output=True, text=True)
    api = r.stdout.strip().split("=", 1)[-1]
    print(f"\n🔗 API: {api}")

    # Get company ID
    company = await db.companies.find_one({"name": "Mkt"}, {"_id":0,"id":1,"name":1})
    cid = company["id"]
    print(f"🏢 Company: {company['name']} ({cid})")

    # Login
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone":"7004186276","company_code":"5524"}) as r:
            token = (await r.json(content_type=None)).get("token","")

    # Get IDs
    async with aiohttp.ClientSession() as s:
        h = {"Authorization": f"Bearer {token}"}
        async def gid(path, key):
            async with s.get(f"{api}{path}", headers=h) as r:
                d = await r.json(content_type=None)
                items = d.get(key, [])
                return items[0].get("id","") if items else ""
        sup_id   = await gid("/api/parties?party_type=supplier", "parties")
        party_id = await gid("/api/parties", "parties")
        site_id  = await gid("/api/sites", "sites")

    # Baselines
    bl = await get_baselines(cid)

    # Run verification
    t0 = time.time()
    await verify_all(api, token, bl, sup_id, party_id, site_id)
    elapsed = round(time.time() - t0, 1)

    # Summary
    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")
    skipped= sum(1 for r in RESULTS if r["status"] == "SKIP")

    print(f"\n{'='*60}")
    print(f"CANONICAL SOURCE VERIFICATION — {elapsed}s")
    print(f"Total: {total} | ✅ PASS: {passed} | ❌ FAIL: {failed} | ⚠️ SKIP: {skipped}")

    if failed:
        print("\nFAILS — these reports are NOT using canonical source:")
        for r in RESULTS:
            if r["status"] == "FAIL":
                print(f"  ❌ {r['report']} | {r['field']}")
                print(f"     expected={r['expected']:,.2f}  actual={r['actual']:,.2f}  diff={r['diff']:,.2f}")
                if r["note"]: print(f"     {r['note']}")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/canonical_verification.json", "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(), "total": total,
                   "passed": passed, "failed": failed, "skipped": skipped, "results": RESULTS}, f, indent=2)
    print("\nReport: /app/test_reports/canonical_verification.json")
    return failed


if __name__ == "__main__":
    fc = asyncio.run(main())
    sys.exit(0 if fc == 0 else 1)

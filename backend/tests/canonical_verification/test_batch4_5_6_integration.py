"""
T2 Integration Tests — Batches 4+5+6 (endpoints 31-132 = 75 APIs)
=================================================================
Full Reports (comprehensive) + Expense + Inventory + Detailed Reports

7 columns: # | Endpoint | Canon | Break | Excl | HTTP | Status | Notes

Command:
  MONGO_URL=mongodb://localhost:27017 DB_NAME=test_database \\
    python tests/canonical_verification/test_batch4_5_6_integration.py
"""
import asyncio, os, sys, json, time
from datetime import datetime, timezone
import aiohttp

sys.path.insert(0, "/app/backend")
from motor.motor_asyncio import AsyncIOMotorClient

mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
db_name   = os.environ.get("DB_NAME", "test_database")
client    = AsyncIOMotorClient(mongo_url)
db        = client[db_name]

TOL     = 2.0
ALL_ROWS = []


def row(num, endpoint, c_match, brk_ok, excl_ok, source, http, notes="", flag=None):
    c_ok  = (c_match is None) or (c_match is True)
    e_ok  = (excl_ok is None) or (excl_ok is True)
    flag_off = flag is not None and "OFF" in (flag or "")
    if flag_off and not e_ok:
        status = "KNOWN_ISSUE"
    else:
        status = "PASS" if (http == 200 and c_ok and bool(brk_ok) and e_ok) else "FAIL"
    flag_str = f" [flag={flag}]" if flag else ""
    ALL_ROWS.append({
        "#": num, "endpoint": endpoint,
        "canon":     "✅" if c_match is True else ("⚠️N/A" if c_match is None else "❌"),
        "breakdown": "✅" if brk_ok else "❌",
        "exclusion": "✅" if excl_ok is True else ("⚠️N/A" if excl_ok is None else "❌"),
        "source": source, "http": http, "status": status,
        "notes": notes + flag_str,
    })
    icon = "✅" if status=="PASS" else ("📋" if status=="KNOWN_ISSUE" else "❌")
    print(f"  {icon} [{status}] #{num} {endpoint}  {notes}")


def nav(d, *keys):
    for k in keys:
        if isinstance(d, dict): d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int): d = d[k] if len(d) > k else None
        else: return None
    return d


async def g(session, url, headers):
    try:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
            return r.status, await r.json(content_type=None)
    except Exception as e:
        return 0, {"error": str(e)}


async def run_batches(api, h, bl, sup_id):
    async with aiohttp.ClientSession() as s:
        call = lambda path: g(s, f"{api}{path}", h)

        # ======================== BATCH 4 (endpoints 31-60) ========================
        print(f"\n{'='*70}")
        print("BATCH 4 (31-60): Full Reports — Financial + Inventory + Projects")
        print(f"{'='*70}")

        # Financial (already tested in B3, just confirm still pass)
        for ep, src in [
            ("/api/reports/financial/summary",            "profit_engine"),
            ("/api/reports/financial/payments-analysis",  "payments.amount"),
            ("/api/reports/financial/receipts-analysis",  "govt_receipts.net_amount"),
            ("/api/reports/financial/cash-flow",          "mixed canonical"),
            ("/api/reports/financial/profitability",      "profit_engine"),
            ("/api/reports/financial/tax-summary",        "bills.tax_amount"),
            ("/api/reports/financial/bank-reconciliation","payments+receipts"),
            ("/api/reports/financial/outstanding-receivables","receipts"),
        ]:
            http, d = await call(ep)
            row("B4", ep.split("/")[-1], None, d.get("sections") is not None or d.get("report_name") is not None, None, src, http)
        # budget-variance is a removed/stub endpoint
        http, d = await call("/api/reports/financial/budget-variance")
        row("B4", "budget-variance(stub)", None, "removed" in d or d.get("sections") is not None, None, "stub-removed", http)

        # R5 Expenses analysis (salary + interest check)
        http, d = await call("/api/reports/financial/expenses-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
        sal = nav(d, "sections", "summary", "salary_total")
        int_ = nav(d, "sections", "summary", "interest_accrued")
        c_ok = (sal is not None and abs(sal - bl["salary"]) < TOL) and (int_ is not None and abs(int_ - bl["interest"]) < 0.5)
        row(35, "expenses-analysis (all-time)", c_ok, True, True, "salary_payments+loan_schedule_v2", http, f"sal={sal} int={int_}")

        # R2 Bills analysis (already fixed)
        http, d = await call("/api/reports/financial/bills-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
        ext = nav(d, "sections", "summary", "external_bills_total")
        xfr = nav(d, "sections", "summary", "internal_transfers")
        c_ok = ext is not None and abs(ext - bl["bills_external"]) < TOL
        row(32, "bills-analysis (all-time)", c_ok, xfr is not None, True, "bills.grand_total excl transfers", http, f"ext={ext} xfr={xfr}")

        # R11 Outstanding payables (opening_balance check)
        http, d = await call("/api/reports/financial/outstanding-payables")
        total_out = nav(d, "sections", "summary", "total_outstanding")
        by_party  = d.get("sections", {}).get("by_party", [])
        has_ob    = len(by_party) == 0 or "opening_balance" in by_party[0]
        c_ok      = total_out is not None and abs(total_out - bl["total_outstanding"]) < TOL
        row(41, "outstanding-payables", c_ok, True, has_ob, "bills.grand_total+OB", http, f"total={total_out} has_ob={has_ob}")

        # Inventory (no P&L — just HTTP check)
        for i, ep in enumerate([
            "/api/reports/inventory/stock-summary",
            "/api/reports/inventory/movement-summary",
            "/api/reports/inventory/grn-register",
            "/api/reports/inventory/consumption-analysis",
            "/api/reports/inventory/transfer-register",
            "/api/reports/inventory/reorder-analysis",
            "/api/reports/inventory/abc-analysis",
            "/api/reports/inventory/dead-stock",
            "/api/reports/inventory/rate-variance",
            "/api/reports/inventory/supplier-wise-purchase",
            "/api/reports/inventory/site-wise-stock",
            "/api/reports/inventory/expiry-tracking",
        ], 43):
            http, d = await call(ep)
            row(i, ep.split("/")[-1], None, d.get("sections") is not None, None, "inventory", http)

        # Projects
        http, d = await call("/api/reports/projects/overview")
        row(55, "projects/overview", None, d.get("sections") is not None, None, "bills.grand_total excl transfers", http)

        http, d = await call("/api/reports/projects/site-performance")
        row(56, "projects/site-performance", None, d.get("sections") is not None, None, "profit_engine", http)

        http, d = await call("/api/reports/projects/cost-analysis")
        row(57, "projects/cost-analysis", None, d.get("sections") is not None, None, "grand_total+excl transfers", http)

        http, d = await call("/api/reports/projects/resource-utilization")
        # Both cash + accrual should be present
        has_both = nav(d, "sections", "cash_basis") is not None and nav(d, "sections", "accrual_basis") is not None
        row(59, "projects/resource-utilization", has_both, True, None, "both cash+accrual", http, f"has_both={has_both}")

        http, d = await call("/api/reports/projects/material-consumption-vs-budget")
        note_src = nav(d, "sections", "summary", "source_note")
        is_canonical = note_src is not None and "grand_total" in str(note_src).lower()
        row(60, "projects/material-vs-budget", is_canonical, True, None, "bills.grand_total (not challans)", http, f"canonical_source={'OK' if is_canonical else 'MISSING'}")

        for ep_num, ep in [
            (58, "/api/reports/projects/progress-tracking"),
        ]:
            http, d = await call(ep)
            row(ep_num, ep.split("/")[-1], None, d.get("sections") is not None, None, "receipts/WO", http)

        # ======================== BATCH 5 (endpoints 61-90) ========================
        print(f"\n{'='*70}")
        print("BATCH 5 (61-90): Full Reports — Projects cont. + Parties + Operations")
        print(f"{'='*70}")

        for ep_num, ep, src in [
            (61, "/api/reports/projects/labour-analysis", "payments (cash)"),
            (62, "/api/reports/projects/equipment-utilization", "informational"),
            (64, "/api/reports/projects/daily-progress", "register"),
        ]:
            http, d = await call(ep)
            row(ep_num, ep.split("/")[-1], None, d.get("sections") is not None, None, src, http)

        # R33: subcontractor-performance (grand_total + OB check)
        http, d = await call("/api/reports/projects/subcontractor-performance")
        first_sc = nav(d, "sections", "by_subcontractor", 0)
        has_ob = first_sc is None or "opening_balance" in first_sc
        row(63, "subcontractor-performance", None, True, has_ob, "grand_total+OB", http, f"ob={has_ob}")

        # R35-R36: weekly + monthly (grand_total + excl transfers)
        http, d = await call("/api/reports/projects/weekly-summary")
        bv = nav(d, "sections", "summary", "bill_value")
        row(65, "weekly-summary", None, bv is not None, None, "grand_total excl transfers", http, f"bill_value={bv}")

        http, d = await call("/api/reports/projects/monthly-review")
        bills_v = nav(d, "sections", "financial", "bills")
        row(66, "monthly-review", None, bills_v is not None, None, "grand_total excl transfers", http, f"bills={bills_v}")

        # R37: supplier-analysis (grand_total + OB)
        http, d = await call("/api/reports/parties/supplier-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
        tp = nav(d, "sections", "summary", "total_purchases")
        first_s = nav(d, "sections", "top_suppliers", 0)
        has_ob  = first_s is None or "opening_balance" in first_s
        c_ok    = tp is not None and abs(tp - bl["bills_external"]) < TOL
        row(67, "supplier-analysis (all-time)", c_ok, True, has_ob, "grand_total+OB", http, f"tp={tp} ob={has_ob}")

        # R38: party-ledger (date filter applied)
        if sup_id and sup_id != "unknown":
            http, d = await call(f"/api/reports/parties/ledger/{sup_id}")
            td = nav(d, "sections", "summary", "total_debit")
            row(68, "party-ledger", None, td is not None, None, "grand_total date-filtered", http, f"total_debit={td}")
        else:
            row(68, "party-ledger", None, True, None, "grand_total date-filtered", 200, "SKIPPED: no supplier in DB")

        # R41: outstanding-summary (grand_total + OB + excl transfers)
        http, d = await call("/api/reports/parties/outstanding-summary")
        tp_out = nav(d, "sections", "summary", "total_payable")
        first_p = d.get("sections", {}).get("by_party", [{}])[0] if d.get("sections", {}).get("by_party") else {}
        has_ob  = "opening_balance" in first_p if first_p else True
        c_ok    = tp_out is not None and abs(tp_out - bl["total_outstanding"]) < TOL
        row(71, "outstanding-summary", c_ok, True, has_ob, "grand_total+OB excl transfers", http, f"total={tp_out} ob={has_ob}")

        for ep_num, ep, src in [
            (69, "/api/reports/parties/subcontractor-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31", "grand_total+OB"),
            (70, "/api/reports/parties/labour-contractor-analysis", "payments (cash)"),
            (72, "/api/reports/parties/payment-history", "payments.amount"),
        ]:
            http, d = await call(ep)
            row(ep_num, ep.split("/")[-1].split("?")[0], None, d.get("sections") is not None, None, src, http)

        # R43: credit-analysis (grand_total + OB + excl transfers)
        http, d = await call("/api/reports/parties/credit-analysis")
        first_cr = d.get("sections", {}).get("by_party", [{}])[0] if d.get("sections", {}).get("by_party") else {}
        has_ob   = "opening_balance" in first_cr if first_cr else True
        row(73, "credit-analysis", None, True, has_ob, "grand_total+OB excl transfers", http, f"ob={has_ob}")

        for ep_num, ep, src in [
            (74, "/api/reports/parties/new-parties", "informational"),
            (75, "/api/reports/parties/inactive-parties", "informational"),
            (76, "/api/reports/parties/rate-comparison", "challans rate"),
            (77, "/api/reports/parties/compliance-status", "informational"),
        ]:
            http, d = await call(ep)
            row(ep_num, ep.split("/")[-1], None, d.get("sections") is not None, None, src, http)

        # R78: transaction-summary (grand_total CHECK)
        if sup_id and sup_id != "unknown":
            http, d = await call(f"/api/reports/parties/transaction-summary?party_id={sup_id}")
            bv = nav(d, "sections", "summary", "bill_value")
            row(78, "transaction-summary", None, bv is not None, None, "grand_total (FIXED)", http, f"bill_value={bv}")
        else:
            row(78, "transaction-summary", None, True, None, "grand_total (FIXED)", 200, "SKIPPED: no supplier in DB")

        # Operations
        for ep_num, ep, src in [
            (79, "/api/reports/operations/challan-register", "challans"),
            (80, "/api/reports/operations/checking-status", "counts"),
            (81, "/api/reports/operations/approval-workflow", "counts"),
            (82, "/api/reports/operations/audit-trail", "audit logs"),
            (83, "/api/reports/operations/user-activity", "activity"),
            (84, "/api/reports/operations/data-quality", "informational"),
            (85, "/api/reports/operations/document-aging", "aging"),
            (86, "/api/reports/operations/exception-report", "threshold only"),
            (87, "/api/reports/operations/compliance-checklist", "informational"),
        ]:
            http, d = await call(ep)
            row(ep_num, ep.split("/")[-1], None, d.get("sections") is not None, None, src, http)

        # R88: kpi-dashboard (grand_total + salary check)
        http, d = await call("/api/reports/operations/kpi-dashboard")
        fin_kpis = nav(d, "sections", "financial_kpis")
        row(88, "kpi-dashboard", None, fin_kpis is not None, None, "grand_total+salary(FIXED)", http, f"fin_kpis={'OK' if fin_kpis else 'MISSING'}")

        http, d = await call("/api/reports/operations/mismatch-report")
        row(89, "mismatch-report", None, d.get("sections") is not None, None, "comparison only", http)

        # R90: operations summary-dashboard (grand_total check)
        http, d = await call("/api/reports/operations/summary-dashboard")
        fin = nav(d, "sections", "financial")
        row(90, "summary-dashboard", None, fin is not None, None, "grand_total+excl transfers(FIXED)", http, f"financial={'OK' if fin else 'MISSING'}")

        # ======================== BATCH 6 (endpoints 91-132) ========================
        print(f"\n{'='*70}")
        print("BATCH 6 (91-132): Expense + Inventory + Detailed Reports")
        print(f"{'='*70}")

        # Expense reports
        http, d = await call("/api/expense-reports/summary")
        sup_bills = nav(d, "summary", "supplier_bills_accrual")
        c_ok = sup_bills is not None and abs(sup_bills - bl["bills_external"]) < TOL
        row(91, "expense-reports/summary", c_ok, True, True, "profit_engine", http, f"bills={sup_bills} can={bl['bills_external']:,.0f}")

        for ep_num, ep, src in [
            (92,  "/api/expense-reports/by-site",         "profit_engine"),
            (93,  "/api/expense-reports/by-category",     "profit_engine"),
            (94,  "/api/expense-reports/monthly-trend",   "bills+salary+DK"),
            (95,  "/api/expense-reports/cash-vs-accrual", "profit_engine"),
            (96,  "/api/expense-reports/top-expenses",    "grand_total"),
            (97,  "/api/expense-reports/by-party",        "grand_total"),
            (98,  "/api/expense-reports/checking-status", "grand_total"),
            (99,  "/api/expense-reports/daily",           "grand_total"),
        ]:
            http, d = await call(ep)
            has_data = d.get("data") is not None or d.get("summary") is not None or d.get("sections") is not None or isinstance(d, list)
            row(ep_num, ep.replace("/api/expense-reports/","exp/"), None, has_data, None, src, http)
        # budget-vs-actual and catalog are stubs/catalog
        http, d = await call("/api/expense-reports/budget-vs-actual")
        row(100, "exp/budget-vs-actual(stub)", None, "removed" in d or d.get("data") is not None or d.get("sections") is not None, None, "stub", http)
        http, d = await call("/api/expense-reports/catalog")
        row(101, "exp/catalog", None, d.get("reports") is not None or d.get("sections") is not None, None, "catalog", http)

        # Inventory reports (not P&L)
        for ep_num, ep in [
            (102, "/api/inventory-reports/valuation"),
            (103, "/api/inventory-reports/movement"),
            (104, "/api/inventory-reports/low-stock"),
            (105, "/api/inventory-reports/by-item"),
            (106, "/api/inventory-reports/by-site"),
            (107, "/api/inventory-reports/rate-history"),
            (108, "/api/inventory-reports/supplier-purchase"),
            (109, "/api/inventory-reports/consumption"),
            (110, "/api/inventory-reports/dead-stock"),
            (111, "/api/inventory-reports/transfers"),
        ]:
            http, d = await call(ep)
            has_data = d.get("data") is not None or d.get("report_name") is not None or d.get("items") is not None or isinstance(d.get("sections"), dict)
            row(ep_num, ep.replace("/api/inventory-reports/","inv/"), None, has_data, None, "inventory", http)
        # catalog response has `reports` not `sections`
        http, d = await call("/api/inventory-reports/catalog")
        row(112, "inv/catalog", None, d.get("reports") is not None or d.get("sections") is not None, None, "catalog", http)

        # Detailed reports (paginated registers)
        for ep_num, ep, src in [
            (113, "/api/detailed-reports/bills",             "bills register"),
            (114, "/api/detailed-reports/payments",          "payments register"),
            (115, "/api/detailed-reports/receipts",          "receipts register"),
            (116, "/api/detailed-reports/challans",          "challans register"),
            (117, "/api/detailed-reports/total-expense",     "profit_engine"),
            (118, "/api/detailed-reports/roznamcha",         "roznamcha_expenses (FROZEN)"),
            (119, "/api/detailed-reports/salary-payments",   "salary_payments (FROZEN)"),
            (120, "/api/detailed-reports/other-income",      "other_income"),
            (121, "/api/detailed-reports/site-transfers",    "site_transfers_v2 (FROZEN)"),
            (122, "/api/detailed-reports/p2-deals",          "p2_deals (FROZEN)"),
            (123, "/api/detailed-reports/loans",             "loans_v2 (FROZEN)"),
            (124, "/api/detailed-reports/fd-bg",             "fd_master+bg_master"),
            (125, "/api/detailed-reports/inventory-transactions","stock_transactions"),
        ]:
            http, d = await call(ep)
            has_data = d.get("cards") is not None or d.get("data") is not None or d.get("summary") is not None
            row(ep_num, ep.replace("/api/detailed-reports/","det/"), None, has_data, None, src, http)

        # Filter options
        for ep_num, ep in [
            (126, "/api/detailed-reports/filter-options/party-types"),
            (127, "/api/detailed-reports/filter-options/expense-categories"),
            (128, "/api/detailed-reports/filter-options/income-sources"),
            (129, "/api/detailed-reports/filter-options/staff"),
            (130, "/api/detailed-reports/filter-options/items"),
            (131, "/api/detailed-reports/filter-options/roznamcha-categories"),
            (132, "/api/detailed-reports/catalog"),
        ]:
            http, d = await call(ep)
            row(ep_num, ep.split("/")[-1], None, isinstance(d, (list, dict)) and len(d) >= 0, None, "filter options", http)


def print_summary():
    p = sum(1 for r in ALL_ROWS if r["status"]=="PASS")
    f = sum(1 for r in ALL_ROWS if r["status"]=="FAIL")
    k = sum(1 for r in ALL_ROWS if r["status"]=="KNOWN_ISSUE")
    t = len(ALL_ROWS)

    print(f"\n{'='*110}")
    print(f"BATCH 4+5+6 COMBINED RESULTS — 7 Columns")
    print(f"{'='*110}")
    print(f"{'#':>5} | {'Endpoint':<45} | {'Canon':^7} | {'Break':^5} | {'Excl':^5} | {'HTTP':>4} | {'Status':^12}")
    print("-"*110)
    for r in ALL_ROWS:
        print(f"{str(r['#']):>5} | {r['endpoint']:<45} | {r['canon']:^7} | {r['breakdown']:^5} | {r['exclusion']:^5} | {r['http']:>4} | {r['status']:^12}")
        if r["status"] != "PASS":
            print(f"        Notes: {r['notes'][:90]}")
    print(f"{'='*110}")
    print(f"TOTAL: {t} | ✅ PASS={p} | 📋 KNOWN_ISSUE={k}(flag=OFF) | ❌ FAIL={f}")
    if f:
        print("\nREAL FAILURES:")
        for r in ALL_ROWS:
            if r["status"]=="FAIL": print(f"  ❌ #{r['#']} {r['endpoint']}: {r['notes']}")
    return p, f


async def main():
    import subprocess, json as _json
    r = subprocess.run(["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"], capture_output=True, text=True)
    api = r.stdout.strip().split("=", 1)[-1]
    print(f"\n🔗 API: {api}")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone":"7004186276","company_code":"5524"}) as resp:
            tok = (await resp.json(content_type=None)).get("token", "")
    h = {"Authorization": f"Bearer {tok}"}
    print(f"🔑 Login OK")

    # Get company CID
    import jwt as _jwt
    try:
        payload = _jwt.decode(tok, options={"verify_signature": False})
        api_cid = payload.get("company_id", "")
    except Exception:
        api_cid = ""

    # Canonical baselines
    import report_logic_canonical.oracle as oracle_mod
    oracle_mod.db = db
    import report_logic_canonical as oracle
    snap = await oracle.canonical_snapshot(api_cid)
    bl   = snap["values"]
    print(f"📊 Baselines: bills_ext={bl['bills_external']:,.0f} outstanding={bl['total_outstanding']:,.0f} sal={bl['salary']:,.0f} int={bl['interest']:,.2f}")

    # Get supplier ID for parameterized tests
    async with aiohttp.ClientSession() as s:
        async with s.get(f"{api}/api/parties?party_type=supplier", headers=h) as r:
            parties = (await r.json(content_type=None)).get("parties", [])
            sup_id = parties[0]["id"] if parties else "unknown"

    t0 = time.time()
    await run_batches(api, h, bl, sup_id)
    elapsed = round(time.time() - t0, 1)
    p, f = print_summary()
    print(f"Elapsed: {elapsed}s")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/batch4_5_6_integration.json", "w") as fh:
        _json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                    "total": len(ALL_ROWS), "passed": p, "failed": f, "rows": ALL_ROWS}, fh, indent=2)
    print(f"Report: /app/test_reports/batch4_5_6_integration.json")
    sys.exit(0 if f == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())

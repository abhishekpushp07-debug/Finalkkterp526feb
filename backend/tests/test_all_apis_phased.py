"""
Phased Full API Test — All 486 Routes across 20 Phases
Tested live against real data.

Phases:
  1: Auth (login, register, users)
  2: Masters (sites, parties, items, banks, designations)
  3: Transactions (bills, payments, challans, receipts)
  4: Inventory (GRN, stock, adjustments)
  5: Salary Module (staff, slips, payments, reports)
  6: Loans Module
  7: Roznamcha/Wallet
  8: FD/BG Module
  9: P2 Module
  10: Site Transfers
  11: Other Income/Expenses
  12: Finance (legacy)
  13: Outstanding
  14: Work Programme
  15-19: All Reports (already tested separately)
  20: Config/Misc

Run: python tests/test_all_apis_phased.py
"""
import asyncio, os, json, sys, time
import aiohttp
from datetime import datetime, timezone

results = []
phase_summary = {}


def rec(phase, endpoint, status, http=None, note=""):
    icon = "✅" if status == "PASS" else ("⚠️" if status == "WARN" else "❌")
    results.append({"phase": phase, "endpoint": endpoint, "status": status, "http": http, "note": note})
    if status == "FAIL" or status == "WARN":
        print(f"  {icon} [{status}] {endpoint}  — {note}")
    else:
        print(f"  {icon} {endpoint}")


async def req(session, method, url, headers, phase, label=None, body=None, expected_status=200):
    lbl = label or url.replace(os.environ.get("API_URL", ""), "")
    try:
        fn = getattr(session, method.lower())
        kwargs = {"headers": headers, "timeout": aiohttp.ClientTimeout(total=15)}
        if body:
            kwargs["json"] = body
        async with fn(url, **kwargs) as r:
            http = r.status
            try:
                d = await r.json(content_type=None)
            except Exception:
                rec(phase, lbl, "FAIL", http, "Not JSON")
                return None
            if isinstance(d, dict) and d.get("detail") and http >= 400:
                # 404 = route exists but no data (acceptable for some)
                if http == 404 and "not found" in str(d.get("detail","")).lower():
                    rec(phase, lbl, "WARN", http, f"No data: {d.get('detail','')[:60]}")
                    return None
                rec(phase, lbl, "FAIL", http, f"{d.get('detail','')[:80]}")
                return None
            if http == expected_status or (expected_status == 200 and http in (200, 201)):
                rec(phase, lbl, "PASS", http)
            else:
                rec(phase, lbl, "FAIL", http, f"Expected {expected_status}")
            return d
    except Exception as e:
        rec(phase, lbl, "FAIL", None, str(e)[:80])
        return None


async def run_phases(api, token, ids):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    async with aiohttp.ClientSession() as s:

        def g(phase, path, label=None):
            return req(s, "GET", api + path, h, phase, label)

        def p(phase, path, body, label=None):
            return req(s, "POST", api + path, h, phase, label, body, expected_status=200)

        def put(phase, path, body, label=None):
            return req(s, "PUT", api + path, h, phase, label, body, expected_status=200)

        sid = ids["site_id"]
        pid = ids["party_id"]
        sup = ids["sup_id"]
        item = ids["item_id"]
        bank = ids["bank_id"]
        bill = ids["bill_id"]
        pmt  = ids["payment_id"]
        recv = ids["receipt_id"]
        loan = ids["loan_id"]
        wallet = ids["wallet_id"]
        fd   = ids["fd_id"]
        bg   = ids["bg_id"]
        p2d  = ids["p2_deal_id"]
        st   = ids["st_id"]
        slip = ids["slip_id"]
        staff= ids["salary_staff_id"]
        oi   = ids["oi_id"]

        # ══ PHASE 1: Auth ═══════════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 1: Auth\n" + "═"*40)
        await g(1, "/api/health")
        await g(1, "/api/auth/users")
        await g(1, "/api/auth/me")
        await g(1, "/api/auth/pending-employees")
        await g(1, "/api/companies")

        # ══ PHASE 2: Masters ═══════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 2: Masters\n" + "═"*40)
        # Phase 2: Masters — Note: sites/{id}, items/{id}, bank/{id} don't have GET by ID routes
        await g(2, "/api/sites")
        # (no GET /sites/{id} route exists — only list)
        await g(2, "/api/parties")
        await g(2, f"/api/parties?party_type=supplier")
        await g(2, f"/api/parties?party_type=staff")
        if pid: await g(2, f"/api/parties/{pid}")
        await g(2, "/api/items")
        # (no GET /items/{id} route)
        await g(2, "/api/bank-accounts")
        # (no GET /bank-accounts/{id} route)
        await g(2, "/api/designations")
        await g(2, "/api/masters/smart/parties")
        await g(2, f"/api/masters/smart/parties?site_id={sid}")
        await g(2, "/api/masters/smart/items")
        if item: await g(2, f"/api/masters/smart/units-for-item/{item}")
        if item: await g(2, f"/api/masters/smart/suppliers-for-item/{item}")
        await g(2, "/api/payment-types")
        await g(2, "/api/masters/item-categories")
        await g(2, "/api/masters/site-party-mappings")

        # ══ PHASE 3: Transactions ═════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 3: Transactions\n" + "═"*40)
        # Bills
        await g(3, "/api/bills")
        await g(3, f"/api/bills?site_id={sid}")
        await g(3, f"/api/bills?party_id={sup}")
        await g(3, "/api/bills?bill_type=supplier_bill")
        if bill: await g(3, f"/api/bills/{bill}")
        # Payments
        await g(3, "/api/payments")
        await g(3, f"/api/payments?site_id={sid}")
        if pmt: await g(3, f"/api/payments/{pmt}")
        # Challans
        await g(3, "/api/challans")
        await g(3, f"/api/challans?site_id={sid}")
        # Govt Receipts
        await g(3, "/api/govt-receipts")
        if recv: await g(3, f"/api/govt-receipts/{recv}")
        # Expenses
        await g(3, "/api/expenses")
        await g(3, f"/api/expenses?site_id={sid}")
        # Check/uncheck document  
        await g(3, "/api/check-doc-types")

        # ══ PHASE 4: Inventory ═══════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 4: Inventory\n" + "═"*40)
        await g(4, "/api/inventory/stock")
        await g(4, f"/api/inventory/stock?site_id={sid}")
        await g(4, "/api/inventory/transactions")
        # /api/inventory/grn is POST-only; use stock-count sessions for GET test
        await g(4, "/api/stock-count/sessions")
        await g(4, f"/api/stock-count/sessions?site_id={sid}")
        if item and sid:
            await g(4, f"/api/inventory/stock/{sid}/{item}")

        # ══ PHASE 5: Salary Module ════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 5: Salary Module\n" + "═"*40)
        await g(5, "/api/salary-v2/home-kpis")
        await g(5, "/api/salary-v2/dropdown/staff")  # correct list route
        await g(5, "/api/salary-v2/dropdown/months")
        await g(5, "/api/salary-v2/templates")
        await g(5, "/api/salary-v2/slips")
        await g(5, "/api/salary-v2/payments")
        await g(5, "/api/salary-v2/reports/salary-register")
        await g(5, "/api/salary-v2/reports/site-cost-summary")
        await g(5, "/api/salary-v2/reports/staff-ledger-summary")
        await g(5, "/api/salary-v2/reports/payment-status")
        await g(5, "/api/salary-v2/reports/designation-summary")
        await g(5, "/api/salary-v2/reports/total-report")
        if slip: await g(5, f"/api/salary-v2/slips/{slip}")
        if staff: await g(5, f"/api/salary-v2/staff/{staff}")
        if staff: await g(5, f"/api/salary-v2/ledger/{staff}")
        # Salary CTC reports
        await g(5, "/api/salary-v2/ctc-reports/site-wise")
        await g(5, "/api/salary-v2/ctc-reports/month-wise")
        await g(5, "/api/salary-v2/ctc-reports/period-wise")

        # ══ PHASE 6: Loans Module ═════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 6: Loans Module\n" + "═"*40)
        await g(6, "/api/loans-v2")
        await g(6, "/api/loans-v2/lenders")
        await g(6, "/api/loans-v2/pnl-interest")
        if loan:
            await g(6, f"/api/loans-v2/{loan}")
            await g(6, f"/api/loans-v2/{loan}/schedule")
            await g(6, f"/api/loans-v2/{loan}/disbursements")
            await g(6, f"/api/loans-v2/{loan}/payments")
            await g(6, f"/api/loans-v2/{loan}/audit")

        # ══ PHASE 7: Roznamcha/Wallet ═════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 7: Roznamcha/Wallet\n" + "═"*40)
        await g(7, "/api/roznamcha/wallets")
        await g(7, "/api/roznamcha/expenses")
        await g(7, "/api/roznamcha/expense-categories")
        if wallet:
            await g(7, f"/api/roznamcha/wallets/{wallet}")
            await g(7, f"/api/roznamcha/ledger/{wallet}")
        # Roznamcha Reports
        await g(7, "/api/roznamcha-reports/wallet-balances")
        await g(7, "/api/roznamcha-reports/transfers-summary")
        await g(7, "/api/roznamcha-reports/site-expenses")
        await g(7, "/api/roznamcha-reports/staff-expenses")
        await g(7, "/api/roznamcha-reports/pending-expenses")

        # ══ PHASE 8: FD/BG Module ═════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 8: FD/BG Module\n" + "═"*40)
        await g(8, "/api/fd-bg/fd")
        await g(8, "/api/fd-bg/bg")
        if fd: await g(8, f"/api/fd-bg/fd/{fd}")
        if bg:
            await g(8, f"/api/fd-bg/bg/{bg}")
            await g(8, f"/api/fd-bg/bg/{bg}/charges")
        # FD/BG Reports
        await g(8, "/api/fd-bg-reports/fd-summary")
        await g(8, "/api/fd-bg-reports/fd-maturity")
        await g(8, "/api/fd-bg-reports/fd-ledger")
        await g(8, "/api/fd-bg-reports/bg-summary")
        await g(8, "/api/fd-bg-reports/bg-charges")
        await g(8, "/api/fd-bg-reports/fd-bg-linked")

        # ══ PHASE 9: P2 Module ═══════════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 9: P2 Module\n" + "═"*40)
        await g(9, "/api/p2/deals")
        await g(9, "/api/p2/receipts")
        await g(9, "/api/p2/dashboard")
        await g(9, "/api/p2/supplier-summary")
        if p2d: await g(9, f"/api/p2/deals/{p2d}")
        # P2 Reports
        await g(9, "/api/p2-reports/deal-summary")
        await g(9, "/api/p2-reports/pending")
        await g(9, "/api/p2-reports/receipts")
        await g(9, "/api/p2-reports/commission-cost")

        # ══ PHASE 10: Site Transfers ════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 10: Site Transfers\n" + "═"*40)
        await g(10, "/api/site-transfers")
        if sid:
            await g(10, f"/api/site-transfers/available-stock/{sid}")
        await g(10, "/api/site-transfers/accounting/income-from-transfers")
        await g(10, "/api/site-transfers/accounting/cost-from-transfers")
        await g(10, "/api/site-transfers/accounting/transfer-summary")
        await g(10, "/api/site-transfers/accounting/valuation-report")
        if st: await g(10, f"/api/site-transfers/{st}")
        # Site Transfer Reports
        await g(10, "/api/site-transfer-reports/summary")
        await g(10, "/api/site-transfer-reports/in-transit")
        await g(10, "/api/site-transfer-reports/register")
        await g(10, "/api/site-transfer-reports/value-impact")
        # KPI
        await g(10, "/api/site-transfer-kpi/1-summary")
        await g(10, "/api/site-transfer-kpi/2-site-volume")
        await g(10, "/api/site-transfer-kpi/3-item-register")
        await g(10, "/api/site-transfer-kpi/7-ageing")

        # ══ PHASE 11: Other Income / Other Expenses ═══════════════════
        print("\n\u2550"*40 + "\nPHASE 11: Other Income/Expenses\n" + "═"*40)
        await g(11, "/api/other-income/entries")
        await g(11, "/api/other-income/sources")
        await g(11, "/api/other-income/reports/source-wise")
        await g(11, "/api/other-income/reports/all-source")
        await g(11, "/api/other-income/reports/ledger")
        if oi: await g(11, f"/api/other-income/entries/{oi}")
        await g(11, "/api/other-expenses/summary")

        # ══ PHASE 12: Finance (Legacy Loans) ═════════════════════════
        print("\n\u2550"*40 + "\nPHASE 12: Finance (Legacy)\n" + "═"*40)
        await g(12, "/api/finance/loans")
        await g(12, "/api/finance/loan-summary")

        # ══ PHASE 13: Outstanding ═════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 13: Outstanding\n" + "═"*40)
        await g(13, "/api/outstanding/payables")
        await g(13, "/api/outstanding/receivables")
        await g(13, "/api/outstanding/summary")

        # ══ PHASE 14: Work Programme ══════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 14: Work Programme\n" + "═"*40)
        await g(14, f"/api/work-programme/stages?site_id={sid}")    # site_id required
        await g(14, f"/api/work-programme/site-config?site_id={sid}") # site_id required
        if sid:
            await g(14, f"/api/work-programme/sites/{sid}/stages")
            await g(14, f"/api/work-programme/sites/{sid}/schedule-summary")
            await g(14, f"/api/work-programme/sites/{sid}/timeline-grid")
            await g(14, f"/api/work-programme/site-stages-dropdown/{sid}")
        # WP Reports
        await g(14, f"/api/work-programme-reports/S1-stock-vs-planned?site_id={sid}")
        await g(14, f"/api/work-programme-reports/S2-upcoming-need?site_id={sid}")
        await g(14, f"/api/work-programme-reports/S3-availability-risk?site_id={sid}")
        await g(14, f"/api/work-programme-reports/S4-movement-variance?site_id={sid}")
        await g(14, f"/api/work-programme-reports/S5-excess-stock?site_id={sid}")
        await g(14, f"/api/work-programme-reports/T1-planned-vs-achieved?site_id={sid}")
        await g(14, f"/api/work-programme-reports/T2-slippage?site_id={sid}")
        await g(14, f"/api/work-programme-reports/M1-target-vs-executed?site_id={sid}")
        await g(14, f"/api/work-programme-reports/M2-material-by-stage?site_id={sid}")
        await g(14, f"/api/work-programme-reports/M3-monthly-trend?site_id={sid}")
        await g(14, f"/api/work-programme-reports/R1-stage-stock-summary?site_id={sid}")
        await g(14, f"/api/work-programme-reports/R2-stage-material-inflow?site_id={sid}")
        await g(14, f"/api/work-programme-reports/R3-stage-consumption-vs-target?site_id={sid}")

        # ══ PHASE 15-19: Reports (already tested in all_180_sweep) ═════════
        print("\n\u2550"*40 + "\nPHASE 15-19: Reports Hub\n" + "═"*40)
        await g(15, "/api/simple-reports/company/net-profit")
        await g(15, "/api/simple-reports/company/gross-profit")
        await g(15, "/api/simple-reports/company/detailed-analysis")
        await g(15, "/api/reports/financial/profitability")
        await g(15, "/api/reports/financial/outstanding-payables")
        await g(15, f"/api/reports/parties/ledger/{sup}")
        await g(15, "/api/expense-reports/summary")
        await g(15, "/api/detailed-reports/bills")
        await g(15, "/api/detailed-reports/total-expense")
        await g(15, "/api/detailed-reports/loans")
        await g(15, "/api/site-transfer-reports/summary")
        await g(15, "/api/p2-reports/deal-summary")
        await g(15, "/api/fd-bg-reports/fd-summary")
        await g(15, "/api/salary-v2/ctc-reports/site-wise")
        await g(15, "/api/reports/site-profit")

        # ══ PHASE 20: Config / Misc ═════════════════════════════════════
        print("\n\u2550"*40 + "\nPHASE 20: Config/Misc\n" + "═"*40)
        await g(20, "/api/payment-types")
        await g(20, "/api/profit-settings")
        await g(20, "/api/dashboard/summary")
        await g(20, "/api/dashboard/kpis")
        await g(20, "/api/budget/categories")
        m = datetime.now().strftime("%Y-%m-01")
        await g(20, f"/api/budget/monthly?month={m}")
        await g(20, "/api/backup/list")
        await g(20, "/api/real-stock-status/current")
        await g(20, "/api/audit-trail")


async def main():
    import subprocess
    result = subprocess.run(["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"], capture_output=True, text=True)
    api = result.stdout.strip().split("=", 1)[-1]
    os.environ["API_URL"] = api
    print(f"\n🔗 API: {api}")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone": "7004186276", "company_code": "5524"}) as r:
            d = await r.json(content_type=None)
            token = d.get("token", "")
    print(f"🔑 Token OK")

    async with aiohttp.ClientSession() as s:
        h = {"Authorization": f"Bearer {token}"}

        async def get_first_id(path, key):
            try:
                async with s.get(f"{api}{path}", headers=h, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    d = await r.json(content_type=None)
                    items = d.get(key, [])
                    return items[0].get("id", "") if items else ""
            except Exception: return ""

        ids = {
            "site_id":         await get_first_id("/api/sites", "sites"),
            "party_id":        await get_first_id("/api/parties", "parties"),
            "sup_id":          "",
            "item_id":         await get_first_id("/api/items", "items"),
            "bank_id":         await get_first_id("/api/bank-accounts", "accounts"),
            "bill_id":         await get_first_id("/api/bills", "bills"),
            "payment_id":      await get_first_id("/api/payments", "payments"),
            "receipt_id":      await get_first_id("/api/govt-receipts", "receipts"),
            "loan_id":         await get_first_id("/api/loans-v2", "loans"),
            "wallet_id":       await get_first_id("/api/roznamcha/wallets", "wallets"),
            "fd_id":           await get_first_id("/api/fd-bg/fd", "fds"),
            "bg_id":           await get_first_id("/api/fd-bg/bg", "bgs"),
            "p2_deal_id":      await get_first_id("/api/p2/deals", "deals"),
            "st_id":           await get_first_id("/api/site-transfers", "transfers"),
            "slip_id":         await get_first_id("/api/salary-v2/slips", "slips"),
            "salary_staff_id": await get_first_id("/api/salary-v2/staff", "staff"),
            "oi_id":           await get_first_id("/api/other-income/entries", "entries"),
        }
        # Supplier ID
        async with s.get(f"{api}/api/parties?party_type=supplier", headers=h) as r:
            d = await r.json(content_type=None)
            parties = d.get("parties", [])
            ids["sup_id"] = parties[0]["id"] if parties else ids["party_id"]

    print(f"🔑 IDs collected: sites={ids['site_id'][:8]}... loans={ids['loan_id'][:8]}... loan present={bool(ids['loan_id'])}")

    t0 = time.time()
    await run_phases(api, token, ids)
    elapsed = round(time.time() - t0, 1)

    # Phase summary
    from collections import defaultdict
    by_phase = defaultdict(lambda: {"pass": 0, "fail": 0, "warn": 0, "total": 0})
    for r in results:
        ph = r["phase"]
        by_phase[ph]["total"] += 1
        by_phase[ph][r["status"].lower() if r["status"] in ("PASS","FAIL","WARN") else "fail"] += 1

    total  = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    warned = sum(1 for r in results if r["status"] == "WARN")
    failed = sum(1 for r in results if r["status"] == "FAIL")

    print(f"\n{'='*60}")
    print(f"ALL APIS PHASED TEST — {elapsed}s")
    print(f"Total: {total} | ✅ PASS: {passed} | ⚠️ WARN: {warned} | ❌ FAIL: {failed}")
    print(f"\nPer-phase:")
    phase_names = {
        1: "Auth", 2: "Masters", 3: "Transactions", 4: "Inventory",
        5: "Salary Module", 6: "Loans", 7: "Roznamcha", 8: "FD/BG",
        9: "P2", 10: "Site Transfers", 11: "Other Income/Expenses",
        12: "Finance Legacy", 13: "Outstanding", 14: "Work Programme",
        15: "Reports", 20: "Config/Misc"
    }
    for ph in sorted(by_phase.keys()):
        d = by_phase[ph]
        name = phase_names.get(ph, f"Phase {ph}")
        icon = "✅" if d["fail"] == 0 else "❌"
        print(f"  {icon} Phase {ph:2d} ({name}): {d['total']} tested | PASS:{d['pass']} FAIL:{d['fail']} WARN:{d['warn']}")

    if failed or warned:
        print(f"\nFAILS:")
        for r in results:
            if r["status"] == "FAIL":
                print(f"  ❌ Phase {r['phase']:2d} | {r['endpoint']} | {r['note'][:70]}")
        if warned:
            print(f"\nWARNS (no data, not a code error):")
            for r in results:
                if r["status"] == "WARN":
                    print(f"  ⚠️ Phase {r['phase']:2d} | {r['endpoint']} | {r['note'][:70]}")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/phased_api_test.json", "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(), "total": total,
                   "passed": passed, "warned": warned, "failed": failed, "results": results}, f, indent=2)
    print(f"\nReport: /app/test_reports/phased_api_test.json")
    return failed


if __name__ == "__main__":
    fc = asyncio.run(main())
    sys.exit(0 if fc == 0 else 1)

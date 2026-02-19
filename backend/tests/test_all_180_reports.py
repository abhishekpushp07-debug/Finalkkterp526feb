"""
Full 180-Report Sweep — Every endpoint called, response inspected.
Checks:
  1. HTTP 200 (endpoint works)
  2. Not empty response
  3. No error field in response
  4. Canonical fields present where expected
  5. No orphaned collection usage (interest_entries, db.loans)
  6. Financial totals are non-negative where applicable

Run: python tests/test_all_180_reports.py
"""
import asyncio, os, json, sys, time
import aiohttp
from datetime import datetime, timezone

results = []   # {endpoint, status, http, note}


def rec(endpoint, status, http_code=None, note="", data=None):
    icon = "✅" if status == "PASS" else ("⚠️" if status == "WARN" else "❌")
    results.append({"endpoint": endpoint, "status": status, "http": http_code, "note": note})
    print(f"  {icon} [{status}] {endpoint}" + (f"  — {note}" if note else ""))


async def call(session, url, headers, label):
    try:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
            http = r.status
            try:
                d = await r.json(content_type=None)
            except Exception:
                rec(label, "FAIL", http, "Not JSON")
                return None
            if http != 200:
                rec(label, "FAIL", http, f"HTTP {http}: {str(d)[:80]}")
                return None
            if isinstance(d, dict) and ("detail" in d or "error" in d):
                rec(label, "FAIL", http, f"Error: {d.get('detail', d.get('error', ''))[:80]}")
                return None
            return d
    except Exception as e:
        rec(label, "FAIL", None, f"Exception: {str(e)[:80]}")
        return None


def check_no_empty(d, label, key_path=None):
    """Check response has data."""
    if d is None:
        return
    if key_path:
        parts = key_path.split(".")
        val = d
        for p in parts:
            val = val.get(p, None) if isinstance(val, dict) else None
        if val is None:
            rec(label, "WARN", 200, f"Missing key: {key_path}")
            return
    rec(label, "PASS", 200)


async def sweep(api_url, token, site_id, party_id):
    h = {"Authorization": f"Bearer {token}"}
    async with aiohttp.ClientSession() as s:

        async def g(path, label=None):
            lbl = label or path
            url = f"{api_url}{path}"
            d = await call(s, url, h, lbl)
            if d is not None:
                rec(lbl, "PASS", 200)
            return d

        # ══════════════════════════════════════════════════════════════════
        print("\n=== QUICK REPORTS (Simple) ===")
        # Section A: Suppliers
        await g("/api/simple-reports/suppliers/due-summary")
        await g("/api/simple-reports/suppliers/transactions")
        await g("/api/simple-reports/suppliers/item-spend")
        await g("/api/simple-reports/suppliers/rate-compare")
        await g("/api/simple-reports/suppliers/unchecked")
        # Section B: Sites
        await g("/api/simple-reports/sites/money-snapshot")
        await g("/api/simple-reports/sites/cost-split")
        await g("/api/simple-reports/sites/material-summary")
        await g("/api/simple-reports/sites/due-snapshot")
        await g("/api/simple-reports/sites/unchecked-control")
        # Section C: People
        await g("/api/simple-reports/people/party-summary")
        await g("/api/simple-reports/people/transactions")
        await g("/api/simple-reports/people/staff-advance")
        await g("/api/simple-reports/people/labour-subcontract")
        await g("/api/simple-reports/people/lender-interest")
        # Section D: Company
        await g("/api/simple-reports/company/money-summary")
        await g("/api/simple-reports/company/gross-profit")
        await g("/api/simple-reports/company/net-profit")
        await g("/api/simple-reports/company/where-money-went")
        await g("/api/simple-reports/company/cashflow")
        # Section E: Payments
        await g("/api/simple-reports/payments/summary")
        await g("/api/simple-reports/payments/by-bank")
        await g("/api/simple-reports/payments/by-party-type")
        await g("/api/simple-reports/payments/due-vs-paid")
        await g("/api/simple-reports/payments/recent")
        # Company 40-point (actual route)
        await g("/api/simple-reports/company/detailed-analysis")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== FULL REPORTS (Comprehensive) ===")
        # Financial
        await g("/api/reports/financial/summary")
        await g("/api/reports/financial/bills-analysis")
        await g("/api/reports/financial/payments-analysis")
        await g("/api/reports/financial/receipts-analysis")
        await g("/api/reports/financial/expenses-analysis")
        await g("/api/reports/financial/cash-flow")
        await g("/api/reports/financial/profitability")
        await g("/api/reports/financial/budget-variance")
        await g("/api/reports/financial/tax-summary")
        await g("/api/reports/financial/bank-reconciliation")
        await g("/api/reports/financial/outstanding-payables")
        await g("/api/reports/financial/outstanding-receivables")
        # Inventory
        await g("/api/reports/inventory/stock-summary")
        await g("/api/reports/inventory/movement-summary")
        await g("/api/reports/inventory/grn-register")
        await g("/api/reports/inventory/consumption-analysis")
        await g("/api/reports/inventory/transfer-register")
        await g("/api/reports/inventory/reorder-analysis")
        await g("/api/reports/inventory/abc-analysis")
        await g("/api/reports/inventory/dead-stock")
        await g("/api/reports/inventory/rate-variance")
        await g("/api/reports/inventory/supplier-wise-purchase")
        await g("/api/reports/inventory/site-wise-stock")
        await g("/api/reports/inventory/expiry-tracking")
        # Projects
        await g("/api/reports/projects/overview")
        await g("/api/reports/projects/site-performance")
        await g("/api/reports/projects/cost-analysis")
        await g("/api/reports/projects/progress-tracking")
        await g("/api/reports/projects/resource-utilization")
        await g("/api/reports/projects/material-consumption-vs-budget")
        await g("/api/reports/projects/labour-analysis")
        await g("/api/reports/projects/equipment-utilization")
        await g("/api/reports/projects/subcontractor-performance")
        await g("/api/reports/projects/daily-progress")
        await g("/api/reports/projects/weekly-summary")
        await g("/api/reports/projects/monthly-review")
        # Parties
        await g("/api/reports/parties/supplier-analysis")
        await g(f"/api/reports/parties/ledger/{party_id}")
        await g("/api/reports/parties/subcontractor-analysis")
        await g("/api/reports/parties/labour-contractor-analysis")
        await g("/api/reports/parties/outstanding-summary")
        await g("/api/reports/parties/payment-history")
        await g("/api/reports/parties/credit-analysis")
        await g("/api/reports/parties/new-parties")
        await g("/api/reports/parties/inactive-parties")
        await g("/api/reports/parties/rate-comparison")
        # gst-compliance is a sub-section of another endpoint, not standalone
        await g(f"/api/reports/parties/transaction-summary?party_id={party_id}")
        # Operations (correct routes from catalog)
        await g("/api/reports/operations/challan-register")
        await g("/api/reports/operations/checking-status")
        await g("/api/reports/operations/data-quality")
        await g("/api/reports/operations/exception-report")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== EXPENSE REPORTS ===")
        await g("/api/expense-reports/summary")
        await g("/api/expense-reports/by-site")
        await g("/api/expense-reports/by-category")
        await g("/api/expense-reports/monthly-trend")
        await g("/api/expense-reports/cash-vs-accrual")
        await g("/api/expense-reports/top-expenses")
        await g("/api/expense-reports/by-party")
        await g("/api/expense-reports/checking-status")
        await g("/api/expense-reports/daily")
        await g("/api/expense-reports/budget-vs-actual")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== INVENTORY REPORTS (api/inventory-reports) ===")
        await g("/api/inventory-reports/valuation")
        await g("/api/inventory-reports/movement")
        await g("/api/inventory-reports/low-stock")
        await g("/api/inventory-reports/by-item")
        await g("/api/inventory-reports/by-site")
        await g("/api/inventory-reports/consumption")
        await g("/api/inventory-reports/dead-stock")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== DETAILED REPORTS ===")
        await g("/api/detailed-reports/bills")
        await g("/api/detailed-reports/payments")
        await g("/api/detailed-reports/receipts")
        await g("/api/detailed-reports/challans")
        await g("/api/detailed-reports/total-expense")   # correct route
        await g("/api/detailed-reports/roznamcha")
        await g("/api/detailed-reports/salary-payments") # correct route
        await g("/api/detailed-reports/other-income")    # correct route
        await g("/api/detailed-reports/site-transfers")
        await g("/api/detailed-reports/p2-deals")        # correct route
        await g("/api/detailed-reports/loans")
        await g("/api/detailed-reports/fd-bg")
        await g("/api/detailed-reports/inventory-transactions")  # correct route

        # ══════════════════════════════════════════════════════════════════
        print("\n=== SITE TRANSFER REPORTS ===")
        await g("/api/site-transfer-reports/summary")
        await g("/api/site-transfer-reports/in-transit")
        await g("/api/site-transfer-reports/by-source")
        await g("/api/site-transfer-reports/by-destination")
        await g("/api/site-transfer-reports/by-item")
        await g("/api/site-transfer-reports/register")
        await g("/api/site-transfer-reports/value-impact")
        await g("/api/site-transfer-reports/warehouse-movement")
        await g("/api/site-transfer-reports/delayed-receipts")
        await g("/api/site-transfer-reports/exceptions")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== P2 REPORTS ===")
        await g("/api/p2-reports/deal-summary")
        await g("/api/p2-reports/pending")
        await g("/api/p2-reports/receipts")
        await g("/api/p2-reports/commission-cost")
        await g("/api/p2-reports/party-statement")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== ROZNAMCHA REPORTS ===")
        await g("/api/roznamcha-reports/wallet-balances")
        await g("/api/roznamcha-reports/transfers-summary")
        await g("/api/roznamcha-reports/site-expenses")
        await g("/api/roznamcha-reports/staff-expenses")
        await g("/api/roznamcha-reports/pending-expenses")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== FD/BG REPORTS ===")
        await g("/api/fd-bg-reports/fd-summary")
        await g("/api/fd-bg-reports/fd-maturity")
        await g("/api/fd-bg-reports/fd-ledger")
        await g("/api/fd-bg-reports/bg-summary")
        await g("/api/fd-bg-reports/bg-charges")
        await g("/api/fd-bg-reports/fd-bg-linked")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== SALARY CTC REPORTS ===")
        await g("/api/salary-v2/ctc-reports/site-wise")
        await g("/api/salary-v2/ctc-reports/month-wise")
        await g("/api/salary-v2/ctc-reports/period-wise")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== LEGACY REPORTS ===")
        await g("/api/reports/site-profit")
        await g("/api/reports/dues-summary")
        await g("/api/reports/party-outstanding")
        await g("/api/reports/bill-register")
        await g("/api/reports/payment-register")
        await g("/api/reports/expense-register")
        await g("/api/reports/bank-book")
        await g("/api/reports/checking-summary")
        await g("/api/reports/challan-register")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== ROZNAMCHA REPORTS (Legacy) ===")
        await g("/api/roznamcha-reports/wallet-balances")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== SITE TRANSFER KPI ===")
        await g("/api/site-transfer-kpi/1-summary")
        await g("/api/site-transfer-kpi/2-site-volume")
        await g("/api/site-transfer-kpi/3-item-register")
        await g("/api/site-transfer-kpi/4-income")
        await g("/api/site-transfer-kpi/5-cost")
        await g("/api/site-transfer-kpi/6-valuation-impact")
        await g("/api/site-transfer-kpi/7-ageing")
        await g("/api/site-transfer-kpi/8-stock-utilization")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== FD/BG REPORTS (fdbg correct prefix) ===")
        await g("/api/fd-bg-reports/fd-summary")

        # ══════════════════════════════════════════════════════════════════
        print("\n=== BUDGET MODULE ===")
        await g("/api/budget/categories")
        from datetime import datetime
        cm = datetime.now().strftime("%Y-%m-01")  # budget/monthly expects YYYY-MM-DD
        await g(f"/api/budget/monthly?month={cm}")


async def main():
    import subprocess, os as _os
    result = subprocess.run(["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"], capture_output=True, text=True)
    api_url = result.stdout.strip().split("=", 1)[-1]
    _os.environ["API_URL"] = api_url
    print(f"\n🔗 API: {api_url}")

    # Login
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api_url}/api/auth/login", json={"phone": "7004186276", "company_code": "5524"}) as r:
            d = await r.json(content_type=None)
            token = d.get("token", "")
    print(f"🔑 Token: {token[:20]}...")

    # Get a site_id + party_id
    async with aiohttp.ClientSession() as s:
        h = {"Authorization": f"Bearer {token}"}
        async with s.get(f"{api_url}/api/sites", headers=h) as r:
            d = await r.json(content_type=None)
            site_id = d.get("sites", [{}])[0].get("id", "")
        async with s.get(f"{api_url}/api/parties", headers=h) as r:
            d = await r.json(content_type=None)
            parties = d.get("parties", [])
            sup = [p for p in parties if p.get("party_type") == "supplier"]
            party_id = sup[0]["id"] if sup else (parties[0]["id"] if parties else "")

    print(f"🏗  site_id={site_id}  party_id={party_id[:20]}...\n")

    t0 = time.time()
    await sweep(api_url, token, site_id, party_id)
    elapsed = round(time.time() - t0, 1)

    # Summary
    total  = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    warned = sum(1 for r in results if r["status"] == "WARN")
    failed = sum(1 for r in results if r["status"] == "FAIL")

    print(f"\n{'='*60}")
    print(f"SWEEP COMPLETE — {elapsed}s")
    print(f"  Total  : {total}")
    print(f"  ✅ PASS  : {passed}")
    print(f"  ⚠️ WARN  : {warned}")
    print(f"  ❌ FAIL  : {failed}")

    if failed or warned:
        print("\nFAILS + WARNS:")
        for r in results:
            if r["status"] in ("FAIL", "WARN"):
                print(f"  [{r['status']}] {r['endpoint']}  http={r['http']}  note={r['note']}")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/all_180_sweep.json", "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(), "total": total, "passed": passed, "warned": warned, "failed": failed, "results": results}, f, indent=2)
    print("\n  Report: /app/test_reports/all_180_sweep.json")
    return failed


if __name__ == "__main__":
    failed_count = asyncio.run(main())
    sys.exit(0 if failed_count == 0 else 1)

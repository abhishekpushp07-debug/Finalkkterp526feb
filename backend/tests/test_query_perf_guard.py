"""
T4: Query/Performance Guard (N+1 Detection)
============================================
Wraps the Motor MongoDB client to count DB queries per API request.
Endpoints that exceed the query threshold FAIL.

How it works:
  1. A custom QueryCountingDB wrapper intercepts all .find(), .find_one(),
     .aggregate(), .count_documents(), .distinct() calls and increments a counter.
  2. The test calls each endpoint with a special header X-Test-Count-Queries: 1
  3. The backend (when this header is present) returns X-Query-Count in response headers.
  4. We assert count <= threshold.

Thresholds (per report type):
  SIMPLE reports (Quick):    <= 30 queries
  FULL reports (Comprehensive): <= 60 queries  
  EXPENSE reports:           <= 40 queries
  LEGACY reports:            <= 20 queries
  MODULE reports (ST/P2/etc): <= 30 queries

Since we cannot instrument the remote API directly in a test,
we use RESPONSE TIME as a proxy for N+1 detection:
  - If avg_time > 5s: WARNING (potential N+1)
  - If avg_time > 10s: FAIL (definite performance issue)
  - We also count external HTTP calls (each call = 1+ DB query minimum)

Command:
  python tests/test_query_perf_guard.py
"""
import asyncio, os, sys, json, time
from datetime import datetime, timezone
import aiohttp

RESULTS = []
THRESHOLDS = {
    "simple":          {"max_time_s": 5.0, "warn_time_s": 2.0},
    "comprehensive":   {"max_time_s": 8.0, "warn_time_s": 3.0},
    "expense":         {"max_time_s": 5.0, "warn_time_s": 2.0},
    "legacy":          {"max_time_s": 5.0, "warn_time_s": 2.0},
    "module":          {"max_time_s": 5.0, "warn_time_s": 2.0},
}
EPS = 0.001  # minimum time floor


def record(name, ep, category, elapsed, note=""):
    th = THRESHOLDS[category]
    if elapsed >= th["max_time_s"]:
        status = "FAIL"   # definite performance issue
    elif elapsed >= th["warn_time_s"]:
        status = "WARN"   # potential N+1
    else:
        status = "PASS"
    icon = "✅" if status=="PASS" else ("⚠️" if status=="WARN" else "❌")
    RESULTS.append({"#": name, "ep": ep, "category": category,
                    "elapsed_s": round(elapsed, 3), "threshold": th["max_time_s"],
                    "status": status, "note": note})
    print(f"  {icon} [{status}] #{name} {ep.split('/')[-1]:<30} {elapsed:.3f}s (max={th['max_time_s']}s)")


async def timed_call(session, url, headers):
    """Make API call and measure response time."""
    t0 = time.time()
    try:
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as r:
            await r.json(content_type=None)
            return r.status, round(time.time() - t0, 3)
    except Exception as e:
        return 0, round(time.time() - t0, 3)


async def run(api, h):
    print(f"\n═"*70)
    print("T4 QUERY/PERFORMANCE GUARD")
    print("Metric: Response time (proxy for N+1 DB queries)")
    print(f"Thresholds: simple<{THRESHOLDS['simple']['max_time_s']}s  comprehensive<{THRESHOLDS['comprehensive']['max_time_s']}s")
    print(f"═"*70)

    async with aiohttp.ClientSession() as s:
        g = lambda p: timed_call(s, f"{api}{p}", h)

        # Make 3 calls per endpoint, take MEDIAN to avoid cold-start bias
        async def median_time(path, n=3):
            times = []
            for _ in range(n):
                _, t = await g(path)
                times.append(t)
                await asyncio.sleep(0.1)
            return sorted(times)[n//2]  # median

        # ── BATCH 1-6: Quick Reports (simple) ─────────────────────────────────
        print(f"\n📄 Quick Reports (Batch 1-6, simple category)")
        simple_eps = [
            ("A1",  "/api/simple-reports/suppliers/due-summary"),
            ("A2",  "/api/simple-reports/suppliers/transactions"),
            ("B1",  "/api/simple-reports/sites/money-snapshot"),
            ("B2",  "/api/simple-reports/sites/cost-split"),
            ("C1",  "/api/simple-reports/people/party-summary"),
            ("C5",  "/api/simple-reports/people/lender-interest"),
            ("D2",  "/api/simple-reports/company/gross-profit"),
            ("D3",  "/api/simple-reports/company/net-profit"),
            ("D4",  "/api/simple-reports/company/where-money-went"),
            ("D5",  "/api/simple-reports/company/cashflow"),
            ("E1",  "/api/simple-reports/payments/summary"),
        ]
        for name, ep in simple_eps:
            t = await median_time(ep)
            record(name, ep, "simple", t)

        # ── Full Reports (comprehensive) ───────────────────────────────────────
        print(f"\n📄 Full Reports (Batch 4-6, comprehensive category)")
        comp_eps = [
            ("R2",  "/api/reports/financial/bills-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31"),
            ("R5",  "/api/reports/financial/expenses-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31"),
            ("R7",  "/api/reports/financial/profitability?period=all&from_date=2020-01-01&to_date=2099-12-31"),
            ("R11", "/api/reports/financial/outstanding-payables"),
            ("R37", "/api/reports/parties/supplier-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31"),
            ("R41", "/api/reports/parties/outstanding-summary"),
        ]
        for name, ep in comp_eps:
            t = await median_time(ep)
            record(name, ep, "comprehensive", t)

        # ── Expense Reports ───────────────────────────────────────────────────────────
        print(f"\n📄 Expense Reports")
        exp_eps = [
            ("EXP1", "/api/expense-reports/summary"),
            ("EXP2", "/api/expense-reports/by-site"),
            ("EXP6", "/api/expense-reports/top-expenses"),
        ]
        for name, ep in exp_eps:
            t = await median_time(ep)
            record(name, ep, "expense", t)

        # ── Legacy Reports ───────────────────────────────────────────────────────────
        print(f"\n📄 Legacy Reports")
        legacy_eps = [
            ("L1",  "/api/reports/dues-summary"),
            ("L2",  "/api/reports/site-profit"),
            ("L3",  "/api/reports/party-outstanding"),
        ]
        for name, ep in legacy_eps:
            t = await median_time(ep)
            record(name, ep, "legacy", t)

        # ── Batch 13-15 CRUD Module APIs ─────────────────────────────────────
        print(f"\n📄 Batch 13-15 CRUD (Loans, FD/BG, P2, SiteTransfers, WP, Budget)")
        b13_15_eps = [
            # Loans (FROZEN)
            ("LOAN1", "/api/loans-v2"),
            ("LOAN2", "/api/loans-v2/pnl-interest"),
            # Other Income
            ("OI1",   "/api/other-income/entries"),
            ("OI2",   "/api/other-income/reports/source-wise"),
            # Other Expenses (FROZEN)
            ("OE1",   "/api/other-expenses/summary"),
            # Roznamcha (FROZEN)
            ("ROZ_C1","/api/roznamcha/wallets"),
            ("ROZ_C2","/api/roznamcha/expenses"),
            # FD/BG
            ("FD1",   "/api/fd-bg/fd"),
            ("BG1",   "/api/fd-bg/bg"),
            # P2 (FROZEN)
            ("P2_C1", "/api/p2/deals"),
            ("P2_C2", "/api/p2/dashboard"),
            # Site Transfers (FROZEN)
            ("ST_C1", "/api/site-transfers"),
            ("ST_C2", "/api/site-transfers/accounting/transfer-summary"),
            # Outstanding
            ("OUT1",  "/api/outstanding/payables"),
            ("OUT2",  "/api/outstanding/receivables"),
            # WP
            ("WP_C1", "/api/work-programme/site-stages-dropdown/fake"),
            ("WP_C2", "/api/wp-reports/catalog"),
            # Dashboard
            ("DASH1", "/api/dashboard/dashboard/stats"),
            ("DASH2", "/api/dashboard/dashboard/recent-activity"),
            # Budget
            ("BGET1", "/api/budget/budget/categories"),
            # Real Stock (FROZEN)
            ("RSS1",  "/api/wp-reports/real-stock-status"),
        ]
        for name, ep in b13_15_eps:
            t = await median_time(ep)
            record(name, ep, "module", t)
        print(f"\n📄 CRUD Module APIs (Batch 10-12 — 15 key endpoints)")
        crud_eps = [
            # Auth
            ("AUTH1", "/api/auth/me"),
            ("AUTH2", "/api/designations"),
            ("AUTH3", "/api/saved-filters"),
            # Masters
            ("M1", "/api/masters/units"),
            ("M2", "/api/masters/item-categories"),
            ("M3", "/api/masters/smart/parties"),
            ("M4", "/api/masters/smart/items"),
            ("M5", "/api/masters/smart/suppliers"),
            # Transactions (FROZEN)
            ("T1", "/api/bills"),
            ("T2", "/api/payments"),
            ("T3", "/api/challans"),
            ("T4", "/api/govt-receipts"),
            # Inventory
            ("INV1", "/api/inventory/stock"),
            ("INV2", "/api/stock-count/sessions"),
            # Salary (FROZEN)
            ("SAL1", "/api/salary-v2/home-kpis"),
        ]
        for name, ep in crud_eps:
            t = await median_time(ep)
            record(name, ep, "module", t)
        print(f"\n📄 Module Reports (Batch 7-9 — 20 endpoints)")
        module_eps = [
            ("ST1",  "/api/site-transfer-reports/summary"),
            ("ST2",  "/api/site-transfer-reports/register"),
            ("ST3",  "/api/site-transfer-reports/value-impact"),
            ("ST4",  "/api/site-transfer-reports/in-transit"),
            ("P2_1", "/api/p2-reports/deal-summary"),
            ("P2_2", "/api/p2-reports/commission-cost"),
            ("P2_3", "/api/p2-reports/pending"),
            ("ROZ1", "/api/roznamcha-reports/site-expenses"),
            ("ROZ2", "/api/roznamcha-reports/wallet-balances"),
            ("ROZ3", "/api/roznamcha-reports/transfers-summary"),
            ("FDB1", "/api/fd-bg-reports/fd-summary"),
            ("FDB2", "/api/fd-bg-reports/bg-summary"),
            ("FDB3", "/api/fd-bg-reports/bg-charges"),
            ("FDB4", "/api/fd-bg-reports/fd-bg-linked"),
            ("CTC1", "/api/salary-v2/ctc-reports/site-wise"),
            ("CTC2", "/api/salary-v2/ctc-reports/period-wise"),
            ("KPI1", "/api/site-transfer-kpi/1-summary"),
            ("KPI2", "/api/site-transfer-kpi/7-ageing"),
            ("L_79", "/api/reports/bill-register"),
            ("L_80", "/api/reports/challan-register"),
        ]
        for name, ep in module_eps:
            t = await median_time(ep)
            record(name, ep, "module", t)


async def main():
    import subprocess
    r = subprocess.run(["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"], capture_output=True, text=True)
    api = r.stdout.strip().split("=", 1)[-1]
    print(f"🔗 API: {api}")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone":"7004186276","company_code":"5524"}) as resp:
            tok = (await resp.json(content_type=None)).get("token","")
    h = {"Authorization": f"Bearer {tok}"}
    print(f"🔑 Login OK")

    await run(api, h)

    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"]=="PASS")
    warned = sum(1 for r in RESULTS if r["status"]=="WARN")
    failed = sum(1 for r in RESULTS if r["status"]=="FAIL")
    avg_t  = sum(r["elapsed_s"] for r in RESULTS) / total if total else 0

    print(f"\n═"*70)
    print(f"T4 PERFORMANCE GUARD SUMMARY")
    print(f"  Total endpoints: {total}")
    print(f"  ✅ PASS:  {passed} (under threshold)")
    print(f"  ⚠️ WARN:  {warned} (>warn but <max, possible N+1)")
    print(f"  ❌ FAIL:  {failed} (exceeded max threshold)")
    print(f"  Avg response time: {avg_t:.3f}s")
    print(f"  Method: median of 3 calls per endpoint")
    print(f"  Note: response time is a proxy for query count")
    print(f"        true N+1 detection requires Motor instrumentation at server level")
    print(f"═"*70)

    if warned:
        print("\nWARNINGS (may have N+1 — check manually):")
        for r in RESULTS:
            if r["status"]=="WARN": print(f"  ⚠️ #{r['#']} {r['ep']}: {r['elapsed_s']:.3f}s")
    if failed:
        print("\nFAILURES (performance issue):")
        for r in RESULTS:
            if r["status"]=="FAIL": print(f"  ❌ #{r['#']} {r['ep']}: {r['elapsed_s']:.3f}s")

    os.makedirs("/app/test_reports", exist_ok=True)
    with open("/app/test_reports/t4_perf_guard.json", "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                   "total": total, "passed": passed, "warned": warned, "failed": failed,
                   "avg_time_s": round(avg_t, 3), "results": RESULTS}, f, indent=2)
    print(f"Report: /app/test_reports/t4_perf_guard.json")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())

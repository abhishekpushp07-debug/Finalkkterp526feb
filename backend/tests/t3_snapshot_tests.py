"""
T3: Snapshot Tests
==================
Captures canonical KPI values from live API as golden baseline.
Future runs compare against stored snapshots — diff > tolerance = FAIL (regression).

Two modes:
  --capture : Call API, store results as snapshot files
  --verify  : Call API, compare against stored snapshots

Command (capture golden baseline):
  python tests/t3_snapshot_tests.py --capture

Command (verify no regressions):
  python tests/t3_snapshot_tests.py --verify

Snapshot files stored in: tests/snapshots/
"""
import asyncio, os, sys, json, time, argparse
from datetime import datetime, timezone
import aiohttp

API_PHONE = "7004186276"
API_CODE  = "5524"
SNAPSHOT_DIR = os.path.join(os.path.dirname(__file__), "snapshots")
TOL = 2.0   # Rs 2 tolerance
REPORT_CARD = []


def nav(d, *keys):
    for k in keys:
        if isinstance(d, dict): d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int): d = d[k] if len(d) > k else None
        else: return None
    return d


def snap_path(name):
    return os.path.join(SNAPSHOT_DIR, f"{name}.json")


def compare(name, current, stored, path_desc):
    """Compare current vs stored value. Record PASS/FAIL."""
    if stored is None:
        print(f"  ⚠️  [{name}] {path_desc} — no stored value to compare")
        return True
    if current is None:
        print(f"  ❌  [{name}] {path_desc} — current is None (endpoint changed?)")
        REPORT_CARD.append({"test": name, "field": path_desc, "status": "FAIL",
                            "stored": stored, "current": None, "diff": None})
        return False
    diff = abs(float(current) - float(stored))
    ok   = diff <= TOL
    REPORT_CARD.append({"test": name, "field": path_desc, "status": "PASS" if ok else "FAIL",
                        "stored": stored, "current": current, "diff": round(diff, 2)})
    if ok:
        print(f"  ✅  [{name}] {path_desc} = {current}  (stored={stored} diff={diff:.2f}) ✓")
    else:
        print(f"  ❌  [{name}] {path_desc} REGRESSION: current={current} stored={stored} diff={diff:.2f}")
    return ok


async def capture_snapshots(api, h):
    """Capture current API values as golden snapshots."""
    snapshots = {}
    print("\n═"*60)
    print("T3 CAPTURING GOLDEN SNAPSHOTS")
    print("═"*60)
    print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
    print(f"Company: 5524 (Mkt)")
    print()

    async with aiohttp.ClientSession() as s:
        async def g(path):
            try:
                async with s.get(f"{api}{path}", headers=h,
                                  timeout=aiohttp.ClientTimeout(total=15)) as r:
                    return r.status, await r.json(content_type=None)
            except Exception as e:
                return 0, {"error": str(e)}

        # ── KPI Snapshot: D3 Net Profit (THE GOLD STANDARD) ────────────────────
        _, d = await g("/api/simple-reports/company/net-profit")
        snapshots["d3_net_profit"] = {
            "endpoint": "/api/simple-reports/company/net-profit",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "gross_profit": nav(d, "tiles", "gross_profit"),
                "overhead":     nav(d, "tiles", "overhead"),
                "interest":     nav(d, "tiles", "interest"),
                "net_profit":   nav(d, "tiles", "net_profit"),
            }
        }
        print(f"  Captured D3: net_profit={nav(d, 'tiles', 'net_profit')}")

        # ── KPI Snapshot: Bills Analysis (R2 all-time) ──────────────────────
        _, d = await g("/api/reports/financial/bills-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31")
        snapshots["r2_bills_analysis"] = {
            "endpoint": "/api/reports/financial/bills-analysis (all-time)",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "external_bills_total": nav(d, "sections", "summary", "external_bills_total"),
                "internal_transfers":   nav(d, "sections", "summary", "internal_transfers"),
            }
        }
        print(f"  Captured R2: external={nav(d,'sections','summary','external_bills_total')}")

        # ── KPI Snapshot: Outstanding Payables (R11) ──────────────────────
        _, d = await g("/api/reports/financial/outstanding-payables")
        snapshots["r11_outstanding"] = {
            "endpoint": "/api/reports/financial/outstanding-payables",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "total_outstanding": nav(d, "sections", "summary", "total_outstanding"),
            }
        }
        print(f"  Captured R11: outstanding={nav(d,'sections','summary','total_outstanding')}")

        # ── KPI Snapshot: Outstanding Summary (R41) ──────────────────────
        _, d = await g("/api/reports/parties/outstanding-summary")
        snapshots["r41_outstanding_summary"] = {
            "endpoint": "/api/reports/parties/outstanding-summary",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "total_payable":    nav(d, "sections", "summary", "total_payable"),
                "total_receivable": nav(d, "sections", "summary", "total_receivable"),
            }
        }
        print(f"  Captured R41: payable={nav(d,'sections','summary','total_payable')}")

        # ── KPI Snapshot: Expense Summary ──────────────────────────────
        _, d = await g("/api/expense-reports/summary")
        snapshots["expense_summary"] = {
            "endpoint": "/api/expense-reports/summary",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "supplier_bills_accrual":      nav(d, "summary", "supplier_bills_accrual"),
                "non_supplier_payments_cash":  nav(d, "summary", "non_supplier_payments_cash"),
                "total_expense":               nav(d, "summary", "total_expense"),
            }
        }
        print(f"  Captured Expense/summary: bills={nav(d,'summary','supplier_bills_accrual')}")

        # ── KPI Snapshot: Dues Summary (Legacy) ───────────────────────
        _, d = await g("/api/reports/dues-summary")
        snapshots["legacy_dues_summary"] = {
            "endpoint": "/api/reports/dues-summary",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "total_billed":      d.get("total_billed"),
                "total_outstanding": d.get("total_outstanding"),
            }
        }
        print(f"  Captured Legacy/dues: billed={d.get('total_billed')}")

        # ── KPI Snapshot: C5 Lender Interest ────────────────────────────
        _, d = await g("/api/simple-reports/people/lender-interest")
        snapshots["c5_lender_interest"] = {
            "endpoint": "/api/simple-reports/people/lender-interest",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "total_interest_due": nav(d, "tiles", "total_interest_due"),
                "total_principal":    nav(d, "tiles", "total_principal"),
            }
        }
        print(f"  Captured C5: interest={nav(d,'tiles','total_interest_due')}")

        # ── KPI Snapshot: Payment Summary ──────────────────────────────
        _, d = await g("/api/simple-reports/payments/summary")
        snapshots["e1_payment_summary"] = {
            "endpoint": "/api/simple-reports/payments/summary",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "total_paid":  nav(d, "tiles", "total_paid"),
                "bank_paid":   nav(d, "tiles", "bank_paid"),
                "cash_paid":   nav(d, "tiles", "cash_paid"),
            }
        }
        print(f"  Captured E1: total_paid={nav(d,'tiles','total_paid')}")

        # ── KPI Snapshot: Site Profit Legacy ────────────────────────────
        _, d = await g("/api/reports/site-profit")
        snapshots["legacy_site_profit"] = {
            "endpoint": "/api/reports/site-profit",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "values": {
                "total_profit":   d.get("total_profit"),
                "total_receipts": d.get("total_receipts"),
            }
        }
        print(f"  Captured Legacy/site-profit: profit={d.get('total_profit')}")

    # Save each snapshot
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    for name, data in snapshots.items():
        with open(snap_path(name), "w") as f:
            json.dump(data, f, indent=2)
    print(f"\n✅ Captured {len(snapshots)} snapshots to {SNAPSHOT_DIR}/")
    for name in snapshots:
        print(f"   {name}.json")
    return snapshots


async def verify_snapshots(api, h):
    """Compare current API values against stored snapshots."""
    print("\n═"*60)
    print("T3 VERIFYING SNAPSHOTS (regression detection)")
    print("═"*60)

    snapshot_files = [f[:-5] for f in os.listdir(SNAPSHOT_DIR) if f.endswith(".json")]
    if not snapshot_files:
        print("❌ No snapshots found! Run with --capture first.")
        return False

    print(f"Found {len(snapshot_files)} snapshot files")

    async with aiohttp.ClientSession() as s:
        async def g(path):
            try:
                async with s.get(f"{api}{path}", headers=h,
                                  timeout=aiohttp.ClientTimeout(total=15)) as r:
                    return r.status, await r.json(content_type=None)
            except Exception as e:
                return 0, {"error": str(e)}

        # For each snapshot, call endpoint and compare
        snap_map = {
            "d3_net_profit": ("/api/simple-reports/company/net-profit",
                              {"gross_profit": ("tiles","gross_profit"),
                               "net_profit":   ("tiles","net_profit"),
                               "overhead":     ("tiles","overhead"),
                               "interest":     ("tiles","interest")}),
            "r2_bills_analysis": ("/api/reports/financial/bills-analysis?period=all&from_date=2020-01-01&to_date=2099-12-31",
                                   {"external_bills_total": ("sections","summary","external_bills_total"),
                                    "internal_transfers":   ("sections","summary","internal_transfers")}),
            "r11_outstanding": ("/api/reports/financial/outstanding-payables",
                                {"total_outstanding": ("sections","summary","total_outstanding")}),
            "r41_outstanding_summary": ("/api/reports/parties/outstanding-summary",
                                        {"total_payable": ("sections","summary","total_payable")}),
            "expense_summary": ("/api/expense-reports/summary",
                                {"supplier_bills_accrual": ("summary","supplier_bills_accrual"),
                                 "total_expense":          ("summary","total_expense")}),
            "legacy_dues_summary": ("/api/reports/dues-summary",
                                    {"total_billed": ("total_billed",),
                                     "total_outstanding": ("total_outstanding",)}),
            "c5_lender_interest": ("/api/simple-reports/people/lender-interest",
                                   {"total_interest_due": ("tiles","total_interest_due"),
                                    "total_principal":    ("tiles","total_principal")}),
            "e1_payment_summary": ("/api/simple-reports/payments/summary",
                                   {"total_paid": ("tiles","total_paid")}),
            "legacy_site_profit": ("/api/reports/site-profit",
                                   {"total_profit":   ("total_profit",),
                                    "total_receipts": ("total_receipts",)}),
            # Batch 7-9 specific snapshots
            "roz_site_expenses": ("/api/roznamcha-reports/site-expenses",
                                  {"total_spent": ("tiles", "total_spent")}),
            "legacy_bill_register": ("/api/reports/bill-register",
                                     {"total": ("total",)}),
            "legacy_party_outstanding": ("/api/reports/party-outstanding",
                                         {"total_payable":    ("total_payable",),
                                          "total_receivable": ("total_receivable",)}),
            # Batch 10-12: CRUD module record counts (regression detection)
            "parties_count":       ("/api/parties",         {"count": None}),
            "sites_count":         ("/api/sites",           {"count": None}),
            "bills_count":         ("/api/bills",           {"count": None}),
            "payments_count":      ("/api/payments",        {"count": None}),
            "salary_slips_count":  ("/api/salary-v2/slips", {"count": None}),
        }

        all_ok = True
        for snap_name, (endpoint, fields) in snap_map.items():
            sp = snap_path(snap_name)
            if not os.path.exists(sp):
                print(f"  ⚠️  {snap_name}: snapshot file missing")
                continue

            with open(sp) as f:
                stored = json.load(f)
            stored_vals = stored.get("values", {})

            _, d = await g(endpoint)
            print(f"\n  📍 {snap_name} ({endpoint.split('?')[0].split('/')[-1]})")

            for field_name, keys in fields.items():
                # Handle count-based snapshots (None keys = count list items)
                if keys is None:
                    # Count items in response
                    if isinstance(d, list):
                        current = len(d)
                    else:
                        current = len(d.get(list(d.keys())[0], [])) if d else 0
                elif len(keys) == 1:
                    current = d.get(keys[0])
                else:
                    current = d
                    for k in keys: current = current.get(k) if isinstance(current, dict) else None

                stored_val = stored_vals.get(field_name)
                ok = compare(snap_name, current, stored_val, field_name)
                if not ok: all_ok = False

    return all_ok


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture", action="store_true", help="Capture golden snapshots")
    parser.add_argument("--verify",  action="store_true", help="Verify against snapshots")
    args = parser.parse_args()

    if not args.capture and not args.verify:
        print("Usage: python tests/t3_snapshot_tests.py --capture | --verify")
        sys.exit(1)

    import subprocess
    r = subprocess.run(["grep", "REACT_APP_BACKEND_URL", "/app/frontend/.env"], capture_output=True, text=True)
    api = r.stdout.strip().split("=", 1)[-1]
    print(f"🔗 API: {api}")

    async with aiohttp.ClientSession() as s:
        async with s.post(f"{api}/api/auth/login", json={"phone": API_PHONE, "company_code": API_CODE}) as resp:
            tok = (await resp.json(content_type=None)).get("token", "")
    h = {"Authorization": f"Bearer {tok}"}
    print(f"🔑 Login OK")

    if args.capture:
        await capture_snapshots(api, h)
        print("\n✅ Snapshot capture complete.")
        sys.exit(0)

    if args.verify:
        ok = await verify_snapshots(api, h)
        total = len(REPORT_CARD)
        passed = sum(1 for r in REPORT_CARD if r["status"]=="PASS")
        failed = sum(1 for r in REPORT_CARD if r["status"]=="FAIL")
        print(f"\n═"*60)
        print(f"T3 SNAPSHOT VERIFICATION: {total} checks | ✅ PASS={passed} | ❌ FAIL={failed}")
        if failed:
            print("\nREGRESSIONS DETECTED:")
            for r in REPORT_CARD:
                if r["status"]=="FAIL":
                    print(f"  ❌ {r['test']}.{r['field']}: stored={r['stored']} current={r['current']} diff={r['diff']}")
        os.makedirs("/app/test_reports", exist_ok=True)
        with open("/app/test_reports/t3_snapshot_results.json", "w") as f:
            json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                       "total": total, "passed": passed, "failed": failed,
                       "results": REPORT_CARD}, f, indent=2)
        print(f"Report: /app/test_reports/t3_snapshot_results.json")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    asyncio.run(main())

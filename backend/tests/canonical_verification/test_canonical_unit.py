"""
T1: Canonical Unit Tests — Standalone Runner
==============================================
Runs as a standalone script (not pytest) to avoid Motor event loop issues.
Seeds synthetic data into isolated test DB, runs canonical functions,
asserts exact values against fixture expectations.

Command:
  MONGO_URL=mongodb://localhost:27017 DB_NAME=test_database \
    python tests/canonical_verification/test_canonical_unit.py

Output format per test:
  PASS | FAIL | SKIP  + details
"""
import asyncio, json, os, sys, traceback

sys.path.insert(0, "/app/backend")

from motor.motor_asyncio import AsyncIOMotorClient

# ── Fixture ──
FIX_PATH = os.path.join(os.path.dirname(__file__), "../fixtures/synthetic_company.json")
with open(FIX_PATH) as f:
    FIX = json.load(f)

CID  = FIX["company"]["id"]
EXP  = FIX["_expected_summary"]

TEST_DB_NAME = "site_pe_canonical_test"
mongo_url    = os.environ.get("MONGO_URL", "mongodb://localhost:27017")

RESULTS = []


def record(name, passed, note=""):
    icon = "✅" if passed else "❌"
    status = "PASS" if passed else "FAIL"
    RESULTS.append({"name": name, "status": status, "note": note})
    if passed:
        print(f"  {icon} [PASS] {name}")
    else:
        print(f"  {icon} [FAIL] {name}")
        if note:
            print(f"         {note}")


# ──────────────────────────────────────────────────────────────────
async def run_all_tests():
    # Create fresh Motor client inside the event loop
    client = AsyncIOMotorClient(mongo_url)
    testdb = client[TEST_DB_NAME]

    # Monkey-patch oracle to use testdb
    import report_logic_canonical.oracle as oracle_mod
    oracle_mod.db = testdb
    import report_logic_canonical as oracle

    # ── Seed data ────────────────────────────────────────────────────────────
    print(f"\nSeeding synthetic data into '{TEST_DB_NAME}'...")
    SEED = [
        ("companies",          [FIX["company"]]),
        ("sites",              FIX["sites"]),
        ("parties",            FIX["parties"]),
        ("bills",              FIX["bills"]),
        ("payments",           FIX["payments"]),
        ("govt_receipts",      FIX["govt_receipts"]),
        ("expenses",           FIX["expenses"]),
        ("salary_payments",    FIX["salary_payments"]),
        ("loans_v2",           FIX["loans_v2"]),
        ("bg_expenses",        FIX["bg_expenses"]),
        ("roznamcha_expenses", FIX["roznamcha_expenses"]),
        ("p2_deals",           FIX["p2_deals"]),
        ("other_income",       FIX["other_income"]),
    ]
    # Step 1: delete everything by company_id (loan_schedule_v2 excluded)
    for coll_name, docs in SEED:
        await testdb[coll_name].delete_many({"company_id": CID})
    # Step 2: loan_schedule_v2 has no company_id — clean up by loan_id BEFORE inserting
    loan_ids = [l["id"] for l in FIX["loans_v2"]]
    await testdb.loan_schedule_v2.delete_many({"loan_id": {"$in": loan_ids}})
    # Step 3: insert all seed data
    for coll_name, docs in SEED:
        if docs:
            await testdb[coll_name].insert_many([{**d} for d in docs], ordered=False)
    # Step 4: insert loan_schedule_v2 (after cleanup above)
    if FIX["loan_schedule_v2"]:
        await testdb.loan_schedule_v2.insert_many([{**d} for d in FIX["loan_schedule_v2"]], ordered=False)
    print(f"  Seeded {sum(len(d) for _,d in SEED)} documents across {len(SEED)} collections.\n")

    # ── Run tests ────────────────────────────────────────────────────────────
    print("═" * 60)
    print("T1: CANONICAL UNIT TESTS (Synthetic Fixtures)")
    print("═" * 60)

    # T1.1: Net Receipts
    val, defn = await oracle.canonical_net_receipts(CID)
    record("T1.1 canonical_net_receipts = SUM(govt_receipts.net_amount)",
           val == EXP["net_receipts"] and defn["collection"] == "govt_receipts" and defn["count"] == 2,
           f"got={val}, expected={EXP['net_receipts']}")

    # T1.2: Other Income
    val, defn = await oracle.canonical_other_income(CID)
    record("T1.2 canonical_other_income", val == EXP["other_income"], f"got={val}")

    # T1.3: Total Revenue
    val, defn = await oracle.canonical_total_revenue(CID)
    record("T1.3 canonical_total_revenue = net_receipts + other_income",
           val == EXP["total_revenue"] and abs(defn["net_receipts"] + defn["other_income"] - val) < 0.01,
           f"got={val}, expected={EXP['total_revenue']}")

    # T1.4: Bills exclude site_transfer_bill
    val, defn = await oracle.canonical_bills(CID)
    xfer_check = FIX["_expected_bills"]["transfer_total"]
    record("T1.4 canonical_bills EXCLUDES site_transfer_bill, uses grand_total",
           val == EXP["bills_external"] and "site_transfer_bill" in defn["exclusions"] and "grand_total" in defn["amount_field"],
           f"got={val}, expected={EXP['bills_external']}. If got {val+xfer_check} then transfer NOT excluded!")

    # T1.5: Transfer bills
    xfer, defn = await oracle.canonical_transfer_bills(CID)
    record("T1.5 canonical_transfer_bills = only site_transfer_bill",
           xfer == EXP["bills_transfers"],
           f"got={xfer}, expected={EXP['bills_transfers']}")

    # T1.6: Reconciliation: ext + xfer = all bills
    ext, _ = await oracle.canonical_bills(CID)
    all_bills_raw = await testdb.bills.find({"company_id": CID}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(1000)
    all_gt = sum(b.get("grand_total", b.get("total_amount", 0)) for b in all_bills_raw)
    record("T1.6 RECONCILE: ext_bills + transfer_bills == ALL bills grand_total",
           abs(ext + xfer - all_gt) < 0.01,
           f"ext({ext}) + xfer({xfer}) = {ext+xfer}, all_gt={all_gt}")

    # T1.7: Payments
    total, _ = await oracle.canonical_payments(CID)
    sup,   _ = await oracle.canonical_payments(CID, party_type_filter="supplier")
    nsup,  _ = await oracle.canonical_payments(CID, party_type_filter="non_supplier")
    record("T1.7 canonical_payments total", total == EXP["payments_total"], f"got={total}")
    record("T1.8 canonical_payments supplier", sup == EXP["payments_supplier"], f"got={sup}")
    record("T1.9 canonical_payments non_supplier", nsup == EXP["payments_nonsup"], f"got={nsup}")
    record("T1.10 RECONCILE: supplier + non_supplier == total",
           abs(sup + nsup - total) < 0.01, f"sup({sup}) + nsup({nsup}) = {sup+nsup}, total={total}")

    # T1.11: Daily Kharch (CRITICAL: excludes salary)
    dk, defn = await oracle.canonical_daily_kharch(CID)
    salary_trap = sum(e["amount"] for e in FIX["expenses"] if e.get("expense_type") == "salary")
    record("T1.11 canonical_daily_kharch EXCLUDES expense_type='salary' (trap=999999)",
           dk == EXP["daily_kharch"] and dk != salary_trap and "expense_type=salary" in str(defn["exclusions"]),
           f"got={dk}, expected={EXP['daily_kharch']}. trap_value={salary_trap}. If got>=999999 -> BROKEN!")

    # T1.12: Salary (CRITICAL: must use salary_payments, not expenses)
    sal, defn = await oracle.canonical_salary(CID)
    record("T1.12 canonical_salary uses salary_payments (NOT expenses)",
           sal == EXP["salary"] and defn["collection"] == "salary_payments" and defn["wrong_source_banned"] is not None,
           f"got={sal}, expected={EXP['salary']}")

    # T1.13: Salary trap check
    record("T1.13 canonical_salary != salary_trap from expenses (999999)",
           sal != salary_trap,
           f"CRITICAL: Salary read from expenses! got={sal}, trap={salary_trap}")

    # T1.14: Interest (CRITICAL: must use loan_schedule_v2)
    interest, defn = await oracle.canonical_interest(CID)
    record("T1.14 canonical_interest uses loan_schedule_v2 (NOT interest_entries)",
           interest == EXP["interest"] and "loan_schedule_v2" in defn["collections"] and "interest_entries" in defn["wrong_source_banned"],
           f"got={interest}, expected={EXP['interest']}")

    # T1.15: BG Charges
    bg, _ = await oracle.canonical_bg_charges(CID)
    record("T1.15 canonical_bg_charges = SUM(bg_expenses.amount)", bg == EXP["bg_charges"], f"got={bg}")

    # T1.16: Roznamcha
    roz, _ = await oracle.canonical_roznamcha(CID)
    record("T1.16 canonical_roznamcha = SUM(roznamcha_expenses.amount)", roz == EXP["roznamcha"], f"got={roz}")

    # T1.17: P2 Commission
    p2, _ = await oracle.canonical_p2_commission(CID)
    record("T1.17 canonical_p2_commission = SUM(p2_deals.commission_amount)", p2 == EXP["p2_commission"], f"got={p2}")

    # T1.18: Overhead reconciliation
    overhead, defn = await oracle.canonical_overhead(CID)
    bd = defn["breakdown"]
    bd_sum = round(bd["dk"] + bd["salary"] + bd["roznamcha"] + bd["p2_commission"] + bd["bg_charges"], 2)
    record("T1.18 canonical_overhead total == breakdown sum (dk+sal+roz+p2+bg)",
           overhead == EXP["overhead"] and abs(overhead - bd_sum) < 0.01,
           f"total={overhead}, bd_sum={bd_sum}, expected={EXP['overhead']}")

    # T1.19: Gross Profit
    gp, _ = await oracle.canonical_gross_profit(CID)
    expected_gp = -615000.0  # net_rev(3255000) - bills(3332000) - nsup(250000) - overhead(288000)
    record("T1.19 canonical_gross_profit = net_receipts - bills - nsup - overhead",
           gp == expected_gp,
           f"got={gp}, expected={expected_gp}")

    # T1.20: Net Profit
    np_, _ = await oracle.canonical_net_profit(CID)
    expected_np = -625000.0  # total_rev(3305000) - bills(3332000) - nsup(250000) - overhead(288000) - interest(60000)
    record("T1.20 canonical_net_profit = total_revenue - bills - nsup - overhead - interest",
           np_ == expected_np,
           f"got={np_}, expected={expected_np}")

    # T1.21: Design invariant: net_profit == gross_profit + other_income - interest
    oi_val, _ = await oracle.canonical_other_income(CID)
    inv = round(gp + oi_val - interest, 2)
    record("T1.21 DESIGN INVARIANT: net_profit == gross_profit + other_income - interest",
           abs(np_ - inv) < 0.01,
           f"np_({np_}) vs gp({gp}) + oi({oi_val}) - int({interest}) = {inv}")

    # T1.22: Party outstanding
    outstanding, defn = await oracle.canonical_party_outstanding(CID)
    expected_out = 2282000.0  # sup1(1724000)+sup2(308000)+lab1(50000)+sub1(200000)
    record("T1.22 canonical_party_outstanding uses grand_total + OB, excl site_transfer_bill",
           outstanding == expected_out and "site_transfer_bill" in defn["exclusions"] and "opening_balance" in defn["includes"],
           f"got={outstanding}, expected={expected_out}")

    # T1.23: Full snapshot reconciliation
    snap = await oracle.canonical_snapshot(CID)
    v = snap["values"]
    np_from_snap = round(v["total_revenue"] - v["bills_external"] - v["payments_nonsup"] - v["overhead"] - v["interest"], 2)
    rev_ok = abs(v["net_receipts"] + v["other_income"] - v["total_revenue"]) < 0.01
    pmt_ok = abs(v["payments_supplier"] + v["payments_nonsup"] - v["payments_total"]) < 0.01
    np_ok  = abs(v["net_profit"] - np_from_snap) < 0.01
    record("T1.23 FULL SNAPSHOT: all internal reconciliations pass",
           rev_ok and pmt_ok and np_ok,
           f"rev_ok={rev_ok} pmt_ok={pmt_ok} np_ok={np_ok}")

    # T1.24: Site filter — site-A has b1(1180000) + b2(944000) + b4(300000) = 2424000
    siteA, _ = await oracle.canonical_bills(CID, site_ids=["site-A"])
    # site-A bills: b1(supplier,2025-05) + b2(supplier,2025-06) + b4(labour,2025-05) = 2424000
    record("T1.24 Site filter: site-A bills == 2424000 (b1+b2+b4, all excl transfers)",
           siteA == 2424000.0,
           f"got={siteA}, expected=2424000")

    # T1.25: Date filter
    # June 2025 bills: b2(944000, 2025-06-01) + b5(200000, 2025-06-20) = 1144000
    june, _ = await oracle.canonical_bills(CID, date_from="2025-06-01", date_to="2025-06-30")
    record("T1.25 Date filter: June 2025 bills == 1144000 (b2+b5)",
           june == 1144000.0,
           f"got={june}, expected=1144000")

    # T1.26: CRITICAL FROZEN SOURCE CHECK
    salary_from_exp = sum(e["amount"] for e in FIX["expenses"] if e.get("expense_type") == "salary")
    salary_correct  = sum(s["amount"] for s in FIX["salary_payments"])
    sal_val, _ = await oracle.canonical_salary(CID)
    record("T1.26 CRITICAL: canonical_salary != expenses.salary (trap), == salary_payments",
           sal_val == salary_correct and sal_val != salary_from_exp,
           f"canonical={sal_val}, correct_source={salary_correct}, wrong_source_trap={salary_from_exp}")

    # ── Cleanup ────────────────────────────────────────────────────────────
    for coll_name, _ in SEED:
        await testdb[coll_name].delete_many({"company_id": CID})
    # loan_schedule_v2 has no company_id field — must delete by loan_id
    loan_ids_cleanup = [l["id"] for l in FIX["loans_v2"]]
    await testdb.loan_schedule_v2.delete_many({"loan_id": {"$in": loan_ids_cleanup}})
    client.close()

    return RESULTS


def main():
    results = asyncio.run(run_all_tests())

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    total  = len(results)

    print(f"\n{'='*60}")
    print(f"T1 CANONICAL UNIT TESTS: {total} tests")
    print(f"  ✅ PASS : {passed}")
    print(f"  ❌ FAIL : {failed}")
    print(f"{'='*60}")

    if failed:
        print("\nFAILED TESTS:")
        for r in results:
            if r["status"] == "FAIL":
                print(f"  ❌ {r['name']}")
                if r["note"]: print(f"    {r['note']}")
        import json as _json
        os.makedirs("/app/test_reports", exist_ok=True)
        with open("/app/test_reports/canonical_unit_results.json", "w") as f:
            _json.dump({"total": total, "passed": passed, "failed": failed, "results": results}, f, indent=2)
        print("\nResults: /app/test_reports/canonical_unit_results.json")
        sys.exit(1)
    else:
        print("\nAll tests PASSED ✅")
        import json as _json
        os.makedirs("/app/test_reports", exist_ok=True)
        with open("/app/test_reports/canonical_unit_results.json", "w") as f:
            _json.dump({"total": total, "passed": passed, "failed": failed, "results": results}, f, indent=2)
        print("Results: /app/test_reports/canonical_unit_results.json")
        sys.exit(0)


if __name__ == "__main__":
    main()

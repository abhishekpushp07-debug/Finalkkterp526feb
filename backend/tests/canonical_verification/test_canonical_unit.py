"""
T1: Canonical Unit Tests — Synthetic Fixtures
================================================
Tests each canonical function against known deterministic data.
Seeds the test DB, runs canonical functions, asserts exact values.

Run: pytest tests/canonical_verification/test_canonical_unit.py -v
"""
import pytest, asyncio, json, os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone

# ── Load synthetic fixture ──
FIX_PATH = os.path.join(os.path.dirname(__file__), "../fixtures/synthetic_company.json")
with open(FIX_PATH) as f:
    FIX = json.load(f)

CID = FIX["company"]["id"]
EXP = FIX["_expected_summary"]

# ── DB connection (test DB) ──
mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
db_name   = os.environ.get("DB_NAME", "test_database")
_client   = AsyncIOMotorClient(mongo_url)
_testdb   = _client[db_name]

# ── We use a SEPARATE test company ID to avoid touching production data ──
TEST_DB_NAME = "site_pe_canonical_test"
_test_client = AsyncIOMotorClient(mongo_url)
testdb       = _test_client[TEST_DB_NAME]


@pytest.fixture(scope="module")
def event_loop():
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="module", autouse=True)
async def seed_and_cleanup():
    """Seed synthetic data into isolated test DB, clean up after."""
    # Seed all collections
    collections_to_seed = [
        ("companies",          [FIX["company"]]),
        ("sites",              FIX["sites"]),
        ("parties",            FIX["parties"]),
        ("bills",              FIX["bills"]),
        ("payments",           FIX["payments"]),
        ("govt_receipts",      FIX["govt_receipts"]),
        ("expenses",           FIX["expenses"]),
        ("salary_payments",    FIX["salary_payments"]),
        ("loans_v2",           FIX["loans_v2"]),
        ("loan_schedule_v2",   FIX["loan_schedule_v2"]),
        ("bg_expenses",        FIX["bg_expenses"]),
        ("roznamcha_expenses", FIX["roznamcha_expenses"]),
        ("p2_deals",           FIX["p2_deals"]),
        ("other_income",       FIX["other_income"]),
    ]
    for coll_name, docs in collections_to_seed:
        await testdb[coll_name].delete_many({"company_id": CID})
        if docs:
            await testdb[coll_name].insert_many(
                [{**d} for d in docs],
                ordered=False
            )

    yield

    # Cleanup
    for coll_name, _ in collections_to_seed:
        await testdb[coll_name].delete_many({"company_id": CID})


# ──────────────────────────────────────────────────────────────────
# Test helper: run canonical functions against test DB
# We monkey-patch the oracle's db to use testdb
# ──────────────────────────────────────────────────────────────────

import sys
sys.path.insert(0, "/app/backend")
import report_logic_canonical.oracle as oracle_mod

# Monkey-patch db in oracle to use testdb
oracle_mod.db = testdb
import report_logic_canonical as oracle


# ═════════════════════════════════════════════════════════════════
# UNIT TESTS
# ═════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_canonical_net_receipts():
    """Net receipts = SUM(govt_receipts.net_amount)"""
    val, defn = await oracle.canonical_net_receipts(CID)
    assert val == EXP["net_receipts"], f"net_receipts: got {val}, expected {EXP['net_receipts']}"
    assert defn["function"] == "canonical_net_receipts"
    assert defn["collection"] == "govt_receipts"
    assert defn["count"] == 2


@pytest.mark.asyncio
async def test_canonical_other_income():
    val, defn = await oracle.canonical_other_income(CID)
    assert val == EXP["other_income"]
    assert defn["count"] == 1


@pytest.mark.asyncio
async def test_canonical_total_revenue():
    val, defn = await oracle.canonical_total_revenue(CID)
    assert val == EXP["total_revenue"]
    assert round(defn["net_receipts"] + defn["other_income"], 2) == val, "Revenue breakdown must sum to total"


@pytest.mark.asyncio
async def test_canonical_bills_excludes_transfers():
    """
    RULE: external bills use grand_total and EXCLUDE site_transfer_bill.
    Expected: 1180000+944000+708000+300000+200000 = 3332000
    Transfer bT (150000) must be EXCLUDED.
    """
    val, defn = await oracle.canonical_bills(CID)
    assert val == EXP["bills_external"], (
        f"External bills: got {val}, expected {EXP['bills_external']}. "
        f"If got {val + EXP['bills_transfers']}, site_transfer_bill was NOT excluded!"
    )
    assert "site_transfer_bill" in defn["exclusions"]
    assert defn["amount_field"] == "grand_total (falls back to total_amount)"


@pytest.mark.asyncio
async def test_canonical_transfer_bills():
    """Transfer bills (bT) = 150000."""
    val, defn = await oracle.canonical_transfer_bills(CID)
    assert val == EXP["bills_transfers"]
    assert defn["count"] == 1


@pytest.mark.asyncio
async def test_canonical_bills_all_plus_transfers_reconcile():
    """external + transfers = ALL bills grand_total."""
    ext, _ = await oracle.canonical_bills(CID)
    xfr, _ = await oracle.canonical_transfer_bills(CID)
    all_bills = await testdb.bills.find({"company_id": CID}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(1000)
    total_all = sum(b.get("grand_total", b.get("total_amount", 0)) for b in all_bills)
    assert abs(ext + xfr - total_all) < 0.01, f"ext({ext}) + xfr({xfr}) != all({total_all})"


@pytest.mark.asyncio
async def test_canonical_payments_total():
    val, defn = await oracle.canonical_payments(CID)
    assert val == EXP["payments_total"]
    assert defn["count"] == 3


@pytest.mark.asyncio
async def test_canonical_payments_supplier():
    val, defn = await oracle.canonical_payments(CID, party_type_filter="supplier")
    assert val == EXP["payments_supplier"]


@pytest.mark.asyncio
async def test_canonical_payments_non_supplier():
    val, defn = await oracle.canonical_payments(CID, party_type_filter="non_supplier")
    assert val == EXP["payments_nonsup"]


@pytest.mark.asyncio
async def test_canonical_payments_sup_plus_nonsup_equals_total():
    """supplier + non_supplier must equal total."""
    total, _ = await oracle.canonical_payments(CID)
    sup,   _ = await oracle.canonical_payments(CID, party_type_filter="supplier")
    nsup,  _ = await oracle.canonical_payments(CID, party_type_filter="non_supplier")
    assert abs(sup + nsup - total) < 0.01


@pytest.mark.asyncio
async def test_canonical_daily_kharch_excludes_salary_type():
    """
    RULE: DK = expenses WHERE expense_type != 'salary'.
    e3 has expense_type='salary' and amount=999999 — must be EXCLUDED.
    Expected: 30000 + 15000 = 45000.
    If got 999999+45000, salary exclusion is BROKEN.
    """
    val, defn = await oracle.canonical_daily_kharch(CID)
    assert val == EXP["daily_kharch"], (
        f"DK: got {val}, expected {EXP['daily_kharch']}. "
        f"If got {val} >= 999999, expense_type=salary was NOT excluded!"
    )
    assert "expense_type=salary" in str(defn["exclusions"])


@pytest.mark.asyncio
async def test_canonical_salary_uses_salary_payments():
    """
    RULE: Salary = salary_payments.amount. NOT expenses WHERE expense_type='salary'.
    Expected: 60000 + 55000 + 60000 = 175000.
    """
    val, defn = await oracle.canonical_salary(CID)
    assert val == EXP["salary"], f"Salary: got {val}, expected {EXP['salary']}"
    assert defn["collection"] == "salary_payments"
    assert "expenses" not in defn["collection"]
    assert defn["wrong_source_banned"] == "expenses WHERE expense_type='salary'"


@pytest.mark.asyncio
async def test_canonical_salary_not_from_expenses():
    """
    If we accidentally read from expenses.salary, we'd get 999999.
    Ensure canonical_salary never returns that.
    """
    val, _ = await oracle.canonical_salary(CID)
    assert val != 999999.0, "Salary read from expenses (WRONG SOURCE)!"
    assert val < 999999.0


@pytest.mark.asyncio
async def test_canonical_interest_uses_loan_schedule_v2():
    """
    RULE: Interest = SUM(loan_schedule_v2.interest_due_final) for active loans.
    Expected: 20000 + 20000 + 20000 = 60000.
    """
    val, defn = await oracle.canonical_interest(CID)
    assert val == EXP["interest"], f"Interest: got {val}, expected {EXP['interest']}"
    assert "loan_schedule_v2" in defn["collections"]
    assert defn["wrong_source_banned"] == "interest_entries (orphaned/legacy)"
    assert defn["loan_count"] == 1


@pytest.mark.asyncio
async def test_canonical_bg_charges():
    val, defn = await oracle.canonical_bg_charges(CID)
    assert val == EXP["bg_charges"]
    assert defn["collection"] == "bg_expenses"


@pytest.mark.asyncio
async def test_canonical_roznamcha():
    val, defn = await oracle.canonical_roznamcha(CID)
    assert val == EXP["roznamcha"]
    assert defn["collection"] == "roznamcha_expenses"


@pytest.mark.asyncio
async def test_canonical_p2_commission():
    val, defn = await oracle.canonical_p2_commission(CID)
    assert val == EXP["p2_commission"]
    assert defn["collection"] == "p2_deals"


@pytest.mark.asyncio
async def test_canonical_overhead_reconciles():
    """overhead = dk + salary + roznamcha + p2 + bg. Breakdown must sum to total."""
    total, defn = await oracle.canonical_overhead(CID)
    bd = defn["breakdown"]
    breakdown_sum = round(bd["dk"] + bd["salary"] + bd["roznamcha"] + bd["p2_commission"] + bd["bg_charges"], 2)
    assert abs(total - breakdown_sum) < 0.01, f"Overhead breakdown mismatch: {total} vs {breakdown_sum}"
    assert total == EXP["overhead"]


@pytest.mark.asyncio
async def test_canonical_gross_profit():
    val, defn = await oracle.canonical_gross_profit(CID)
    # gp = net_rev(3255000) - bills(3332000) - nsup(250000) - overhead(288000) = -615000
    assert val == -615000.0, f"Gross profit: got {val}, expected -615000"
    assert defn["function"] == "canonical_gross_profit"


@pytest.mark.asyncio
async def test_canonical_net_profit():
    val, defn = await oracle.canonical_net_profit(CID)
    # np = total_rev(3305000) - bills(3332000) - nsup(250000) - overhead(288000) - interest(60000) = -625000
    assert val == -625000.0, f"Net profit: got {val}, expected -625000"
    assert defn["function"] == "canonical_net_profit"


@pytest.mark.asyncio
async def test_canonical_net_profit_gross_profit_diff_is_other_income_plus_interest():
    """
    Design invariant:
    net_profit = gross_profit - interest + other_income
    because gross uses net_receipts, net uses total_revenue (net + other_income).
    """
    gp, _ = await oracle.canonical_gross_profit(CID)
    np_, _ = await oracle.canonical_net_profit(CID)
    oi, _ = await oracle.canonical_other_income(CID)
    interest, _ = await oracle.canonical_interest(CID)
    expected_np = round(gp + oi - interest, 2)
    assert abs(np_ - expected_np) < 0.01, f"np({np_}) != gp({gp}) + oi({oi}) - interest({interest}) = {expected_np}"


@pytest.mark.asyncio
async def test_canonical_party_outstanding():
    """
    Outstanding = bills(grand_total) - payments + opening_balance, excl site_transfer_bill.
    sup1: (1180000+944000) - 500000 + 100000 = 1724000
    sup2: 708000 - 400000 = 308000
    lab1: 300000 - 250000 = 50000
    sub1: 200000 - 0 = 200000
    total = 2282000
    """
    total, defn = await oracle.canonical_party_outstanding(CID)
    assert total == 2282000.0, f"Outstanding: got {total}, expected 2282000"
    assert "site_transfer_bill" in defn["exclusions"]
    assert "opening_balance" in defn["includes"]


@pytest.mark.asyncio
async def test_canonical_snapshot_reconciliation():
    """
    Full snapshot: verify all values consistent and no internal contradictions.
    net_profit == gross_profit + other_income - interest
    overhead == sum of components
    external_bills + transfer_bills == gross sum of all bills
    """
    snap = await oracle.canonical_snapshot(CID)
    v    = snap["values"]

    # Net profit formula
    expected_np = round(v["total_revenue"] - v["bills_external"] - v["payments_nonsup"]
                        - v["overhead"] - v["interest"], 2)
    assert abs(v["net_profit"] - expected_np) < 0.01

    # Revenue breakdown
    assert abs(v["net_receipts"] + v["other_income"] - v["total_revenue"]) < 0.01

    # Payments breakdown
    assert abs(v["payments_supplier"] + v["payments_nonsup"] - v["payments_total"]) < 0.01

    # Bills canonical + transfers = all bills
    all_bills = await testdb.bills.find({"company_id": CID}, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(1000)
    total_all = sum(b.get("grand_total", b.get("total_amount", 0)) for b in all_bills)
    assert abs(v["bills_external"] + v["bills_transfers"] - total_all) < 0.01

    print(f"\n  Snapshot reconciliation PASS. net_profit={v['net_profit']:,.0f}")


@pytest.mark.asyncio
async def test_site_filter_works():
    """Filtering by site should reduce bill totals."""
    all_val,  _ = await oracle.canonical_bills(CID)
    siteA_val, _ = await oracle.canonical_bills(CID, site_ids=["site-A"])
    # site-A has b1(1180000) + b4(300000) = 1480000
    assert siteA_val == 1480000.0
    assert siteA_val < all_val


@pytest.mark.asyncio
async def test_date_filter_works():
    """Filtering by date should reduce results."""
    # Only bills in June 2025 (b2=944000 for site-A)
    june_val, _ = await oracle.canonical_bills(CID, date_from="2025-06-01", date_to="2025-06-30")
    all_val,  _ = await oracle.canonical_bills(CID)
    assert june_val < all_val
    assert june_val == 944000.0  # only b2 is in June for site-A (b4=labour not in June... b1=May)
    # b4 is 2025-05-15 so excluded. b2 is 2025-06-01 supplier bill = 944000. b5 is June 20 subcon = 200000.
    # Actually June range: b2(2025-06-01, 944000) + b5(2025-06-20, 200000) = 1144000
    # Let me recheck: b2=2025-06-01, b5=2025-06-20 both in June
    assert june_val == 1144000.0, f"June bills: got {june_val}, expected 1144000 (b2+b5)"


@pytest.mark.asyncio
async def test_frozen_source_salary_never_from_expenses():
    """
    Critical rule: canonical_salary must read salary_payments.
    If expenses.salary were used, amount would be 999999 (the trap value).
    """
    val, _ = await oracle.canonical_salary(CID)
    salary_from_expenses = sum(
        e["amount"] for e in FIX["expenses"] if e.get("expense_type") == "salary"
    )
    assert val != salary_from_expenses, "CRITICAL: Salary is being read from expenses!"
    assert val == sum(s["amount"] for s in FIX["salary_payments"])

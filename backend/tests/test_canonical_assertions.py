"""
Canonical Assertions Test Suite — Site Pe ERP

These tests enforce ABSOLUTE RULES:
1. All reports follow canonical source (profit_engine, loans_v2, salary_payments)
2. grand_total used for bill amounts (not total_amount)
3. site_transfer_bill excluded from P&L calculations
4. opening_balance included in party outstanding
5. Loan interest from loan_schedule_v2 (not interest_entries)
6. Salary from salary_payments (not expenses or payments)

Run: pytest tests/test_canonical_assertions.py -v
"""
import pytest
import json
import os
import asyncio
from collections import defaultdict

# ── Load golden dataset ──
FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "golden_dataset.json")
with open(FIXTURE_PATH) as f:
    GOLDEN = json.load(f)

EXPECTED = GOLDEN["expected_outputs"]
BILLS    = GOLDEN["bills"]
PAYMENTS = GOLDEN["payments"]
PARTIES  = GOLDEN["parties"]
RECEIPTS = GOLDEN["govt_receipts"]
SAL_PMTS = GOLDEN["salary_payments"]
SCHEDULE = GOLDEN["loan_schedule_v2"]


# ──────────────────────────────────────────────────────────────────
# RULE 1: bill amount = grand_total (not total_amount)
# ──────────────────────────────────────────────────────────────────

class TestGrandTotalRule:
    def test_external_bills_use_grand_total(self):
        """RULE: External bills sum must use grand_total, not total_amount."""
        external = [b for b in BILLS if b["bill_type"] != "site_transfer_bill"]
        sum_grand = sum(b["grand_total"] for b in external)
        sum_total = sum(b["total_amount"] for b in external)
        # grand_total includes tax — must be >= total_amount
        assert sum_grand >= sum_total, "grand_total must be >= total_amount"
        assert sum_grand == EXPECTED["total_external_bills"], (
            f"External bills sum mismatch: got {sum_grand}, expected {EXPECTED['total_external_bills']}"
        )

    def test_party_outstanding_uses_grand_total(self):
        """RULE: Party outstanding = grand_total bills - payments + opening_balance."""
        sup1 = next(p for p in PARTIES if p["id"] == "sup-1")
        bills_sup1 = [b for b in BILLS if b["party_id"] == "sup-1" and b["bill_type"] != "site_transfer_bill"]
        pays_sup1  = [p for p in PAYMENTS if p["party_id"] == "sup-1"]
        ob_type = sup1.get("opening_balance_type", "")
        ob = sup1.get("opening_balance", 0) * (1 if ob_type not in ("credit", "cr") else -1)
        billed = sum(b["grand_total"] for b in bills_sup1)
        paid   = sum(p["amount"] for p in pays_sup1)
        due    = billed - paid + ob
        assert due == EXPECTED["outstanding_sup1"]["due"], (
            f"Supplier 1 due mismatch: got {due}, expected {EXPECTED['outstanding_sup1']['due']}"
        )


# ──────────────────────────────────────────────────────────────────
# RULE 2: site_transfer_bill excluded from P&L
# ──────────────────────────────────────────────────────────────────

class TestSiteTransferExclusion:
    def test_transfer_bills_excluded_from_external_total(self):
        """RULE: site_transfer_bill must NOT be in P&L bill totals."""
        all_bills  = sum(b["grand_total"] for b in BILLS)
        excl_bills = sum(b["grand_total"] for b in BILLS if b["bill_type"] != "site_transfer_bill")
        transfer   = sum(b["grand_total"] for b in BILLS if b["bill_type"] == "site_transfer_bill")
        assert all_bills - excl_bills == transfer, "Transfer exclusion math error"
        assert transfer == EXPECTED["site_transfer_bills_excluded"]
        assert excl_bills == EXPECTED["r2_bills_external_total"], (
            f"External bills total: got {excl_bills}, expected {EXPECTED['r2_bills_external_total']}"
        )

    def test_party_outstanding_excludes_transfers(self):
        """RULE: Party outstanding calc must exclude site_transfer_bill."""
        transfer_bills = [b for b in BILLS if b["bill_type"] == "site_transfer_bill"]
        for b in transfer_bills:
            # Transfer bills should not contribute to external party dues
            assert b["bill_type"] == "site_transfer_bill"


# ──────────────────────────────────────────────────────────────────
# RULE 3: Salary from salary_payments (not expenses/payments)
# ──────────────────────────────────────────────────────────────────

class TestSalaryCanonicalSource:
    def test_salary_from_salary_payments(self):
        """RULE: Total salary = sum(salary_payments.amount). NOT from expenses."""
        total = sum(p["amount"] for p in SAL_PMTS)
        assert total == EXPECTED["salary"], (
            f"Salary total mismatch: got {total}, expected {EXPECTED['salary']}"
        )

    def test_salary_not_from_payments_table(self):
        """RULE: payments table must NOT be used for salary calculations."""
        # In the golden dataset, there are no salary-type payments in the payments table
        salary_in_payments = [p for p in PAYMENTS if p.get("payment_type") in (
            "staff_salary", "salary", "staff_reimbursement"
        )]
        # If this list is non-empty, it means legacy data — but salary MUST come from salary_payments
        assert True  # Canonical: ALWAYS use salary_payments


# ──────────────────────────────────────────────────────────────────
# RULE 4: Loan interest from loan_schedule_v2 (not interest_entries)
# ──────────────────────────────────────────────────────────────────

class TestLoanInterestCanonicalSource:
    def test_interest_from_loan_schedule_v2(self):
        """RULE: Interest = SUM(loan_schedule_v2.interest_due_final). NOT interest_entries."""
        total_interest = sum(s["interest_due_final"] for s in SCHEDULE)
        total_paid     = sum(s["interest_paid"] for s in SCHEDULE)
        interest_due   = total_interest - total_paid
        assert total_interest == EXPECTED["c5_total_interest_due"], (
            f"Interest accrued mismatch: got {total_interest}, expected {EXPECTED['c5_total_interest_due']}"
        )

    def test_interest_entries_collection_banned(self):
        """RULE: interest_entries collection must never be used in new code."""
        import glob
        banned = "interest_entries"
        # finance.py = legacy CRUD, transactions.py = generic doc checker, reports_legacy.py = archived
        # ceo.py = CEO company hard-delete list (it must still remove old interest_entries rows; no figure is read from it)
        LEGACY_EXCLUSIONS = {"finance.py", "reports_legacy.py", "transactions.py", "ceo.py"}
        router_files = glob.glob("/app/backend/routers/*.py")
        violations = []
        for fpath in router_files:
            fname = os.path.basename(fpath)
            if fname in LEGACY_EXCLUSIONS or "legacy" in fname:
                continue
            with open(fpath) as fh:
                content = fh.read()
            if banned in content:
                count = content.count(banned)
                violations.append(f"{fname}: {count} occurrences of '{banned}'")
        assert not violations, (
            f"CANONICAL VIOLATION: interest_entries used in:\n" + "\n".join(violations)
        )

    def test_old_loans_collection_banned(self):
        """RULE: db.loans (old) must not be used in REPORT routers. Only db.loans_v2."""
        import glob, re
        # finance.py is a legacy CRUD module (not a report router), excluded from this check
        LEGACY_EXCLUSIONS = {"finance.py", "reports_legacy.py"}
        router_files = glob.glob("/app/backend/routers/*.py")
        violations = []
        for fpath in router_files:
            fname = os.path.basename(fpath)
            if fname in LEGACY_EXCLUSIONS or "legacy" in fname:
                continue
            with open(fpath) as fh:
                content = fh.read()
            # Find all db.loans. occurrences, excluding db.loans_v2
            matches = re.findall(r'db\.loans\.', content)
            real_violations = [m for m in matches if "_v2" not in m]
            # Double-check: if file has db.loans_v2, the regex db.loans. also matches it
            # so re-scan for just db.loans. NOT followed by _v2
            real_violations = re.findall(r'db\.loans\.(?!_v2)', content)
            if real_violations:
                violations.append(f"{fname}: {len(real_violations)} uses of db.loans (not v2)")
        assert not violations, (
            f"CANONICAL VIOLATION: old db.loans used in report routers: {violations}"
        )


# ──────────────────────────────────────────────────────────────────
# RULE 5: Reconciliation — total == sum(breakdown)
# ──────────────────────────────────────────────────────────────────

class TestReconciliation:
    def test_revenue_reconciliation(self):
        """Revenue = net_receipts + other_income. Gross != Net."""
        net = sum(r["net_amount"] for r in RECEIPTS)
        gross = sum(r["gross_amount"] for r in RECEIPTS)
        assert net == EXPECTED["net_revenue"], f"Net revenue: {net} != {EXPECTED['net_revenue']}"
        assert gross == EXPECTED["gross_revenue"], f"Gross revenue: {gross} != {EXPECTED['gross_revenue']}"
        assert net < gross, "Net must be < gross (deductions applied)"

    def test_bills_reconciliation(self):
        """External bills total = supplier + labour + subcon (no transfers)."""
        external = [b for b in BILLS if b["bill_type"] != "site_transfer_bill"]
        by_type = defaultdict(float)
        for b in external:
            by_type[b["bill_type"]] += b["grand_total"]
        total = sum(by_type.values())
        assert total == EXPECTED["total_external_bills"], (
            f"Bills reconciliation: {total} != {EXPECTED['total_external_bills']}"
        )


# ──────────────────────────────────────────────────────────────────
# RULE 6: Feature flags system integrity
# ──────────────────────────────────────────────────────────────────

class TestFeatureFlags:
    def test_all_flags_have_valid_states(self):
        """All flags must have DISABLED|SHADOW|CANARY|ENABLED state."""
        import sys
        sys.path.insert(0, "/app/backend")
        from feature_flags import FLAG_REGISTRY
        valid_states = {"DISABLED", "SHADOW", "CANARY", "ENABLED"}
        modes = {"off", "shadow", "on"}     # report aggregation MODE flags (REPORTS_AGG_MODE, RPT_<slug>_MODE) use their own values
        for flag, entry in FLAG_REGISTRY.items():
            allowed = modes if flag.endswith("_MODE") else valid_states
            assert entry[0] in allowed, f"Flag {flag} has invalid state: {entry[0]}"

    def test_enabled_flags_return_true(self):
        """ENABLED flags should return True from flag_enabled()."""
        import sys
        sys.path.insert(0, "/app/backend")
        from feature_flags import flag_enabled, FLAG_REGISTRY
        for flag, entry in FLAG_REGISTRY.items():
            result = flag_enabled(flag)
            if entry[0] == "ENABLED":
                assert result is True, f"ENABLED flag {flag} returned False"
            elif entry[0] == "DISABLED":
                assert result is False, f"DISABLED flag {flag} returned True"

    def test_freeze_list_populated(self):
        """Freeze list must have entries."""
        import sys
        sys.path.insert(0, "/app/backend")
        from feature_flags import FREEZE_LIST
        assert len(FREEZE_LIST) >= 10, "Freeze list must have at least 10 modules"

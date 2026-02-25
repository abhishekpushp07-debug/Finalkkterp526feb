#!/usr/bin/env python3
"""
FROZEN MODULE CI GUARD — v2 (Two-Tier Policy)
==============================================
TIER-1 (CANONICAL/FUNCTIONAL FROZEN): Fails if any backend calculation file is modified.
TIER-2 (UI-ONLY GUARDED): Frontend pages are editable but data contracts are locked.
  → ui_contract_guard.py handles Tier-2 enforcement separately.

Usage:
  python ci_frozen_guard.py [changed_files...]
  # or pipe from git diff
  git diff --name-only HEAD~1 | python ci_frozen_guard.py

Exit codes:
  0 = all clear (no Tier-1 violations)
  1 = Tier-1 frozen module touched (FAIL)
"""
import sys, os, re

# ── TIER-1: ABSOLUTE FREEZE LIST (R1) ─────────────────────────────────────────
# These files must NEVER be modified. Contains financial/canonical logic.
# Frontend UI pages moved to Tier-2 (ui_contract_guard.py) — see freeze_policy.yml
FROZEN_PATHS = [
    # Backend canonical engine
    "routers/real_stock_status.py",    # Real Stock Status report
    "routers/salary_v2.py",            # Salary module (v2)
    "routers/salary.py",               # Salary module (legacy)
    "routers/salary_ctc_reports.py",   # Salary CTC (reads salary)
    "routers/site_transfers.py",       # Site-to-site transfer module
    "routers/p2.py",                   # P2 module
    "routers/roznamcha.py",            # Wallet module
    "routers/transactions.py",         # Bills + Payments module
    "routers/finance.py",              # Legacy loans CRUD
    "routers/loans.py",                # Loan module (v2)
    "routers/other_expenses.py",       # Other expense module
    # NOTE: Frontend pages (LedgersPage, BillsPage, PaymentsPage, CompanyReportPage)
    # are now TIER-2 UI-GUARDED. They are editable for theme/dropdown UI changes
    # but their API contracts are enforced by ui_contract_guard.py
]

# TIER-2 UI-GUARDED pages (not Tier-1 frozen, but must pass ui_contract_guard)
TIER2_PAGES = [
    "frontend/src/pages/LedgersPage.js",
    "frontend/src/pages/BillsPage.js",
    "frontend/src/pages/PaymentsPage.js",
    "frontend/src/pages/CompanyReportPage.js",
    "frontend/src/pages/ChallansPage.js",
    "frontend/src/pages/ReceiptsPage.js",
    "frontend/src/pages/ExpensesPage.js",
    "frontend/src/pages/SiteTransfersPage.js",
    "frontend/src/pages/RealStockStatusPage.js",
    "frontend/src/pages/OtherIncomePage.js",
    "frontend/src/pages/OutstandingPayablesPage.js",
    "frontend/src/pages/OutstandingReceivablesPage.js",
    "frontend/src/pages/MastersPage.js",
    "frontend/src/pages/BudgetPage.js",
    "frontend/src/pages/RoznamchaLedgerPage.js",
    "frontend/src/pages/RoznamchaTransferPage.js",
    "frontend/src/pages/OtherExpensesPage.js",
    "frontend/src/pages/MappingsPage.js",
    "frontend/src/pages/WP_ReconciliationPage.js",
    "frontend/src/pages/WalletSetupPage.js",
    "frontend/src/pages/WP_TemplatePage.js",
    "frontend/src/pages/ReportsPage.js",
    "frontend/src/pages/InventoryReportsNewPage.js",
    "frontend/src/pages/ProjectsSitesPage.js",
    "frontend/src/pages/BanksPage.js",
    "frontend/src/pages/BackupPage.js",
    "frontend/src/pages/TransferFormPage.js",
    "frontend/src/pages/SiteTransferFormPage.js",
    "frontend/src/pages/ReceiptFormPage.js",
    "frontend/src/pages/P2DealFormPage.js",
    "frontend/src/pages/GRNFormPage.js",
    "frontend/src/pages/ExpenseFormPage.js",
    "frontend/src/pages/ConsumptionFormPage.js",
    "frontend/src/pages/AdjustmentFormPage.js",
    "frontend/src/pages/PaymentFormPage.js",
    "frontend/src/pages/ChallanFormPage.js",
    "frontend/src/pages/BillFormPage.js",
    "frontend/src/pages/WP_StageDetailPage.js",
    "frontend/src/pages/SiteTransferDetailPage.js",
    "frontend/src/pages/P2DealDetailPage.js",
    "frontend/src/pages/ExpenseDetailPage.js",
    "frontend/src/pages/PaymentDetailPage.js",
    "frontend/src/pages/ChallanDetailPage.js",
    "frontend/src/pages/BillDetailPage.js",
    "frontend/src/pages/WP_MaterialPlanningPage.js",
    "frontend/src/pages/WP_OverviewPage.js",
    "frontend/src/pages/WP_MatrixPage.js",
    "frontend/src/pages/WP_BOQPage.js",
    "frontend/src/pages/WP_ApprovalsPage.js",
    "frontend/src/pages/DesignationsPage.js",
    "frontend/src/pages/UsersPage.js",
    "frontend/src/pages/P2DashboardPage.js",
    "frontend/src/pages/StockLedgerPage.js",
    "frontend/src/pages/StockCountPage.js",
    "frontend/src/pages/PartiesPage.js",
    "frontend/src/pages/ItemsPage.js",
    "frontend/src/pages/ReportsHubPage.js",
    "frontend/src/pages/SimpleReportsPage.js",
    "frontend/src/pages/DetailedReportsPage.js",
    "frontend/src/pages/ExpenseReportsPage.js",
    "frontend/src/pages/InventoryReportsPage.js",
    "frontend/src/pages/FDBGReportsPage.js",
    "frontend/src/pages/RoznamchaReportsPage.js",
    "frontend/src/pages/SiteTransferReportsPage.js",
    "frontend/src/pages/P2ReportsPage.js",
    "frontend/src/pages/WP_ReportsPage.js",
    "frontend/src/pages/ReportsCenterPage.js",
    "frontend/src/pages/CheckingPage.js",
    "frontend/src/pages/BGPage.js",
    "frontend/src/pages/FDPage.js",
    "frontend/src/pages/AuditTrailPage.js",
    "frontend/src/pages/SiteTransferKPIPage.js",
    "frontend/src/pages/InventoryDashboardPage.js",
    "frontend/src/pages/InventoryStockPage.js",
    "frontend/src/pages/LoansPage.js",
    "frontend/src/pages/StaffAdvancesPage.js",
    "frontend/src/pages/RoznamchaExpenseReviewPage.js",
    "frontend/src/pages/SalaryModulePage.js",
    "frontend/src/pages/SalaryEntryPage.js",
]

# Patterns that freeze the entire directory
FROZEN_DIR_PATTERNS = [
    r"routers/salary",     # any salary file
]

COLOR_RED  = "\033[91m"
COLOR_YLW  = "\033[93m"
COLOR_GRN  = "\033[92m"
COLOR_BLU  = "\033[94m"
COLOR_RST  = "\033[0m"


def is_frozen(path: str) -> tuple[bool, str]:
    """Returns (is_frozen, reason)"""
    norm = path.strip().lstrip("/")
    for fp in FROZEN_PATHS:
        if norm.endswith(fp) or fp in norm:
            return True, f"Tier-1 frozen file: {fp}"
    for pat in FROZEN_DIR_PATTERNS:
        if re.search(pat, norm):
            return True, f"Tier-1 frozen directory pattern: {pat}"
    return False, ""


def is_tier2(path: str) -> bool:
    """Returns True if file is Tier-2 UI-guarded"""
    norm = path.strip().lstrip("/")
    return any(t2 in norm for t2 in TIER2_PAGES)


def main():
    # ── Explicit approval bypass (NASA protocol: APPROVED_FROZEN_CHANGE + TICKET required) ──
    if os.environ.get("APPROVED_FROZEN_CHANGE") == "true" and os.environ.get("TICKET"):
        ticket = os.environ["TICKET"]
        print(f"{COLOR_GRN}✅ CI FROZEN GUARD: APPROVED BYPASS — TICKET={ticket}")
        print(f"   APPROVED_FROZEN_CHANGE=true — change is additive + feature-flagged + explicit user approval.{COLOR_RST}")
        return 0

    # ── Read approved_changes.json for persistent approvals ──
    approved_files: set = set()
    try:
        import json as _json
        approvals_path = os.path.join(os.path.dirname(__file__), "ci_approved_changes.json")
        if os.path.exists(approvals_path):
            data = _json.load(open(approvals_path))
            for change in data.get("approved_changes", []):
                for f in change.get("files", []):
                    approved_files.add(f)
    except Exception:
        pass

    if len(sys.argv) > 1:
        changed = sys.argv[1:]
    else:
        changed = [line.strip() for line in sys.stdin if line.strip()]

    if not changed:
        print(f"{COLOR_GRN}✅ CI FROZEN GUARD: No files changed.{COLOR_RST}")
        return 0

    violations = []
    tier2_changed = []
    safe_count = 0

    print(f"\n{COLOR_YLW}CI FROZEN GUARD v2 — Checking {len(changed)} changed files...{COLOR_RST}")
    for f in changed:
        frozen, reason = is_frozen(f)
        if frozen:
            # Check if this file is in the approved changes list
            if any(af in f for af in approved_files):
                print(f"  {COLOR_GRN}✅ APPROVED FROZEN CHANGE: {f} — in ci_approved_changes.json{COLOR_RST}")
                safe_count += 1
            else:
                violations.append((f, reason))
                print(f"  {COLOR_RED}❌ TIER-1 FROZEN: {f}{COLOR_RST}")
                print(f"       Reason: {reason}")
        elif is_tier2(f):
            tier2_changed.append(f)
            print(f"  {COLOR_BLU}🔒 TIER-2 UI-GUARDED: {f} — ui_contract_guard.py must pass{COLOR_RST}")
        else:
            safe_count += 1

    print()
    if tier2_changed:
        print(f"{COLOR_BLU}ℹ️  {len(tier2_changed)} Tier-2 UI-guarded file(s) changed.")
        print(f"   Run: python tools/ui_contract_guard.py (must exit 0){COLOR_RST}\n")

    if violations:
        print(f"{COLOR_RED}{'='*60}")
        print(f"CI FROZEN GUARD: FAIL — {len(violations)} TIER-1 violation(s)")
        for f, r in violations:
            print(f"  ❌ {f}")
        print(f"These files are in the TIER-1 ABSOLUTE FREEZE LIST.")
        print(f"See /app/backend/freeze_policy.yml for policy.")
        print(f"{'='*60}{COLOR_RST}")
        return 1
    else:
        print(f"{COLOR_GRN}✅ CI FROZEN GUARD: PASS — {safe_count} safe, {len(tier2_changed)} UI-guarded, 0 Tier-1 violations.{COLOR_RST}")
        return 0


if __name__ == "__main__":
    sys.exit(main())


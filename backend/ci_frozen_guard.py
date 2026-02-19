#!/usr/bin/env python3
"""
FROZEN MODULE CI GUARD
======================
Fails the build if ANY frozen module file is modified.
Runs as first gate in CI pipeline.

Usage:
  python ci_frozen_guard.py [changed_files...]
  # or pipe from git diff
  git diff --name-only HEAD~1 | python ci_frozen_guard.py

Exit codes:
  0 = all clear
  1 = frozen module touched (FAIL)
"""
import sys, os, re

# ABSOLUTE FREEZE LIST (R1) — these files must NEVER be modified
FROZEN_PATHS = [
    # Report name          | File pattern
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
    # Frontend frozen pages
    "frontend/src/pages/CompanyReportPage.js",  # Company report on dashboard
    "frontend/src/pages/LedgersPage.js",         # Ledgers
    "frontend/src/pages/BillsPage.js",           # Bills
    "frontend/src/pages/PaymentsPage.js",        # Payments
]

# Patterns that freeze the entire directory
FROZEN_DIR_PATTERNS = [
    r"routers/salary",     # any salary file
]

COLOR_RED  = "\033[91m"
COLOR_YLW  = "\033[93m"
COLOR_GRN  = "\033[92m"
COLOR_RST  = "\033[0m"


def is_frozen(path: str) -> tuple[bool, str]:
    """Returns (is_frozen, reason)"""
    norm = path.strip().lstrip("/")
    # Exact match
    for fp in FROZEN_PATHS:
        if norm.endswith(fp) or fp in norm:
            return True, f"Exact frozen file: {fp}"
    # Pattern match
    for pat in FROZEN_DIR_PATTERNS:
        if re.search(pat, norm):
            return True, f"Frozen directory pattern: {pat}"
    return False, ""


def main():
    # Read changed files from args or stdin
    if len(sys.argv) > 1:
        changed = sys.argv[1:]
    else:
        changed = [line.strip() for line in sys.stdin if line.strip()]

    if not changed:
        print(f"{COLOR_GRN}✅ CI FROZEN GUARD: No files changed.{COLOR_RST}")
        return 0

    violations = []
    safe_count = 0

    print(f"\n{COLOR_YLW}CI FROZEN GUARD — Checking {len(changed)} changed files...{COLOR_RST}")
    for f in changed:
        frozen, reason = is_frozen(f)
        if frozen:
            violations.append((f, reason))
            print(f"  {COLOR_RED}❌ FROZEN: {f}{COLOR_RST}")
            print(f"       Reason: {reason}")
        else:
            safe_count += 1

    print()
    if violations:
        print(f"{COLOR_RED}{'='*60}")
        print(f"CI FROZEN GUARD: FAIL")
        print(f"{len(violations)} frozen module(s) modified:")
        for f, r in violations:
            print(f"  ❌ {f}")
        print(f"These modules are in the ABSOLUTE FREEZE LIST (R1).")
        print(f"See /app/memory/ABSOLUTE_RULES.md for rules.")
        print(f"{'='*60}{COLOR_RST}")
        return 1
    else:
        print(f"{COLOR_GRN}✅ CI FROZEN GUARD: PASS — {safe_count} files safe, 0 frozen modules touched.{COLOR_RST}")
        return 0


if __name__ == "__main__":
    sys.exit(main())

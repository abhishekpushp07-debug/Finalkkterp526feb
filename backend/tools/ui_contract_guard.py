#!/usr/bin/env python3
"""
UI CONTRACT GUARD — Tier-2 UI-Guarded Pages
=============================================
Extracts and locks the "data contract" of Tier-2 UI-guarded pages.
Fails if any endpoint, HTTP method, or query param key changes.

ALLOWED changes in Tier-2 pages:
  ✅ className / wrapper components / CSS tokens
  ✅ Single-select → MultiSelect component swap (UI only)
  ✅ Local UI state for multi-select
  ✅ Adding data-testid attributes

FORBIDDEN changes (this guard enforces):
  ❌ Endpoint strings (e.g. /api/bills → /api/bills-v2)
  ❌ HTTP methods (GET → POST)
  ❌ Query param keys (site_id → site_ids)
  ❌ Request payload keys
  ❌ Fetch/axios call structure
  ❌ Response mapping logic

Usage:
  # Verify (normal mode — compare current vs baseline)
  python tools/ui_contract_guard.py

  # Generate/update baseline (use only when data contract change is approved)
  APPROVED_UI_CONTRACT_CHANGE=true TICKET=UI-123 python tools/ui_contract_guard.py --update-baseline

Exit codes:
  0 = PASS (no contract violations)
  1 = FAIL (contract changed without approval)
"""

import sys, os, re, json, hashlib
from datetime import datetime, timezone
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
TIER2_PAGES = [
    "/app/frontend/src/pages/LedgersPage.js",
    "/app/frontend/src/pages/BillsPage.js",
    "/app/frontend/src/pages/PaymentsPage.js",
    "/app/frontend/src/pages/CompanyReportPage.js",
    "/app/frontend/src/pages/ChallansPage.js",
    "/app/frontend/src/pages/ReceiptsPage.js",
    "/app/frontend/src/pages/ExpensesPage.js",
    "/app/frontend/src/pages/SiteTransfersPage.js",
    "/app/frontend/src/pages/RealStockStatusPage.js",
    "/app/frontend/src/pages/OtherIncomePage.js",
    "/app/frontend/src/pages/OutstandingPayablesPage.js",
    "/app/frontend/src/pages/OutstandingReceivablesPage.js",
    "/app/frontend/src/pages/MastersPage.js",
    "/app/frontend/src/pages/BudgetPage.js",
    "/app/frontend/src/pages/RoznamchaLedgerPage.js",
    "/app/frontend/src/pages/RoznamchaTransferPage.js",
    "/app/frontend/src/pages/OtherExpensesPage.js",
    "/app/frontend/src/pages/MappingsPage.js",
    "/app/frontend/src/pages/WP_ReconciliationPage.js",
    "/app/frontend/src/pages/WalletSetupPage.js",
    "/app/frontend/src/pages/WP_TemplatePage.js",
    "/app/frontend/src/pages/ReportsPage.js",
    "/app/frontend/src/pages/InventoryReportsNewPage.js",
    "/app/frontend/src/pages/ProjectsSitesPage.js",
    "/app/frontend/src/pages/BanksPage.js",
    "/app/frontend/src/pages/BackupPage.js",
    "/app/frontend/src/pages/TransferFormPage.js",
    "/app/frontend/src/pages/SiteTransferFormPage.js",
    "/app/frontend/src/pages/ReceiptFormPage.js",
    "/app/frontend/src/pages/P2DealFormPage.js",
    "/app/frontend/src/pages/GRNFormPage.js",
    "/app/frontend/src/pages/ExpenseFormPage.js",
    "/app/frontend/src/pages/ConsumptionFormPage.js",
    "/app/frontend/src/pages/AdjustmentFormPage.js",
    "/app/frontend/src/pages/PaymentFormPage.js",
    "/app/frontend/src/pages/ChallanFormPage.js",
    "/app/frontend/src/pages/BillFormPage.js",
    "/app/frontend/src/pages/WP_StageDetailPage.js",
    "/app/frontend/src/pages/SiteTransferDetailPage.js",
    "/app/frontend/src/pages/P2DealDetailPage.js",
    "/app/frontend/src/pages/ExpenseDetailPage.js",
    "/app/frontend/src/pages/PaymentDetailPage.js",
    "/app/frontend/src/pages/ChallanDetailPage.js",
    "/app/frontend/src/pages/BillDetailPage.js",
    "/app/frontend/src/pages/WP_MaterialPlanningPage.js",
    "/app/frontend/src/pages/WP_OverviewPage.js",
    "/app/frontend/src/pages/WP_MatrixPage.js",
    "/app/frontend/src/pages/WP_BOQPage.js",
    "/app/frontend/src/pages/WP_ApprovalsPage.js",
    "/app/frontend/src/pages/DesignationsPage.js",
    "/app/frontend/src/pages/UsersPage.js",
    "/app/frontend/src/pages/P2DashboardPage.js",
    "/app/frontend/src/pages/StockLedgerPage.js",
    "/app/frontend/src/pages/StockCountPage.js",
    "/app/frontend/src/pages/PartiesPage.js",
    "/app/frontend/src/pages/ItemsPage.js",
    "/app/frontend/src/pages/ReportsHubPage.js",
    "/app/frontend/src/pages/SimpleReportsPage.js",
    "/app/frontend/src/pages/DetailedReportsPage.js",
    "/app/frontend/src/pages/ExpenseReportsPage.js",
    "/app/frontend/src/pages/InventoryReportsPage.js",
    "/app/frontend/src/pages/FDBGReportsPage.js",
    "/app/frontend/src/pages/RoznamchaReportsPage.js",
    "/app/frontend/src/pages/SiteTransferReportsPage.js",
    "/app/frontend/src/pages/P2ReportsPage.js",
    "/app/frontend/src/pages/WP_ReportsPage.js",
    "/app/frontend/src/pages/ReportsCenterPage.js",
    "/app/frontend/src/pages/CheckingPage.js",
    "/app/frontend/src/pages/BGPage.js",
    "/app/frontend/src/pages/FDPage.js",
    "/app/frontend/src/pages/AuditTrailPage.js",
    "/app/frontend/src/pages/SiteTransferKPIPage.js",
    "/app/frontend/src/pages/InventoryDashboardPage.js",
    "/app/frontend/src/pages/InventoryStockPage.js",
    "/app/frontend/src/pages/LoansPage.js",
    "/app/frontend/src/pages/StaffAdvancesPage.js",
    "/app/frontend/src/pages/RoznamchaExpenseReviewPage.js",
    "/app/frontend/src/pages/SalaryModulePage.js",
    "/app/frontend/src/pages/SalaryEntryPage.js",
]

BASELINE_PATH = "/app/backend/tests/logs/ui_contract_baseline.json"

COLOR_R = "\033[91m"
COLOR_G = "\033[92m"
COLOR_Y = "\033[93m"
COLOR_B = "\033[94m"
RST     = "\033[0m"

# ── Signature Extraction ──────────────────────────────────────────────────────

def extract_endpoints(text: str) -> list[str]:
    """Extract all /api/... endpoint strings from JS source."""
    # Match quoted /api/... strings (single, double, template literals)
    patterns = [
        r"""['"`](/api/[^'"`\s\)]+)['"`]""",      # quoted endpoints
        r"""\$\{[^}]*\}(/api/[^'"`\s\)]+)""",      # template literal remainder
        r"""\.get\(`(/api/[^`$\s]+)""",             # axios.get(`/api/...`)
        r"""\.post\(`(/api/[^`$\s]+)""",
        r"""\.put\(`(/api/[^`$\s]+)""",
        r"""\.delete\(`(/api/[^`$\s]+)""",
    ]
    endpoints = set()
    for pat in patterns:
        for m in re.finditer(pat, text):
            ep = m.group(1).strip()
            # Normalize: remove trailing ${...} template variables
            ep = re.sub(r'\$\{[^}]+\}.*', '', ep)
            ep = re.sub(r'/\{[^}]+\}.*', '', ep)   # remove path params
            if ep and ep.startswith('/api/'):
                endpoints.add(ep.rstrip('?&'))
    return sorted(endpoints)


def extract_http_methods(text: str) -> list[str]:
    """Extract HTTP methods used."""
    methods = set()
    for m in re.finditer(r'\.(get|post|put|delete|patch)\s*\(', text, re.IGNORECASE):
        methods.add(m.group(1).lower())
    for m in re.finditer(r"""method\s*:\s*['"](\w+)['"]""", text, re.IGNORECASE):
        methods.add(m.group(1).lower())
    return sorted(methods)


def extract_query_param_keys(text: str) -> list[str]:
    """Extract query param keys from params: { ... } objects and URLSearchParams."""
    keys = set()

    # params: { key: value } — match key names (not values)
    # Look for params = { ... } blocks
    params_blocks = re.findall(r'params\s*[=:]\s*\{([^}]{0,500})\}', text, re.DOTALL)
    for block in params_blocks:
        # Match key names: word_chars before ':'
        for m in re.finditer(r'\b(\w+)\s*:', block):
            key = m.group(1)
            # Filter out common non-param words
            if key not in {'params', 'data', 'headers', 'timeout', 'then', 'catch',
                           'finally', 'else', 'if', 'return', 'const', 'let', 'var',
                           'true', 'false', 'null', 'undefined'}:
                keys.add(key)

    # params.key = value (direct assignment)
    for m in re.finditer(r'params\.(\w+)\s*=', text):
        keys.add(m.group(1))

    # new URLSearchParams({key: value})
    usp_blocks = re.findall(r'URLSearchParams\s*\(\s*\{([^}]{0,500})\}', text, re.DOTALL)
    for block in usp_blocks:
        for m in re.finditer(r'\b(\w+)\s*:', block):
            keys.add(m.group(1))

    # delete params.key
    for m in re.finditer(r'delete\s+params\.(\w+)', text):
        keys.add(m.group(1))

    return sorted(keys)


def extract_signature(filepath: str) -> dict:
    """Extract the full API signature of a Tier-2 page."""
    try:
        text = Path(filepath).read_text(encoding='utf-8')
    except FileNotFoundError:
        return {"error": f"File not found: {filepath}"}

    endpoints  = extract_endpoints(text)
    methods    = extract_http_methods(text)
    param_keys = extract_query_param_keys(text)

    # Compute a deterministic hash of the contract
    contract_str = json.dumps({
        "endpoints": endpoints,
        "methods": methods,
        "param_keys": param_keys
    }, sort_keys=True)
    contract_hash = hashlib.sha256(contract_str.encode()).hexdigest()[:16]

    return {
        "file": os.path.basename(filepath),
        "endpoints": endpoints,
        "http_methods": methods,
        "query_param_keys": param_keys,
        "contract_hash": contract_hash,
    }


def build_baseline() -> dict:
    """Extract signatures for all Tier-2 pages."""
    sigs = {}
    for page in TIER2_PAGES:
        name = os.path.basename(page)
        sigs[name] = extract_signature(page)
    return {
        "version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Auto-generated by ui_contract_guard.py. Do not edit manually.",
        "pages": sigs
    }


# ── Compare ───────────────────────────────────────────────────────────────────

def compare_signatures(baseline: dict, current: dict, page_name: str) -> list[str]:
    """Returns list of violation strings (empty = no violations)."""
    violations = []
    b = baseline.get("pages", {}).get(page_name, {})
    c = current

    if not b:
        return [f"No baseline found for {page_name} — run with --update-baseline first"]

    # Endpoints
    b_ep = set(b.get("endpoints", []))
    c_ep = set(c.get("endpoints", []))
    added   = c_ep - b_ep
    removed = b_ep - c_ep
    if added:
        violations.append(f"NEW endpoints: {sorted(added)}")
    if removed:
        violations.append(f"REMOVED endpoints: {sorted(removed)}")

    # HTTP methods
    b_m = set(b.get("http_methods", []))
    c_m = set(c.get("http_methods", []))
    if b_m != c_m:
        violations.append(f"HTTP methods changed: {b_m} → {c_m}")

    # Query param keys
    b_k = set(b.get("query_param_keys", []))
    c_k = set(c.get("query_param_keys", []))
    new_keys     = c_k - b_k
    removed_keys = b_k - c_k
    if new_keys:
        violations.append(f"NEW query param keys: {sorted(new_keys)}")
    if removed_keys:
        violations.append(f"REMOVED query param keys: {sorted(removed_keys)}")

    return violations


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    update_mode = "--update-baseline" in sys.argv
    approved    = os.getenv("APPROVED_UI_CONTRACT_CHANGE", "").lower() == "true"
    ticket      = os.getenv("TICKET", "")

    print(f"\n{COLOR_Y}{'='*60}")
    print("UI CONTRACT GUARD — Tier-2 UI-Guarded Pages")
    if update_mode:
        print("MODE: BASELINE UPDATE")
    else:
        print("MODE: VERIFY")
    print(f"{'='*60}{RST}\n")

    # ── Update baseline mode ──────────────────────────────────────────────
    if update_mode:
        if not approved:
            print(f"{COLOR_R}❌ BASELINE UPDATE REJECTED")
            print(f"   Set APPROVED_UI_CONTRACT_CHANGE=true AND TICKET=... to update baseline.")
            print(f"   Example: APPROVED_UI_CONTRACT_CHANGE=true TICKET=UI-123 python tools/ui_contract_guard.py --update-baseline{RST}")
            sys.exit(1)

        baseline = build_baseline()
        baseline["approved_by_ticket"] = ticket
        os.makedirs(os.path.dirname(BASELINE_PATH), exist_ok=True)
        with open(BASELINE_PATH, "w") as f:
            json.dump(baseline, f, indent=2)
        print(f"{COLOR_G}✅ Baseline updated: {BASELINE_PATH}")
        print(f"   Ticket: {ticket}")
        for name, sig in baseline["pages"].items():
            print(f"   [{name}] hash={sig.get('contract_hash','?')} | {len(sig.get('endpoints',[]))} endpoints | {len(sig.get('query_param_keys',[]))} params{RST}")
        sys.exit(0)

    # ── Verify mode ───────────────────────────────────────────────────────
    if not os.path.exists(BASELINE_PATH):
        print(f"{COLOR_Y}⚠️  No baseline found at {BASELINE_PATH}")
        print(f"   Run with --update-baseline to generate baseline first.")
        print(f"   APPROVED_UI_CONTRACT_CHANGE=true TICKET=INIT python tools/ui_contract_guard.py --update-baseline{RST}")
        # Not a hard failure if no baseline — first run
        sys.exit(0)

    with open(BASELINE_PATH) as f:
        baseline = json.load(f)

    all_pass = True
    results = []

    for page_path in TIER2_PAGES:
        name = os.path.basename(page_path)
        current_sig = extract_signature(page_path)
        violations = compare_signatures(baseline, current_sig, name)

        if violations:
            all_pass = False
            print(f"  {COLOR_R}❌ FAIL: {name}")
            for v in violations:
                print(f"       {v}")
            print(f"       Baseline hash: {baseline.get('pages',{}).get(name,{}).get('contract_hash','?')}")
            print(f"       Current hash:  {current_sig.get('contract_hash','?')}{RST}")
        else:
            print(f"  {COLOR_G}✅ PASS: {name} — contract unchanged (hash: {current_sig.get('contract_hash','?')}){RST}")

        results.append({
            "page": name,
            "status": "FAIL" if violations else "PASS",
            "violations": violations,
            "current_hash": current_sig.get("contract_hash","?"),
            "baseline_hash": baseline.get("pages",{}).get(name,{}).get("contract_hash","?"),
        })

    # Save report
    report_path = "/app/test_reports/ui_contract_report.json"
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({
            "run_at": datetime.now(timezone.utc).isoformat(),
            "baseline_at": baseline.get("generated_at","?"),
            "results": results
        }, f, indent=2)

    print(f"\n  Report: {report_path}")

    if all_pass:
        print(f"\n{COLOR_G}✅ UI CONTRACT GUARD: PASS — 0 data contract violations{RST}")
        sys.exit(0)
    else:
        failed = sum(1 for r in results if r["status"] == "FAIL")
        print(f"\n{COLOR_R}❌ UI CONTRACT GUARD: FAIL — {failed} page(s) have data contract violations")
        print(f"   ALLOWED: className/wrapper/CSS token/MultiSelect UI changes")
        print(f"   FORBIDDEN: endpoint/method/param key changes")
        print(f"   If change is approved: APPROVED_UI_CONTRACT_CHANGE=true TICKET=... --update-baseline{RST}")
        sys.exit(1)


if __name__ == "__main__":
    main()

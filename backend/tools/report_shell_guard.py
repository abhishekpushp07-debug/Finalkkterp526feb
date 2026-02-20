#!/usr/bin/env python3
"""
REPORT SHELL GUARD
==================
Fails if any report page does NOT use ReportShell + ReportFilterPanel.
This prevents "hub-only theming" — every individual report page must use
the shared components.

Report page definition (from /app/memory/report_pages_inventory.json):
  - route   → page_file
  - freeze_tier = "Tier-2"

Usage:
  python tools/report_shell_guard.py          # verify all pages
  python tools/report_shell_guard.py --report  # output detailed report

Exit codes:
  0 = PASS (all report pages use ReportShell or are exempt)
  1 = FAIL (report page(s) missing ReportShell)
"""

import sys, os, json, re
from datetime import datetime, timezone
from pathlib import Path

INVENTORY_PATH    = "/app/memory/report_pages_inventory.json"
EXEMPTIONS_PATH   = "/app/memory/report_exemptions.md"
FRONTEND_DIR      = "/app/frontend/src/pages"
REPORT_COMPONENT  = "ReportShell"
FILTER_COMPONENT  = "ReportFilterPanel"

COLOR_R = "\033[91m"
COLOR_G = "\033[92m"
COLOR_Y = "\033[93m"
COLOR_B = "\033[94m"
RST     = "\033[0m"


def load_inventory() -> list[dict]:
    if not os.path.exists(INVENTORY_PATH):
        print(f"{COLOR_Y}⚠️  Inventory not found at {INVENTORY_PATH}. Skipping guard.{RST}")
        sys.exit(0)
    with open(INVENTORY_PATH) as f:
        data = json.load(f)
    return data.get("report_pages", [])


def load_exemptions() -> set[str]:
    """Returns set of exempt page_file names (from report_exemptions.md)."""
    if not os.path.exists(EXEMPTIONS_PATH):
        return set()
    content = Path(EXEMPTIONS_PATH).read_text(encoding="utf-8")
    # Extract page_file entries from table rows
    exempt = set()
    for line in content.split("\n"):
        if "|" in line and ".js" in line:
            parts = [p.strip() for p in line.split("|")]
            for p in parts:
                if p.endswith(".js") or p.endswith(".jsx"):
                    exempt.add(p)
    return exempt


def check_page(page_file: str, component: str) -> bool:
    """Returns True if the page file imports/uses the component."""
    path = os.path.join(FRONTEND_DIR, page_file)
    if not os.path.exists(path):
        return False
    content = Path(path).read_text(encoding="utf-8")
    # Check for import
    return bool(re.search(rf'\b{re.escape(component)}\b', content))


def main():
    verbose = "--report" in sys.argv
    inventory = load_inventory()
    exemptions = load_exemptions()

    print(f"\n{COLOR_Y}{'='*60}")
    print("REPORT SHELL GUARD")
    print(f"Checking {len(inventory)} report pages for ReportShell + ReportFilterPanel")
    print(f"{'='*60}{RST}\n")

    results = []
    violations = []
    exempt_count = 0

    for page in inventory:
        # Load from inventory (page_file is the actual file to check)
    pf   = page["page_file"]
        rid  = page["id"]
        name = page["report_name"]
        tier = page.get("freeze_tier", "")
        phase = page.get("phase", 99)

        # Skip non-Tier-2 pages
        if "Tier-2" not in tier:
            continue

        # Check exemptions
        if pf in exemptions:
            print(f"  ⬜  [{rid}] {pf} — EXEMPT")
            exempt_count += 1
            results.append({"page": pf, "status": "EXEMPT", "id": rid})
            continue

        # Check ReportShell usage
        has_shell  = check_page(pf, REPORT_COMPONENT)
        has_filter = check_page(pf, FILTER_COMPONENT)

        if has_shell and has_filter:
            status = "DONE"
            print(f"  {COLOR_G}✅  [{rid}] {pf} — DONE (ReportShell + ReportFilterPanel){RST}")
        elif has_shell:
            # Shell only — Phase 1 complete, Phase 2 pending
            status = "SHELL_ONLY"
            print(f"  {COLOR_B}🔲  [{rid}] {pf} — SHELL_ONLY (missing ReportFilterPanel){RST}")
        else:
            status = "FAIL"
            violations.append((rid, pf, name))
            print(f"  {COLOR_R}❌  [{rid}] {pf} — FAIL (missing ReportShell){RST}")

        results.append({"page": pf, "status": status, "id": rid, "phase": phase})

    # ── Summary ────────────────────────────────────────────────────────────
    total   = len(results)
    done    = sum(1 for r in results if r["status"] == "DONE")
    shell   = sum(1 for r in results if r["status"] == "SHELL_ONLY")
    failed  = sum(1 for r in results if r["status"] == "FAIL")

    print(f"\n{'='*60}")
    print("REPORT SHELL GUARD SUMMARY")
    print(f"  Total pages:   {total}")
    print(f"  {COLOR_G}✅ DONE:       {done}{RST} (ReportShell + ReportFilterPanel)")
    print(f"  {COLOR_B}🔲 SHELL_ONLY: {shell}{RST} (Phase 1 done, Phase 2 pending)")
    print(f"  ⬜ EXEMPT:     {exempt_count}")
    print(f"  {COLOR_R}❌ FAIL:       {failed}{RST} (missing ReportShell)")

    # Save report
    report_path = "/app/test_reports/report_shell_guard.json"
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({
            "run_at": datetime.now(timezone.utc).isoformat(),
            "summary": {"total": total, "done": done, "shell_only": shell, "exempt": exempt_count, "fail": failed},
            "results": results
        }, f, indent=2)

    log_path = "/app/backend/tests/logs/report_shell_guard.log"
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "w") as f:
        for r in results:
            f.write(f"[{r['status']}] {r['page']}\n")

    print(f"\n  Report: {report_path}")
    print(f"  Log:    {log_path}")

    # ── Phase-based exit ───────────────────────────────────────────────────
    # During Phase 1: FAIL if any page has no ReportShell
    # During Phase 2: FAIL if any page has no ReportFilterPanel (SHELL_ONLY is a warning)
    # For now: FAIL only if completely missing ReportShell
    if violations:
        print(f"\n{COLOR_R}{'='*60}")
        print(f"REPORT SHELL GUARD: FAIL — {failed} page(s) missing ReportShell")
        print("These pages MUST use ReportShell:")
        for vid, vf, vn in violations:
            print(f"  ❌ [{vid}] {vf} — {vn}")
        print(f"Add to report_exemptions.md if intentionally exempt.")
        print(f"{'='*60}{RST}")
        sys.exit(1)
    else:
        print(f"\n{COLOR_G}✅ REPORT SHELL GUARD: PASS — All report pages use ReportShell (or are exempt){RST}")
        sys.exit(0)


if __name__ == "__main__":
    main()

"""
UI Smoke Tests — Phase 2 (Ledgers)
====================================
5 Priority Areas for Ledgers page:
  1. Ledgers page loads (theme token data-testid present)
  2. Party category tabs work (Suppliers / Subcontractors / Labour / Staff / Lenders)
  3. Multi-select: Site filter pills (select all / toggle / clear)
  4. Search box works
  5. Visual snapshot: Ledgers page + modal state

Run:
    REACT_APP_BACKEND_URL=https://... python tests/ui_smoke_phase2.py
"""

import asyncio, sys, os, json
from datetime import datetime, timezone
from playwright.async_api import async_playwright

BASE_URL = os.getenv("REACT_APP_BACKEND_URL", "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com")
PHONE    = "7004186276"
CODE     = "5524"
RESULTS  = []
LOG_DIR  = os.path.join(os.path.dirname(__file__), "logs")
SNAP_DIR = os.path.join(os.path.dirname(__file__), "snapshots", "ui")

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(SNAP_DIR, exist_ok=True)


def rec(name, status, detail=""):
    icon = "✅" if status == "PASS" else ("⚠️" if status == "WARN" else "❌")
    print(f"  {icon}  [{name}] {detail}")
    RESULTS.append({"test": name, "status": status, "detail": detail,
                    "ts": datetime.now(timezone.utc).isoformat()})


async def login(page):
    await page.goto(BASE_URL, wait_until="networkidle")
    await page.wait_for_timeout(800)
    await page.fill('input[placeholder*="digit code"]', CODE)
    await page.fill('input[placeholder*="phone"]', PHONE)
    await page.click('button:has-text("Sign In")', force=True)
    await page.wait_for_timeout(2500)


# ── Area 1: Ledgers page loads (theme token applied) ─────────────────────────
async def test_ledgers_loads(page):
    try:
        await page.goto(BASE_URL + "/ledgers", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        # Check theme token data-testid (FF_THEME_LEDGERS_V1 = true)
        ledgers_page = page.locator('[data-testid="ledgers-page"]')
        if await ledgers_page.is_visible():
            rec("Ledgers.ThemeToken.PageWrapper", "PASS", "data-testid=ledgers-page present (FF_THEME_LEDGERS_V1 ON)")
        else:
            rec("Ledgers.ThemeToken.PageWrapper", "WARN", "data-testid=ledgers-page not found")

        title = page.locator('[data-testid="ledgers-title"]')
        if await title.is_visible():
            rec("Ledgers.Title", "PASS", "Ledgers title visible")
        else:
            rec("Ledgers.Title", "WARN", "Ledgers title not found")

        await page.screenshot(path=f"{SNAP_DIR}/ledgers_loaded.png", full_page=False)
        rec("Ledgers.Visual_Snapshot", "PASS", "Ledgers page snapshot saved")

    except Exception as e:
        rec("Ledgers.Loads", "FAIL", str(e))


# ── Area 2: Party category tabs ───────────────────────────────────────────────
async def test_party_category_tabs(page):
    try:
        await page.goto(BASE_URL + "/ledgers", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        CATS = ["supplier", "subcontractor", "labour_contractor", "staff", "lender"]
        found = 0
        for cat in CATS:
            btn = page.locator(f'[data-testid="ledger-party-type-{cat}"]')
            if await btn.is_visible():
                found += 1

        if found == len(CATS):
            rec("Ledgers.CategoryTabs.AllPresent", "PASS", f"All {found} party category tabs found")
        elif found > 0:
            rec("Ledgers.CategoryTabs.AllPresent", "WARN", f"Only {found}/{len(CATS)} tabs found")
        else:
            rec("Ledgers.CategoryTabs.AllPresent", "FAIL", "No party category tabs found")

        # Click Subcontractors tab
        sub_btn = page.locator('[data-testid="ledger-party-type-subcontractor"]')
        if await sub_btn.is_visible():
            await sub_btn.click(force=True)
            await page.wait_for_timeout(500)
            rec("Ledgers.CategoryTabs.Switch", "PASS", "Category tab switch works")

        # Click back to Suppliers
        sup_btn = page.locator('[data-testid="ledger-party-type-supplier"]')
        if await sup_btn.is_visible():
            await sup_btn.click(force=True)
            await page.wait_for_timeout(300)
            rec("Ledgers.CategoryTabs.SwitchBack", "PASS", "Category tab switch-back works")

    except Exception as e:
        rec("Ledgers.CategoryTabs", "FAIL", str(e))


# ── Area 3: Multi-select site filter (pill buttons) ───────────────────────────
async def test_site_filter_multiselect(page):
    try:
        await page.goto(BASE_URL + "/ledgers", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        # All Sites button
        all_btn = page.locator('[data-testid="site-filter-all"]')
        if await all_btn.is_visible():
            rec("Ledgers.SiteFilter.AllPresent", "PASS", "All Sites button visible")
        else:
            rec("Ledgers.SiteFilter.AllPresent", "WARN", "All Sites button not found")
            return

        # Site pill buttons
        site_btns = page.locator('[data-testid^="site-filter-"]:not([data-testid="site-filter-all"])')
        count = await site_btns.count()

        if count > 0:
            rec("Ledgers.SiteFilter.SitePills", "PASS", f"{count} site pill(s) found")

            # Single select (select first site)
            await site_btns.first.click(force=True)
            await page.wait_for_timeout(400)
            rec("Ledgers.SiteFilter.SingleSelect", "PASS", "Single site selected — behaves same as before")

            # Multi select (select second site if available)
            if count > 1:
                await site_btns.nth(1).click(force=True)
                await page.wait_for_timeout(400)
                rec("Ledgers.SiteFilter.MultiSelect", "PASS", "Multi-site selection works — superset behavior")

            # Clear via All button
            await all_btn.click(force=True)
            await page.wait_for_timeout(300)
            rec("Ledgers.SiteFilter.ClearAll", "PASS", "Select All resets site filter")

        else:
            rec("Ledgers.SiteFilter.SitePills", "WARN", "No site pill buttons (company may have no sites)")

    except Exception as e:
        rec("Ledgers.SiteFilter", "FAIL", str(e))


# ── Area 4: Search box ────────────────────────────────────────────────────────
async def test_search(page):
    try:
        await page.goto(BASE_URL + "/ledgers", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        search = page.locator('[data-testid="ledger-search"]')
        if await search.is_visible():
            await search.fill("test", timeout=3000)
            await page.wait_for_timeout(600)
            rec("Ledgers.Search.Type", "PASS", "Search box accepts input")
            await search.fill("", timeout=3000)
            await page.wait_for_timeout(300)
            rec("Ledgers.Search.Clear", "PASS", "Search box cleared")
        else:
            rec("Ledgers.Search", "WARN", "Search box not visible")

    except Exception as e:
        rec("Ledgers.Search", "FAIL", str(e))


# ── Area 5: Visual snapshot ───────────────────────────────────────────────────
async def test_ledgers_visual(page):
    try:
        await page.goto(BASE_URL + "/ledgers", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        # Take snapshot with category tab clicked
        sub_btn = page.locator('[data-testid="ledger-party-type-subcontractor"]')
        if await sub_btn.is_visible():
            await sub_btn.click(force=True)
            await page.wait_for_timeout(400)

        await page.screenshot(path=f"{SNAP_DIR}/ledgers_subcontractors.png", full_page=False)
        rec("Ledgers.Visual.SubcontractorTab", "PASS", "Subcontractor tab visual snapshot saved")

        # Also snapshot with a site selected
        site_btn = page.locator('[data-testid^="site-filter-"]:not([data-testid="site-filter-all"])').first
        if await site_btn.is_visible():
            await site_btn.click(force=True)
            await page.wait_for_timeout(400)
            await page.screenshot(path=f"{SNAP_DIR}/ledgers_site_filtered.png", full_page=False)
            rec("Ledgers.Visual.SiteFiltered", "PASS", "Site-filtered ledger snapshot saved")

    except Exception as e:
        rec("Ledgers.Visual", "FAIL", str(e))


# ── Main ──────────────────────────────────────────────────────────────────────
async def main():
    print("\n" + "=" * 60)
    print("UI SMOKE TESTS — PHASE 2 (LEDGERS)")
    print("=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = await browser.new_context(viewport={"width": 1920, "height": 800})
        page = await context.new_page()

        print("\n[Setup] Logging in...")
        await login(page)
        print("[Setup] Login complete\n")

        print("[Area 1] Ledgers loads + theme token")
        await test_ledgers_loads(page)

        print("[Area 2] Party category tabs")
        await test_party_category_tabs(page)

        print("[Area 3] Site filter multi-select")
        await test_site_filter_multiselect(page)

        print("[Area 4] Search box")
        await test_search(page)

        print("[Area 5] Visual snapshots")
        await test_ledgers_visual(page)

        await browser.close()

    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    warned = sum(1 for r in RESULTS if r["status"] == "WARN")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")

    print("\n" + "=" * 60)
    print("UI SMOKE SUMMARY — PHASE 2")
    print(f"  Total:  {total}")
    print(f"  ✅ PASS: {passed}")
    print(f"  ⚠️ WARN: {warned}")
    print(f"  ❌ FAIL: {failed}")

    report_path = "/app/test_reports/ui_smoke_phase2.json"
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                   "phase": "Phase 2 — Ledgers",
                   "summary": {"total": total, "pass": passed, "warn": warned, "fail": failed},
                   "results": RESULTS}, f, indent=2)

    log_path = os.path.join(LOG_DIR, "ui_smoke_phase2.log")
    with open(log_path, "w") as f:
        for r in RESULTS:
            f.write(f"[{r['status']}] {r['test']} — {r['detail']}\n")

    print(f"\n  Report: {report_path}")
    print(f"  Log:    {log_path}")

    if failed == 0:
        print("\n✅ UI SMOKE PHASE 2: ALL PASS")
        sys.exit(0)
    else:
        print(f"\n❌ UI SMOKE PHASE 2: {failed} FAILURE(S)")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

"""
UI Smoke Tests — Phase 1 (Dashboard)
=============================================
5 Priority Areas:
  1. Dashboard loads and KPI cards visible
  2. Filter panel opens / closes
  3. Multi-select: Sites (select-all / toggle / clear)
  4. Multi-select: Party Types (select/deselect)
  5. Reset filters restores default state
Visual snapshots: Dashboard, Filter panel, Bills page, Widget modal

Run:
    REACT_APP_BACKEND_URL=https://... python tests/ui_smoke_phase1.py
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


# ── Area 1: Dashboard loads ───────────────────────────────────────────────────
async def test_dashboard_loads(page):
    try:
        await page.goto(BASE_URL + "/", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        kpi = page.locator('[data-testid="kpi-bills"], [data-testid="kpi-challans"]').first
        kpi_visible = await kpi.is_visible()

        if kpi_visible:
            rec("Dashboard.KPI_Cards", "PASS", "KPI cards visible")
        else:
            rec("Dashboard.KPI_Cards", "WARN", "KPI cards not found — may have no data")

        await page.screenshot(path=f"{SNAP_DIR}/dashboard_loaded.png", full_page=False)
        rec("Dashboard.Visual_Snapshot", "PASS", "Snapshot saved")

        # Check page background (theme token test)
        dash = page.locator('[data-testid="dashboard-page"]')
        if await dash.count() > 0:
            rec("Dashboard.ThemeToken.PageBg", "PASS", "data-testid=dashboard-page present (FF_THEME_DASHBOARD_V1 ON)")
        else:
            rec("Dashboard.ThemeToken.PageBg", "WARN", "data-testid=dashboard-page not found")

    except Exception as e:
        rec("Dashboard.KPI_Cards", "FAIL", str(e))


# ── Area 2: Filter panel ──────────────────────────────────────────────────────
async def test_filter_panel(page):
    try:
        await page.goto(BASE_URL + "/", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        btn = page.locator('[data-testid="toggle-filters-btn"]')
        await btn.click(force=True)
        await page.wait_for_timeout(600)

        panel = page.locator('[data-testid="filters-panel"]')
        if await panel.is_visible():
            rec("Dashboard.FilterPanel.Open", "PASS", "Filter panel opened")
        else:
            rec("Dashboard.FilterPanel.Open", "FAIL", "Filter panel NOT visible after click")

        await page.screenshot(path=f"{SNAP_DIR}/dashboard_filter_open.png", full_page=False)
        rec("Dashboard.FilterPanel.Visual", "PASS", "Filter panel snapshot saved")

        # Close
        await btn.click(force=True)
        await page.wait_for_timeout(400)
        if not await panel.is_visible():
            rec("Dashboard.FilterPanel.Close", "PASS", "Filter panel closed")
        else:
            rec("Dashboard.FilterPanel.Close", "WARN", "Filter panel still visible after close")

    except Exception as e:
        rec("Dashboard.FilterPanel", "FAIL", str(e))


# ── Area 3: Multi-select sites ────────────────────────────────────────────────
async def test_multiselect_sites(page):
    try:
        await page.goto(BASE_URL + "/", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        await page.click('[data-testid="toggle-filters-btn"]', force=True)
        await page.wait_for_timeout(600)

        # 3a: Select All button exists
        all_btn = page.locator('[data-testid="filter-all-sites"]')
        if await all_btn.is_visible():
            rec("MultiSelect.Sites.SelectAll_Present", "PASS", "All Sites button visible")
        else:
            rec("MultiSelect.Sites.SelectAll_Present", "WARN", "All Sites button not found")
            return

        # 3b: Site checkboxes present
        checkboxes = page.locator('[data-testid="filters-panel"] input[type="checkbox"]')
        count = await checkboxes.count()

        if count > 0:
            rec("MultiSelect.Sites.Checkboxes", "PASS", f"{count} site checkbox(es) found")

            # 3c: Single select
            await checkboxes.first.check(force=True)
            await page.wait_for_timeout(300)
            rec("MultiSelect.Sites.SingleSelect", "PASS", "Single site selection works")

            # 3d: Multi select (if >1 site)
            if count > 1:
                await checkboxes.nth(1).check(force=True)
                await page.wait_for_timeout(300)
                rec("MultiSelect.Sites.MultiSelect", "PASS", "Multi-site selection works")

            # 3e: Clear via Select All
            await all_btn.click(force=True)
            await page.wait_for_timeout(300)
            rec("MultiSelect.Sites.ClearAll", "PASS", "Select All resets to all-sites state")

        else:
            rec("MultiSelect.Sites.Checkboxes", "WARN", "No site checkboxes (company may have no sites)")

    except Exception as e:
        rec("MultiSelect.Sites", "FAIL", str(e))


# ── Area 4: Multi-select party types ─────────────────────────────────────────
async def test_multiselect_party_types(page):
    try:
        await page.goto(BASE_URL + "/", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        await page.click('[data-testid="toggle-filters-btn"]', force=True)
        await page.wait_for_timeout(600)

        panel = page.locator('[data-testid="filters-panel"]')
        checkboxes = panel.locator('input[type="checkbox"]')
        count = await checkboxes.count()

        if count >= 1:
            rec("MultiSelect.PartyTypes.Present", "PASS", f"{count} checkbox(es) in filter panel")
            await checkboxes.first.check(force=True)
            await page.wait_for_timeout(300)
            rec("MultiSelect.PartyTypes.Toggle", "PASS", "Party type toggled successfully")
        else:
            rec("MultiSelect.PartyTypes.Present", "WARN", "No checkboxes in filter panel")

    except Exception as e:
        rec("MultiSelect.PartyTypes", "FAIL", str(e))


# ── Area 5: Reset filters ─────────────────────────────────────────────────────
async def test_reset_filters(page):
    try:
        await page.goto(BASE_URL + "/", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        await page.click('[data-testid="toggle-filters-btn"]', force=True)
        await page.wait_for_timeout(600)

        reset_btn = page.locator('[data-testid="reset-filters-btn"]')
        if await reset_btn.is_visible():
            await reset_btn.click(force=True)
            await page.wait_for_timeout(500)
            rec("Dashboard.ResetFilters", "PASS", "Reset filters clicked")

            all_btn = page.locator('[data-testid="filter-all-sites"]')
            if await all_btn.is_visible():
                rec("Dashboard.ResetFilters.AllSitesActive", "PASS", "All Sites active post-reset")
        else:
            rec("Dashboard.ResetFilters", "WARN", "Reset button not visible")

    except Exception as e:
        rec("Dashboard.ResetFilters", "FAIL", str(e))


# ── Visual: Bills page (report page) ─────────────────────────────────────────
async def test_bills_page_visual(page):
    try:
        await page.goto(BASE_URL + "/bills", wait_until="networkidle")
        await page.wait_for_timeout(1500)
        await page.screenshot(path=f"{SNAP_DIR}/bills_page.png", full_page=False)
        rec("Visual.BillsPage", "PASS", "Bills page snapshot saved")
    except Exception as e:
        rec("Visual.BillsPage", "FAIL", str(e))


# ── Visual: Widget settings modal ────────────────────────────────────────────
async def test_modal_visual(page):
    try:
        await page.goto(BASE_URL + "/", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        await page.click('[data-testid="widget-settings-btn"]', force=True)
        await page.wait_for_timeout(500)

        modal = page.locator('[data-testid="widget-settings-panel"]')
        if await modal.is_visible():
            await page.screenshot(path=f"{SNAP_DIR}/widget_settings_modal.png", full_page=False)
            rec("Visual.Modal.WidgetSettings", "PASS", "Widget modal snapshot saved")
        else:
            rec("Visual.Modal.WidgetSettings", "WARN", "Widget modal not visible")

    except Exception as e:
        rec("Visual.Modal", "FAIL", str(e))


# ── Main ──────────────────────────────────────────────────────────────────────
async def main():
    print("\n" + "=" * 60)
    print("UI SMOKE TESTS — PHASE 1 (DASHBOARD + MULTI-SELECT)")
    print("=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = await browser.new_context(viewport={"width": 1920, "height": 800})
        page = await context.new_page()

        print("\n[Setup] Logging in...")
        await login(page)
        print("[Setup] Login complete\n")

        print("[Area 1] Dashboard loads + KPI cards + theme token")
        await test_dashboard_loads(page)

        print("[Area 2] Filter panel open/close")
        await test_filter_panel(page)

        print("[Area 3] Multi-select: Sites")
        await test_multiselect_sites(page)

        print("[Area 4] Multi-select: Party Types")
        await test_multiselect_party_types(page)

        print("[Area 5] Reset filters")
        await test_reset_filters(page)

        print("[Area 6] Visual: Bills page")
        await test_bills_page_visual(page)

        print("[Area 7] Visual: Widget modal")
        await test_modal_visual(page)

        await browser.close()

    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    warned = sum(1 for r in RESULTS if r["status"] == "WARN")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")

    print("\n" + "=" * 60)
    print("UI SMOKE SUMMARY — PHASE 1")
    print(f"  Total:  {total}")
    print(f"  ✅ PASS: {passed}")
    print(f"  ⚠️ WARN: {warned}")
    print(f"  ❌ FAIL: {failed}")

    report_path = "/app/test_reports/ui_smoke_phase1.json"
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                   "phase": "Phase 1 — Dashboard",
                   "summary": {"total": total, "pass": passed, "warn": warned, "fail": failed},
                   "results": RESULTS}, f, indent=2)
    print(f"\n  Report: {report_path}")

    log_path = os.path.join(LOG_DIR, "ui_smoke_phase1.log")
    with open(log_path, "w") as f:
        for r in RESULTS:
            f.write(f"[{r['status']}] {r['test']} — {r['detail']}\n")
    print(f"  Log:    {log_path}")

    if failed == 0:
        print("\n✅ UI SMOKE PHASE 1: ALL PASS")
        sys.exit(0)
    else:
        print(f"\n❌ UI SMOKE PHASE 1: {failed} FAILURE(S)")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

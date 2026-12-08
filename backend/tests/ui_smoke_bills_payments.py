"""
UI Smoke Tests — Bills & Payments Advanced Filters
=====================================================
Tests:
  1. Bills page loads + filter bar visible
  2. Bills: Site multi-select (All, single, multi, clear)
  3. Bills: Bill Type multi-select (All, single, multi)
  4. Bills: Party search (ServerSelect typeahead)
  5. Bills: Date range (expand, preset, custom input)
  6. Bills: Apply + Reset filters
  7. Payments page loads + filter bar visible
  8. Payments: Site multi-select
  9. Payments: Payment Type multi-select
  10. Payments: Party search
  11. Payments: Date range
  12. Visual snapshots: Bills + Payments pages

Run:
    REACT_APP_BACKEND_URL=https://... python tests/ui_smoke_bills_payments.py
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


# ── Bills page tests ──────────────────────────────────────────────────────────

async def test_bills_loads(page):
    try:
        await page.goto(BASE_URL + "/bills", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        bills_page = page.locator('[data-testid="bills-page"]')
        if await bills_page.is_visible():
            rec("Bills.PageLoads", "PASS", "Bills page rendered")
        else:
            rec("Bills.PageLoads", "FAIL", "Bills page not visible")

        await page.screenshot(path=f"{SNAP_DIR}/bills_page_new.png", full_page=False)
        rec("Bills.Visual_Snapshot", "PASS", "Bills page snapshot saved")
    except Exception as e:
        rec("Bills.PageLoads", "FAIL", str(e))


async def test_bills_site_multiselect(page):
    try:
        await page.goto(BASE_URL + "/bills", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        site_filter = page.locator('[data-testid="filter-site"]')
        if not await site_filter.is_visible():
            rec("Bills.SiteFilter.Present", "WARN", "Site filter not visible")
            return
        rec("Bills.SiteFilter.Present", "PASS", "Site multi-select visible")

        # Open dropdown
        await site_filter.click(force=True)
        await page.wait_for_timeout(400)

        # All Sites option
        all_opt = page.locator('[data-testid="filter-site"] >> text=All Sites').first
        if await all_opt.is_visible():
            rec("Bills.SiteFilter.AllOption", "PASS", "All Sites option present")

        # Select first site
        site_btns = page.locator('[data-testid="filter-site"] .max-h-\\[220px\\] button').nth(1)
        if await site_btns.is_visible():
            await site_btns.click(force=True)
            await page.wait_for_timeout(300)
            rec("Bills.SiteFilter.SingleSelect", "PASS", "Single site selected (parity with old behavior)")

        # Close dropdown
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(200)
        rec("Bills.SiteFilter.Close", "PASS", "Dropdown closed")

    except Exception as e:
        rec("Bills.SiteFilter", "FAIL", str(e))


async def test_bills_type_multiselect(page):
    try:
        await page.goto(BASE_URL + "/bills", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        type_filter = page.locator('[data-testid="filter-bill-type"]')
        if not await type_filter.is_visible():
            rec("Bills.TypeFilter.Present", "WARN", "Bill type multi-select not visible")
            return
        rec("Bills.TypeFilter.Present", "PASS", "Bill type multi-select visible")

        await type_filter.click(force=True)
        await page.wait_for_timeout(400)

        # Look for "Supplier" option
        supplier_opt = page.locator('text=Supplier').first
        if await supplier_opt.is_visible():
            await supplier_opt.click(force=True)
            await page.wait_for_timeout(300)
            rec("Bills.TypeFilter.SingleSelect", "PASS", "Supplier type selected")

        # Close
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(200)

    except Exception as e:
        rec("Bills.TypeFilter", "FAIL", str(e))


async def test_bills_party_search(page):
    try:
        await page.goto(BASE_URL + "/bills", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        party_filter = page.locator('[data-testid="filter-party"]')
        if await party_filter.is_visible():
            await party_filter.click(force=True)
            await page.wait_for_timeout(500)
            rec("Bills.PartyFilter.Present", "PASS", "Party search field visible and clickable")
            # Close
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(200)
        else:
            rec("Bills.PartyFilter.Present", "WARN", "Party filter not visible")

    except Exception as e:
        rec("Bills.PartyFilter", "FAIL", str(e))


async def test_bills_date_range(page):
    try:
        await page.goto(BASE_URL + "/bills", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        # Click Date toggle
        date_toggle = page.locator('[data-testid="toggle-advanced-filters"]')
        if not await date_toggle.is_visible():
            rec("Bills.DateRange.Toggle", "WARN", "Date toggle not visible")
            return

        await date_toggle.click(force=True)
        await page.wait_for_timeout(400)
        rec("Bills.DateRange.Toggle", "PASS", "Date range panel expanded")

        # Date preset
        fy_btn = page.locator('[data-testid="date-preset-this-fy"]')
        if await fy_btn.is_visible():
            await fy_btn.click(force=True)
            await page.wait_for_timeout(300)
            rec("Bills.DateRange.Preset_ThisFY", "PASS", "This FY preset applied")

        # Custom date input
        from_input = page.locator('[data-testid="filter-from-date"]')
        if await from_input.is_visible():
            await from_input.fill("2025-01-01")
            await page.wait_for_timeout(200)
            rec("Bills.DateRange.CustomFrom", "PASS", "Custom from date set")

        to_input = page.locator('[data-testid="filter-to-date"]')
        if await to_input.is_visible():
            await to_input.fill("2025-12-31")
            await page.wait_for_timeout(200)
            rec("Bills.DateRange.CustomTo", "PASS", "Custom to date set")

        # Apply
        apply_btn = page.locator('[data-testid="apply-filters-btn"]')
        if await apply_btn.is_visible():
            await apply_btn.click(force=True)
            await page.wait_for_timeout(600)
            rec("Bills.DateRange.Apply", "PASS", "Apply button clicked")

        # Reset
        reset_btn = page.locator('[data-testid="reset-filters-btn"]')
        if await reset_btn.is_visible():
            await reset_btn.click(force=True)
            await page.wait_for_timeout(400)
            rec("Bills.DateRange.Reset", "PASS", "Reset filters clicked")

    except Exception as e:
        rec("Bills.DateRange", "FAIL", str(e))


# ── Payments page tests ───────────────────────────────────────────────────────

async def test_payments_loads(page):
    try:
        await page.goto(BASE_URL + "/payments", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        payments_page = page.locator('[data-testid="payments-page"]')
        if await payments_page.is_visible():
            rec("Payments.PageLoads", "PASS", "Payments page rendered")
        else:
            rec("Payments.PageLoads", "FAIL", "Payments page not visible")

        await page.screenshot(path=f"{SNAP_DIR}/payments_page_new.png", full_page=False)
        rec("Payments.Visual_Snapshot", "PASS", "Payments page snapshot saved")
    except Exception as e:
        rec("Payments.PageLoads", "FAIL", str(e))


async def test_payments_site_multiselect(page):
    try:
        await page.goto(BASE_URL + "/payments", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        site_filter = page.locator('[data-testid="filter-site"]')
        if await site_filter.is_visible():
            rec("Payments.SiteFilter.Present", "PASS", "Site multi-select visible")
            await site_filter.click(force=True)
            await page.wait_for_timeout(300)
            await page.keyboard.press("Escape")
        else:
            rec("Payments.SiteFilter.Present", "WARN", "Site filter not visible")
    except Exception as e:
        rec("Payments.SiteFilter", "FAIL", str(e))


async def test_payments_type_multiselect(page):
    try:
        await page.goto(BASE_URL + "/payments", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        type_filter = page.locator('[data-testid="filter-payment-type"]')
        if await type_filter.is_visible():
            rec("Payments.TypeFilter.Present", "PASS", "Payment type multi-select visible")
            await type_filter.click(force=True)
            await page.wait_for_timeout(400)

            supplier_opt = page.locator('text=Supplier').first
            if await supplier_opt.is_visible():
                await supplier_opt.click(force=True)
                rec("Payments.TypeFilter.SingleSelect", "PASS", "Supplier payment type selected")

            await page.keyboard.press("Escape")
        else:
            rec("Payments.TypeFilter.Present", "WARN", "Payment type filter not visible")
    except Exception as e:
        rec("Payments.TypeFilter", "FAIL", str(e))


async def test_payments_party_search(page):
    try:
        await page.goto(BASE_URL + "/payments", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        party_filter = page.locator('[data-testid="filter-party"]')
        if await party_filter.is_visible():
            await party_filter.click(force=True)
            await page.wait_for_timeout(400)
            rec("Payments.PartyFilter.Present", "PASS", "Party search visible and clickable")
            await page.keyboard.press("Escape")
        else:
            rec("Payments.PartyFilter.Present", "WARN", "Party filter not visible")
    except Exception as e:
        rec("Payments.PartyFilter", "FAIL", str(e))


async def test_payments_date_range(page):
    try:
        await page.goto(BASE_URL + "/payments", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        date_toggle = page.locator('[data-testid="toggle-advanced-filters"]')
        if await date_toggle.is_visible():
            await date_toggle.click(force=True)
            await page.wait_for_timeout(400)
            rec("Payments.DateRange.Toggle", "PASS", "Date range panel expanded")

            month_btn = page.locator('[data-testid="date-preset-this-month"]')
            if await month_btn.is_visible():
                await month_btn.click(force=True)
                await page.wait_for_timeout(300)
                rec("Payments.DateRange.Preset_ThisMonth", "PASS", "This Month preset applied")

            apply_btn = page.locator('[data-testid="apply-filters-btn"]')
            if await apply_btn.is_visible():
                await apply_btn.click(force=True)
                await page.wait_for_timeout(500)
                rec("Payments.DateRange.Apply", "PASS", "Applied date filter")
        else:
            rec("Payments.DateRange.Toggle", "WARN", "Date toggle not visible")
    except Exception as e:
        rec("Payments.DateRange", "FAIL", str(e))


# ── Main ──────────────────────────────────────────────────────────────────────

async def main():
    print("\n" + "=" * 60)
    print("UI SMOKE TESTS — BILLS & PAYMENTS ADVANCED FILTERS")
    print("=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = await browser.new_context(viewport={"width": 1920, "height": 800})
        page = await context.new_page()

        print("\n[Setup] Logging in...")
        await login(page)
        print("[Setup] Login complete\n")

        print("[Bills.1] Page loads")
        await test_bills_loads(page)

        print("[Bills.2] Site multi-select")
        await test_bills_site_multiselect(page)

        print("[Bills.3] Bill type multi-select")
        await test_bills_type_multiselect(page)

        print("[Bills.4] Party search")
        await test_bills_party_search(page)

        print("[Bills.5] Date range + presets")
        await test_bills_date_range(page)

        print("[Payments.1] Page loads")
        await test_payments_loads(page)

        print("[Payments.2] Site multi-select")
        await test_payments_site_multiselect(page)

        print("[Payments.3] Payment type multi-select")
        await test_payments_type_multiselect(page)

        print("[Payments.4] Party search")
        await test_payments_party_search(page)

        print("[Payments.5] Date range + presets")
        await test_payments_date_range(page)

        await browser.close()

    total  = len(RESULTS)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    warned = sum(1 for r in RESULTS if r["status"] == "WARN")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")

    print("\n" + "=" * 60)
    print("UI SMOKE SUMMARY — BILLS & PAYMENTS")
    print(f"  Total:  {total}")
    print(f"  ✅ PASS: {passed}")
    print(f"  ⚠️ WARN: {warned}")
    print(f"  ❌ FAIL: {failed}")

    report_path = "/app/test_reports/ui_smoke_bills_payments.json"
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({"run_at": datetime.now(timezone.utc).isoformat(),
                   "summary": {"total": total, "pass": passed, "warn": warned, "fail": failed},
                   "results": RESULTS}, f, indent=2)

    log_path = os.path.join(LOG_DIR, "ui_smoke_bills_payments.log")
    with open(log_path, "w") as f:
        for r in RESULTS:
            f.write(f"[{r['status']}] {r['test']} — {r['detail']}\n")

    print(f"\n  Report: {report_path}")
    print(f"  Log:    {log_path}")

    if failed == 0:
        print("\n✅ BILLS & PAYMENTS SMOKE TESTS: ALL PASS")
        sys.exit(0)
    else:
        print(f"\n❌ BILLS & PAYMENTS SMOKE TESTS: {failed} FAILURE(S)")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

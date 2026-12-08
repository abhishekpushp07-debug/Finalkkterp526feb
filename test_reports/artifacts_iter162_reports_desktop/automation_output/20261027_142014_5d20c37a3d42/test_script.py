async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print('Step 1: Desktop 1920x800 viewport set')

        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        print('Step 2: Logged in')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/p2', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="p2-reports-home"]', timeout=15000)
        print('Step 3: Opened P2 reports home')

        for i in range(1, 6):
            sel = f'[data-testid="p2-report-card-{i}"]'
            await page.wait_for_selector(sel, timeout=10000)
        print('Step 4: Verified p2-report-card-1..5 present')

        # Open receipts report card (3)
        await page.click('[data-testid="p2-report-card-3"]', force=True)
        await page.wait_for_selector('[data-testid="p2-report-detail"]', timeout=10000)
        await page.wait_for_selector('[data-testid="p2-report-filter-panel"]', timeout=10000)

        # Apply fixed date filter
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2026-02-28')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2000)

        await page.wait_for_selector('[data-testid="p2-report-result"]', timeout=12000)
        row_count_text = await page.text_content('[data-testid="p2-report-row-count"]')
        print(f'Step 5: Report result loaded: {row_count_text}')

        # Source links and export buttons availability
        source_links = await page.locator('[data-testid^="p2-report-source-"]').count()
        print(f'Step 6: Source links visible count = {source_links}')

        await page.click('[data-testid="p2-report-export-excel"]', force=True)
        await page.wait_for_timeout(700)
        await page.click('[data-testid="p2-report-export-pdf"]', force=True)
        await page.wait_for_timeout(700)
        print('Step 7: Triggered Excel and PDF exports')

        # Overflow guard at desktop
        overflow = await page.evaluate("""() => ({
          docScroll: document.documentElement.scrollWidth,
          win: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step 8: Desktop overflow check = {overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter162_reports_desktop/automation_output/20261027_142014_5d20c37a3d42/p2_reports_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f'UI desktop reports test failure: {str(e)}')


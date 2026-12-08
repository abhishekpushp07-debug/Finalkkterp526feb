async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print('Step 1: Mobile viewport 390x844 set')

        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        print('Step 2: Logged in on mobile')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/p2', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="p2-reports-home"]', timeout=15000)
        print('Step 3: Opened P2 reports mobile')

        # Verify card selectors 1..5 exist
        for i in range(1, 6):
            await page.wait_for_selector(f'[data-testid="p2-report-card-{i}"]', timeout=10000)
        print('Step 4: Report cards visible on mobile')

        await page.click('[data-testid="p2-report-card-3"]', force=True)
        await page.wait_for_selector('[data-testid="p2-report-result"]', timeout=12000)
        print('Step 5: Opened report detail mobile')

        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.wait_for_timeout(300)
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2026-02-28')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(1500)

        overflow = await page.evaluate("""() => ({
          docScroll: document.documentElement.scrollWidth,
          win: window.innerWidth,
          body: document.body.scrollWidth,
          hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step 6: Mobile overflow = {overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter162_reports_mobile/automation_output/20261027_142122_88c785a3d882/p2_reports_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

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
        print(f'UI mobile reports test failure: {str(e)}')


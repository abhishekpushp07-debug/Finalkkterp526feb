async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        # Login
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print("Step 2: Login submitted")

        # /reports simple page
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=15000)
        print("Step 3: Simple reports home loaded")

        # Q02 via Suppliers section
        await page.click('[data-testid="section-suppliers"]', force=True)
        await page.wait_for_selector('[data-testid="simple-section-detail"]', timeout=10000)
        supplier_report = page.locator('[data-testid^="report-"]', has_text='Supplier Transactions').first
        await supplier_report.click(force=True)
        await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.fill('[data-testid="report-filter-from-date"]', '2028-02-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2028-02-29')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2200)
        await page.wait_for_selector('[data-testid="report-table"], [data-testid="source-position-report"], text=No data', timeout=12000)
        print("Step 4: Q02 supplier transactions loaded with date filter")

        # Q15 via People section
        await page.click('[data-testid="back-btn"]', force=True)
        await page.wait_for_selector('[data-testid="simple-section-detail"]', timeout=10000)
        await page.click('[data-testid="report-back-btn"]', force=True)
        await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=10000)
        await page.click('[data-testid="section-people"]', force=True)
        lender_report = page.locator('[data-testid^="report-"]', has_text='Lender Interest').first
        await lender_report.click(force=True)
        await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2026-12-31')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2500)
        await page.wait_for_selector('[data-testid="source-position-report"], [data-testid="report-table"], text=No data', timeout=12000)
        source_links = await page.locator('[data-testid$="-source-link"]').count()
        print(f"Step 5: Q15 lender-interest loaded; source links count={source_links}")

        # Advanced reports page check
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/advanced', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="reports-center-home"]', timeout=15000)
        await page.click('[data-testid="section-card-parties"]', force=True)
        await page.wait_for_selector('[data-testid="section-detail-view"]', timeout=12000)
        await page.click('[data-testid="report-card-41"]', force=True)
        await page.wait_for_selector('[data-testid="report-detail-view"]', timeout=12000)
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2028-12-31')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2200)
        await page.wait_for_selector('[data-testid="report-content"], [data-testid="source-position-report"], text=No data', timeout=12000)
        print("Step 6: Advanced report #41 loaded")

        # Detailed reports page check
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/detailed', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="detailed-reports-home"]', timeout=15000)
        await page.click('[data-testid="detailed-card-receipts"]', force=True)
        await page.wait_for_selector('[data-testid="detailed-report-filter-panel"]', timeout=12000)
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2028-12-31')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2200)
        print("Step 7: Detailed receipts loaded")

        # FD/BG reports page check
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="fdbg-reports-home"]', timeout=15000)
        await page.click('[data-testid="fdbg-report-card-1"]', force=True)
        await page.wait_for_selector('[data-testid="fdbg-report-detail"]', timeout=12000)
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2026-12-31')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2200)
        print("Step 8: FD/BG report detail loaded")

        # Legacy reports page + desktop screenshot
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old', wait_until='domcontentloaded')
        await page.wait_for_timeout(2000)
        await page.screenshot(path='/app/test_reports/artifacts_iter165_ui/automation_output/20261027_165321_8dc233e8784b/reports_old_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 9: Captured desktop screenshot")

        # Mobile viewport and overflow check screenshot
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old', wait_until='domcontentloaded')
        await page.wait_for_timeout(2000)
        overflow = await page.evaluate("""() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step 10: Mobile overflow check: {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter165_ui/automation_output/20261027_165321_8dc233e8784b/reports_old_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI flow test completed")
    except Exception as e:
        print(f"UI flow test failed: {str(e)}")

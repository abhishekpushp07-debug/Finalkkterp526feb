async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Viewport set: 1920x800")

        try:
            await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
            await page.fill('[data-testid="login-company-code"]', 'XX0000')
            await page.fill('[data-testid="login-phone"]', '1')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(2500)
            print("Login success")
        except Exception as e:
            print(f"Login step failed: {e}")

        try:
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
            await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=15000)
            await page.click('[data-testid="section-suppliers"]', force=True)
            await page.wait_for_selector('[data-testid="simple-section-detail"]', timeout=10000)
            await page.locator('[data-testid^="report-"]', has_text='Supplier Transactions').first.click(force=True)
            await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)
            await page.click('[data-testid="report-filter-date-toggle"]', force=True)
            await page.fill('[data-testid="report-filter-from-date"]', '2028-02-01')
            await page.fill('[data-testid="report-filter-to-date"]', '2028-02-29')
            await page.click('[data-testid="report-filter-apply"]', force=True)
            await page.wait_for_timeout(2500)
            if await page.locator('[data-testid="source-position-report"]').count() > 0:
                print("Q02 rendered SourcePositionReport")
            elif await page.locator('[data-testid="report-table"]').count() > 0:
                print("Q02 rendered table report")
            else:
                print("Q02 rendered fallback/empty state")
            print("Simple reports Q02 step passed")
        except Exception as e:
            print(f"Simple reports Q02 step failed: {e}")

        try:
            await page.click('[data-testid="back-btn"]', force=True)
            await page.wait_for_timeout(800)
            await page.click('[data-testid="report-back-btn"]', force=True)
            await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=10000)
            await page.click('[data-testid="section-people"]', force=True)
            await page.locator('[data-testid^="report-"]', has_text='Lender Interest').first.click(force=True)
            await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)
            await page.click('[data-testid="report-filter-date-toggle"]', force=True)
            await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
            await page.fill('[data-testid="report-filter-to-date"]', '2026-12-31')
            await page.click('[data-testid="report-filter-apply"]', force=True)
            await page.wait_for_timeout(2500)
            source_count = await page.locator('[data-testid="source-position-report"]').count()
            link_count = await page.locator('[data-testid$="-source-link"]').count()
            print(f"Q15 source report count={source_count}, source links={link_count}")
        except Exception as e:
            print(f"Simple reports Q15 step failed: {e}")

        try:
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/advanced', wait_until='domcontentloaded')
            await page.wait_for_selector('[data-testid="reports-center-home"]', timeout=15000)
            await page.click('[data-testid="section-card-parties"]', force=True)
            await page.wait_for_selector('[data-testid="section-detail-view"]', timeout=12000)
            await page.click('[data-testid="report-card-41"]', force=True)
            await page.wait_for_selector('[data-testid="report-detail-view"]', timeout=12000)
            await page.click('[data-testid="report-filter-apply"]', force=True)
            await page.wait_for_timeout(2000)
            print("Advanced report #41 loaded")
        except Exception as e:
            print(f"Advanced reports step failed: {e}")

        try:
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/detailed', wait_until='domcontentloaded')
            await page.wait_for_selector('[data-testid="detailed-reports-home"]', timeout=15000)
            await page.click('[data-testid="detailed-card-receipts"]', force=True)
            await page.wait_for_selector('[data-testid="detailed-report-filter-panel"]', timeout=12000)
            await page.click('[data-testid="report-filter-apply"]', force=True)
            await page.wait_for_timeout(2200)
            print("Detailed receipts loaded")
        except Exception as e:
            print(f"Detailed reports step failed: {e}")

        try:
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg', wait_until='domcontentloaded')
            await page.wait_for_selector('[data-testid="fdbg-reports-home"]', timeout=15000)
            await page.click('[data-testid="fdbg-report-card-1"]', force=True)
            await page.wait_for_selector('[data-testid="fdbg-report-detail"]', timeout=12000)
            await page.click('[data-testid="report-filter-apply"]', force=True)
            await page.wait_for_timeout(2200)
            print("FD/BG report loaded")
        except Exception as e:
            print(f"FD/BG step failed: {e}")

        try:
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old', wait_until='domcontentloaded')
            await page.wait_for_timeout(2000)
            await page.screenshot(path='/app/test_reports/artifacts_iter165_ui_retry/automation_output/20261027_165351_d2ea2d8c5b1f/reports_old_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
            print("Captured desktop screenshot")
        except Exception as e:
            print(f"Desktop screenshot step failed: {e}")

        try:
            await page.set_viewport_size({"width": 390, "height": 844})
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old', wait_until='domcontentloaded')
            await page.wait_for_timeout(2000)
            overflow = await page.evaluate("""() => ({
                scrollWidth: document.documentElement.scrollWidth,
                innerWidth: window.innerWidth,
                hasOverflow: document.documentElement.scrollWidth > window.innerWidth
            })""")
            print(f"Mobile overflow: {overflow}")
            await page.screenshot(path='/app/test_reports/artifacts_iter165_ui_retry/automation_output/20261027_165351_d2ea2d8c5b1f/reports_old_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        except Exception as e:
            print(f"Mobile screenshot/overflow step failed: {e}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI retry flow completed")
    except Exception as e:
        print(f"Global UI flow failure: {str(e)}")

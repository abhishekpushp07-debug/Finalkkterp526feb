async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Viewport set")
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1800)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/loan-interest', wait_until='domcontentloaded')
        await page.wait_for_timeout(1800)

        if await page.locator('[data-testid="page-access-denied"]').count() > 0:
            print('Source report page denied for owner')
        else:
            await page.fill('[data-testid="source-report-from"]', '2029-01-01')
            await page.fill('[data-testid="source-report-to"]', '2029-03-31')
            await page.click('[data-testid="source-report-apply"]', force=True)
            await page.wait_for_timeout(2500)

            if await page.locator('[data-testid="source-report-applied-period"]').count() > 0:
                period = await page.locator('[data-testid="source-report-applied-period"]').inner_text()
                print(f"Applied period: {period}")
            else:
                print('Applied period not rendered')

            if await page.locator('[data-testid="source-report-period_interest_cost"]').count() > 0:
                cost = await page.locator('[data-testid="source-report-period_interest_cost"]').inner_text()
                print(f"period_interest_cost={cost}")
            else:
                print('period_interest_cost metric missing')

            export_visible = await page.locator('[data-testid="source-report-export"]').count() > 0
            print(f"export_visible={export_visible}")

        await page.screenshot(path='/app/test_reports/artifacts_iter143_source_smoke_retry/automation_output/20261026_193448_af61d1f6bf03/source_report_loan_interest_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Owner source smoke failed: {str(e)}")

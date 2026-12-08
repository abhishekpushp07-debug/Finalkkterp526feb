async def run_test(page, output_dir, page_url):
    try:
        base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
        await page.set_viewport_size({"width": 390, "height": 844})
        if await page.locator('[data-testid="login-company-code"]').count() > 0:
            await page.fill('[data-testid="login-company-code"]', 'IT5105')
            await page.fill('[data-testid="login-phone"]', '9348751676')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_url('**/dashboard**', timeout=20000)
            await page.wait_for_timeout(1200)
        await page.goto(f"{base_url}/reports/site-transfers")
        await page.wait_for_timeout(1500)
        if await page.locator('[data-testid="st-report-home-grid"]').count() > 0:
            await page.locator('[data-testid^="st-report-card-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="report-content"]', timeout=20000)
        else:
            await page.wait_for_selector('[data-testid="report-content"]', timeout=20000)
        await page.wait_for_timeout(800)
        await page.screenshot(path='/app/test_reports/screenshots/iteration176_ui_mobile_fix2/automation_output/20261028_073718_ae50c3cf09e4/site_transfers_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Re-captured site transfer mobile report screenshot')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Mobile site transfer recapture failed: {str(e)}")

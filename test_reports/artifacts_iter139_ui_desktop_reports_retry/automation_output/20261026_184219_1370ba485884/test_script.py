async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('PASS: Owner login for reports retry')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports')
        await page.wait_for_timeout(1800)
        selector_found = 'none'
        for sel in ['[data-testid="reports-hub"]', '[data-testid="reports-title"]', '[data-testid="reports-center-home"]', '[data-testid="unknown-route-page"]']:
            if await page.locator(sel).count() > 0:
                selector_found = sel
                break
        print(f'INFO: reports route selector = {selector_found}')

        overflow = await page.evaluate("""() => ({
          body_scroll: document.body.scrollWidth,
          doc_scroll: document.documentElement.scrollWidth,
          viewport: window.innerWidth,
          has_overflow: (document.documentElement.scrollWidth - window.innerWidth) > 1
        })""")
        print(f"Desktop reports overflow check: {overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter139_ui_desktop_reports_retry/automation_output/20261026_184219_1370ba485884/desktop_reports_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print('PASS: Desktop reports screenshot captured')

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
        print(f'FAIL: Owner reports retry failed: {str(e)}')

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("STEP 1: Login as owner")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print("PASS: Owner login success")

        print("STEP 2: Salary slips page load and action controls")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=20000)
        slip_rows = await page.locator('[data-testid^="pay-btn-"]').count()
        print(f"INFO: Desktop pay button count = {slip_rows}")

        overflow = await page.evaluate("""() => ({
          body_scroll: document.body.scrollWidth,
          doc_scroll: document.documentElement.scrollWidth,
          viewport: window.innerWidth,
          has_overflow: (document.documentElement.scrollWidth - window.innerWidth) > 1
        })""")
        print(f"Desktop overflow check: {overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter139_ui_desktop/automation_output/20261026_184117_3e9d9edbe74b/desktop_salary_slips_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print("PASS: Desktop screenshot captured")

        print("STEP 3: Reports hub filters usable")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports')
        await page.wait_for_selector('[data-testid="reports-hub"]', timeout=20000)
        await page.fill('[data-testid="reports-hub-search"]', 'salary')
        await page.wait_for_timeout(500)
        print("PASS: Reports hub loaded and search input usable")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=15000)
        print("PASS: Logout success")

    except Exception as e:
        print(f"FAIL: Desktop UI flow failed: {str(e)}")

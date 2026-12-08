async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'JO2026')
        await page.fill('[data-testid="login-phone"]', '9000000201')
        await page.click('[data-testid="login-submit"]', force=True)
        print("Step 2: Login submitted")
        await page.wait_for_timeout(2500)
        await page.screenshot(path='/app/test_reports/artifacts_iter111/precheck/automation_output/20261026_052419_105f406c450e/desktop_dashboard.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 3: Desktop screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/dashboard', wait_until='domcontentloaded')
        await page.wait_for_timeout(2200)
        await page.screenshot(path='/app/test_reports/artifacts_iter111/precheck/automation_output/20261026_052419_105f406c450e/mobile_dashboard.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 4: Mobile dashboard screenshot captured")
        print("SUCCESS: UI load smoke passed")
    except Exception as e:
        print(f"FAIL: UI smoke failed - {str(e)}")

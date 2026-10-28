async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.wait_for_timeout(500)
        await page.wait_for_selector('[data-testid="login-company-code-input"]', timeout=15000)
        print("PASS: Login page loaded")
        await page.screenshot(path="/app/test_reports/screenshots/iteration176_precheck/automation_output/20261028_093159_75adcb9cb7d0/full175_precheck_login.jpeg", type="jpeg", quality=40, full_page=False)
        print("PASS: Screenshot captured")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"FAIL: Frontend load check failed: {str(e)}")

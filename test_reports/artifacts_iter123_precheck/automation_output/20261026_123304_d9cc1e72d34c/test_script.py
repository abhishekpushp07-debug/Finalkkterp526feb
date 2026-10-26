async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Set viewport to 1920x800")
        await page.wait_for_timeout(1200)
        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        print("Step 2: Login page loaded")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter123_precheck/automation_output/20261026_123304_d9cc1e72d34c/login_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3: Desktop screenshot captured")
    except Exception as e:
        print(f"Desktop precheck failed: {str(e)}")

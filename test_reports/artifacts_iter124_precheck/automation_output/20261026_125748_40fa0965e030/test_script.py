async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Set desktop viewport")

        await page.wait_for_timeout(1000)
        await page.wait_for_selector('[data-testid="login-company-code-input"]', timeout=15000)
        await page.wait_for_selector('[data-testid="login-phone-input"]', timeout=15000)
        print("Step 2: Login form loaded")

        await page.screenshot(path="/app/test_reports/artifacts_iter124_precheck/automation_output/20261026_125748_40fa0965e030/login_desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3: Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Frontend precheck PASS")
    except Exception as e:
        print(f"Frontend precheck FAIL: {str(e)}")

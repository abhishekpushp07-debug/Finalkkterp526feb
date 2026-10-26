async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("STEP: viewport set")

        await page.wait_for_timeout(800)
        await page.wait_for_selector('[data-testid="company-code-input"]', timeout=15000)
        await page.wait_for_selector('[data-testid="phone-input"]', timeout=15000)
        print("STEP: login form fields visible")

        await page.screenshot(path="/app/test_reports/artifacts_iter142_precheck/automation_output/20261026_190856_a2947a373fde/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("STEP: screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("SUCCESS: precheck complete")
    except Exception as e:
        print(f"FAIL: precheck failed - {str(e)}")

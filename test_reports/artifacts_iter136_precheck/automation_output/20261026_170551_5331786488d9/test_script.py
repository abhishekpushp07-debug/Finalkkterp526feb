async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type} {msg.text}"))
        await page.wait_for_timeout(500)
        print("Step 1: Opening app root")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Step 1 PASS: Login form visible")

        await page.screenshot(path="/app/test_reports/artifacts_iter136_precheck/automation_output/20261026_170551_5331786488d9/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 2 PASS: Captured root load screenshot")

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
        print(f"FAIL: UI precheck failed: {str(e)}")

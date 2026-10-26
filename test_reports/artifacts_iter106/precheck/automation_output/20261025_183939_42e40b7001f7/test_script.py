async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Opened live login page")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        print("Step 2: Login form visible")

        code_input = page.locator('[data-testid="login-company-code"]')
        await code_input.wait_for(timeout=10000)
        maxlength = await code_input.get_attribute('maxlength')
        print(f"Step 3: login-company-code maxlength={maxlength}")

        scripts = await page.evaluate("""() => Array.from(document.querySelectorAll('script[src]')).map(s => s.getAttribute('src'))""")
        print(f"Step 4: Script assets count={len(scripts)}")
        for src in scripts:
            if src and 'main.' in src and '.js' in src:
                print(f"Main bundle: {src}")

        await page.screenshot(path='/app/test_reports/artifacts_iter106/precheck/automation_output/20261025_183939_42e40b7001f7/live_login_desktop.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 5: Captured desktop screenshot")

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
        print(f"Test failed: {str(e)}")

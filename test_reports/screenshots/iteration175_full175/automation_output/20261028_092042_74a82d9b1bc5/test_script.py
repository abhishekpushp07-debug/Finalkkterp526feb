async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        title = await page.title()
        print(f"Page title: {title}")

        # Check login form presence using likely test ids first
        possible_selectors = [
            '[data-testid="company-code-input"]',
            '[data-testid="phone-input"]',
            '[data-testid="login-form-submit-button"]',
            'input[placeholder*="Company"]',
            'input[placeholder*="Phone"]'
        ]
        found_any = False
        for sel in possible_selectors:
            if await page.locator(sel).count() > 0:
                print(f"Found selector: {sel}")
                found_any = True

        if not found_any:
            print("Login selectors not found with expected patterns")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/screenshots/iteration175_full175/automation_output/20261028_092042_74a82d9b1bc5/home_load.jpeg", type="jpeg", quality=40, full_page=False)
        print("UI load check passed")
    except Exception as e:
        print(f"UI load check failed: {str(e)}")

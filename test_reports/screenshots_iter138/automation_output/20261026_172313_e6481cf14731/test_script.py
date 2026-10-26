async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Set desktop viewport")
        await page.wait_for_timeout(400)
        await page.wait_for_selector('[data-testid="login-company-code-input"]', timeout=15000)
        await page.wait_for_selector('[data-testid="login-phone-input"]', timeout=15000)
        print("Step 2: Login form visible on desktop")
        await page.screenshot(path="/app/test_reports/screenshots_iter138/automation_output/20261026_172313_e6481cf14731/frontend_load_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(400)
        await page.wait_for_selector('[data-testid="login-company-code-input"]', timeout=15000)
        await page.wait_for_selector('[data-testid="login-phone-input"]', timeout=15000)
        print("Step 3: Login form visible on mobile")
        await page.screenshot(path="/app/test_reports/screenshots_iter138/automation_output/20261026_172313_e6481cf14731/frontend_load_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Frontend load smoke success")
    except Exception as e:
        print(f"Frontend load smoke failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # Desktop owner login
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_selector('input[placeholder="Company Code"]', timeout=15000)
        await page.fill('input[placeholder="Company Code"]', 'GC0001')
        await page.fill('input[placeholder="Phone Number"]', '9000000001')
        await page.click('button:has-text("Login")', force=True)
        await page.wait_for_timeout(3500)
        print("Step 1 done: Owner login submitted")
        await page.screenshot(path='/app/test_reports/artifacts_iter89/automation_output/20261024_211612_3923abaa52ba/ui_owner_desktop.jpeg', type="jpeg", quality=40, full_page=False)

        # Gather quick testability signal
        testid_count = await page.evaluate("""() => document.querySelectorAll('[data-testid]').length""")
        print(f"data-testid elements on post-login page: {testid_count}")

        # Error scan required format
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        # Mobile check on same session
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        await page.screenshot(path='/app/test_reports/artifacts_iter89/automation_output/20261024_211612_3923abaa52ba/ui_owner_mobile.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 2 done: Mobile rendering captured")

    except Exception as e:
        print(f"FAILURE during UI smoke: {str(e)}")

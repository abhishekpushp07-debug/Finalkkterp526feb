async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        print("Step 1: Loading root page")
        await page.wait_for_timeout(800)
        await page.wait_for_load_state("networkidle", timeout=15000)
        print(f"Loaded URL: {page.url}")

        print("Step 2: Capturing initial screenshot")
        await page.screenshot(path="/app/test_reports/artifacts_iter167_precheck/automation_output/20261027_183832_b196c812bc4f/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Screenshot captured")

        print("Step 3: Checking page title and basic body visibility")
        title = await page.title()
        body_visible = await page.locator("body").is_visible()
        print(f"Page title: {title}")
        print(f"Body visible: {body_visible}")

        print("Step 4: Detecting error messages")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI preload check completed successfully")
    except Exception as e:
        print(f"UI preload check failed: {str(e)}")

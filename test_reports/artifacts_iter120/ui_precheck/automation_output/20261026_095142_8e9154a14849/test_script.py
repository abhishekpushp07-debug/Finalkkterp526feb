async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")
        await page.wait_for_timeout(500)

        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1200)
        print(f"Step 2: Page loaded, URL={page.url}")

        # Basic app shell check
        body_visible = await page.locator("body").is_visible()
        print(f"Step 3: Body visible={body_visible}")

        # Required error scan
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter120/ui_precheck/automation_output/20261026_095142_8e9154a14849/frontend_load_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 4: Screenshot captured")

    except Exception as e:
        print(f"UI precheck failed: {str(e)}")

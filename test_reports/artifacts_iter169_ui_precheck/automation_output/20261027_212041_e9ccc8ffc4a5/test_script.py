async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Set desktop viewport")
        await page.wait_for_timeout(600)

        await page.wait_for_load_state("domcontentloaded", timeout=15000)
        print("Step 2: Page DOM loaded")

        title = await page.title()
        print(f"Step 3: Page title: {title}")

        await page.screenshot(path="/app/test_reports/artifacts_iter169_ui_precheck/automation_output/20261027_212041_e9ccc8ffc4a5/root_desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 4: Desktop screenshot captured")

        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 5: Set mobile viewport")
        await page.wait_for_timeout(600)

        await page.wait_for_load_state("domcontentloaded", timeout=15000)
        await page.screenshot(path="/app/test_reports/artifacts_iter169_ui_precheck/automation_output/20261027_212041_e9ccc8ffc4a5/root_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 6: Mobile screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI precheck completed successfully")
    except Exception as e:
        print(f"UI precheck failed: {str(e)}")

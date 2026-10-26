async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("STEP 1: Viewport set")

        await page.wait_for_timeout(500)
        await page.wait_for_load_state("domcontentloaded", timeout=15000)
        print("STEP 2: DOM content loaded")

        await page.wait_for_timeout(1500)
        title = await page.title()
        print(f"STEP 3: Page title: {title}")

        await page.screenshot(path="/app/test_reports/artifacts_iter140_precheck/automation_output/20261026_184821_32c071df0fab/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("STEP 4: Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("PRECHECK RESULT: SUCCESS")
    except Exception as e:
        print(f"PRECHECK RESULT: FAILURE - {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Viewport set")
        await page.wait_for_timeout(500)

        await page.wait_for_load_state("domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        print("Step 2: Page loaded")

        title = await page.title()
        print(f"Page title: {title}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_precheck/automation_output/20261027_220209_89367016f2b1/root_desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3: Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Precheck completed successfully")
    except Exception as e:
        print(f"Precheck failed: {str(e)}")

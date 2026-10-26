async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Viewport set")
        await page.wait_for_timeout(1000)
        title = await page.title()
        print(f"Loaded page title: {title}")
        await page.screenshot(path="/app/test_reports/artifacts_iter127_precheck/automation_output/20261026_141934_d2642a9535a5/root_load_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("Screenshot captured")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Precheck failed: {str(e)}")

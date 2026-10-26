async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")
        await page.wait_for_timeout(1500)
        print(f"Step 2: Current URL {page.url}")
        await page.screenshot(path="/app/test_reports/artifacts_iter122_ui_precheck/automation_output/20261026_121941_98f4c602f2fe/root_load.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3: Smoke screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Frontend smoke check completed")
    except Exception as e:
        print(f"Frontend smoke check failed: {str(e)}")

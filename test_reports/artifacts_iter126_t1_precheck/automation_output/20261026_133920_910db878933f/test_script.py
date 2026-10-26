async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Viewport set")

        await page.wait_for_timeout(1000)
        await page.wait_for_load_state("domcontentloaded")
        print("Step 2: Page loaded")

        await page.wait_for_timeout(1500)
        await page.screenshot(path="/app/test_reports/artifacts_iter126_t1_precheck/automation_output/20261026_133920_910db878933f/landing_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3: Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Frontend precheck successful")
    except Exception as e:
        print(f"Frontend precheck failed: {str(e)}")

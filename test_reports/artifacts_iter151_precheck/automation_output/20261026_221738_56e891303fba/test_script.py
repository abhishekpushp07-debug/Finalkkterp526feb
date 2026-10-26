async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Viewport set")
        await page.wait_for_timeout(1000)
        await page.wait_for_load_state("networkidle", timeout=20000)
        print(f"Loaded URL: {page.url}")
        await page.screenshot(path="/app/test_reports/artifacts_iter151_precheck/automation_output/20261026_221738_56e891303fba/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Frontend load smoke passed")
    except Exception as e:
        print(f"Frontend load smoke failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Viewport set to desktop")

        await page.wait_for_timeout(1200)
        title = await page.title()
        print(f"Page title: {title}")

        await page.screenshot(path="/app/test_reports/artifacts_iter164_precheck/automation_output/20261027_153724_a675bc0846c9/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Captured root load screenshot")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Frontend precheck completed successfully")
    except Exception as e:
        print(f"Frontend precheck failed: {str(e)}")

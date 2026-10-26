async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Viewport set")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1500)
        title = await page.title()
        print(f"Page loaded. Title: {title}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter109/precheck/automation_output/20261025_215654_4599a733e3b1/frontend_load_desktop_iter109.jpeg", type="jpeg", quality=40, full_page=False)
        print("SUCCESS: Frontend load check complete")
    except Exception as e:
        print(f"FAIL: Frontend load check failed: {str(e)}")

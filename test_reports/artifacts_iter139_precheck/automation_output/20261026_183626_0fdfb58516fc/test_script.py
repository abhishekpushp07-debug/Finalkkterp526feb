async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.wait_for_timeout(1200)
        print(f"Loaded URL: {page.url}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter139_precheck/automation_output/20261026_183626_0fdfb58516fc/root_desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("SUCCESS: Frontend precheck screenshot captured")
    except Exception as e:
        print(f"FAIL: Frontend precheck failed: {str(e)}")

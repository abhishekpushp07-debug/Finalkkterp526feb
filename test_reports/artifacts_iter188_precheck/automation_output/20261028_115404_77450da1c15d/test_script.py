async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        await page.wait_for_load_state("domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        print("PASS: Frontend loaded")

        await page.screenshot(path="/app/test_reports/artifacts_iter188_precheck/automation_output/20261028_115404_77450da1c15d/frontend_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("PASS: Captured frontend load screenshot")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"FAIL: Frontend precheck failed: {str(e)}")

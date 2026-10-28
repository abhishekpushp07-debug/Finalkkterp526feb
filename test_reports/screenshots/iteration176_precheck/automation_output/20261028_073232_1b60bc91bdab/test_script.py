async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Set desktop viewport")
        await page.wait_for_timeout(1000)
        await page.wait_for_load_state("domcontentloaded")
        print("DOM content loaded")
        await page.screenshot(path="/app/test_reports/screenshots/iteration176_precheck/automation_output/20261028_073232_1b60bc91bdab/frontend_load_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Captured desktop screenshot")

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

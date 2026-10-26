async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step1: viewport set")
        await page.wait_for_timeout(800)
        await page.wait_for_selector('body', timeout=15000)
        print("Step2: page body loaded")
        await page.screenshot(path='/app/test_reports/artifacts_iter145_precheck/automation_output/20261026_200354_de491fbdfd5b/root_load_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step3: screenshot captured")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
        print("Precheck success")
    except Exception as e:
        print(f"Precheck failed: {str(e)}")

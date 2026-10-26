async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step1: set viewport")
        await page.wait_for_timeout(1000)
        await page.wait_for_load_state("domcontentloaded")
        print(f"Step2: current URL {page.url}")
        await page.screenshot(path="/app/test_reports/artifacts_iter125_precheck/automation_output/20261026_131213_5b0c1d0a295f/root_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step3: captured root screenshot")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("PRECHECK_SUCCESS")
    except Exception as e:
        print(f"PRECHECK_FAILED: {str(e)}")

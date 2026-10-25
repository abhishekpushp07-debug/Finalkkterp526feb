async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Opening app root")
        await page.wait_for_timeout(1200)
        await page.wait_for_selector("#root", timeout=15000)
        print("Step 1 passed: Root container visible")

        print("Step 2: Checking for page-level errors")
        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter102/automation_output/automation_output/20261025_084320_b75fd21cfb96/frontend_root_smoke.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3 passed: Smoke screenshot captured")
    except Exception as e:
        print(f"Frontend smoke check failed: {str(e)}")

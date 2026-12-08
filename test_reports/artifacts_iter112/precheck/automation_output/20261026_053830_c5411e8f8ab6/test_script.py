async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("STEP 1: Viewport set")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        print("STEP 2: Frontend loaded")

        await page.screenshot(path="/app/test_reports/artifacts_iter112/precheck/automation_output/20261026_053830_c5411e8f8ab6/frontend_load_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("STEP 3: Screenshot captured")

        title = await page.title()
        print(f"STEP 4: Page title: {title}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("RESULT: Frontend precheck PASS")
    except Exception as e:
        print(f"RESULT: Frontend precheck FAIL - {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Viewport set")
        await page.wait_for_timeout(800)
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.screenshot(path="/app/test_reports/artifacts_iter160_precheck/automation_output/20261027_100548_f8510282db44/frontend_load_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 2: Frontend loaded and screenshot captured")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Frontend precheck failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Opening root URL")
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com", wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(1500)
        title = await page.title()
        print(f"Root page title: {title}")

        # Check runtime config script exposure
        runtime_val = await page.evaluate("""() => {
          return window.__RUNTIME_CONFIG__ ? window.__RUNTIME_CONFIG__.REACT_APP_BACKEND_URL || null : null;
        }""")
        print(f"Runtime backend URL present: {bool(runtime_val)}")

        # Generic error scan
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter101/automation_output/20261025_083842_61ef308b78cd/root_load.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 1 success: root loaded")
    except Exception as e:
        print(f"UI smoke failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Set desktop viewport")
        await page.wait_for_timeout(800)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Desktop login form visible")
        await page.screenshot(path='/app/test_reports/artifacts_iter103/load_check/automation_output/20261025_165000_5eddf1c599b7/login_desktop.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        print("Set mobile viewport")
        await page.wait_for_timeout(800)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Mobile login form visible")
        await page.screenshot(path='/app/test_reports/artifacts_iter103/load_check/automation_output/20261025_165000_5eddf1c599b7/login_mobile.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Load check completed")
    except Exception as e:
        print(f"Load check failed: {str(e)}")

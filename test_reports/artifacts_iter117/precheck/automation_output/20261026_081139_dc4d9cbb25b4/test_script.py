async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        print("Step2: Login page loaded")

        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.wait_for_timeout(300)
        await page.click('[data-testid="login-submit"]', force=True)
        print("Step3: Submitted login")

        await page.wait_for_timeout(1800)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)
        print("Step4: Dashboard loaded")

        await page.screenshot(path='/app/test_reports/artifacts_iter117/precheck/automation_output/20261026_081139_dc4d9cbb25b4/login_dashboard_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step5: Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Precheck failed: {str(e)}")

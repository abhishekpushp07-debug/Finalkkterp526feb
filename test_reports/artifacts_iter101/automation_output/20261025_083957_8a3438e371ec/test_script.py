async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Open login page")
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=10000)
        print("Step 1 success: Login form loaded")

        print("Step 2: Validate runtime config on window")
        runtime_val = await page.evaluate("""() => window.__RUNTIME_CONFIG__?.REACT_APP_BACKEND_URL || null""")
        if runtime_val:
            print("Step 2 success: Runtime config available")
        else:
            print("Step 2 warning: Runtime config missing on window")

        print("Step 3: Login with existing read-only account")
        await page.fill('[data-testid="login-company-code"]', 'GC0001')
        await page.fill('[data-testid="login-phone"]', '9000000108')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        await page.wait_for_selector('[data-testid="dashboard-page"]', timeout=30000)
        print("Step 3 success: Redirected to dashboard")

        print("Step 4: Refresh dashboard route for SPA fallback check")
        await page.reload(wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        await page.wait_for_selector('[data-testid="dashboard-page"]', timeout=30000)
        print("Step 4 success: Dashboard still loads after refresh")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path="/app/test_reports/artifacts_iter101/automation_output/20261025_083957_8a3438e371ec/login_dashboard_readonly.jpeg", type="jpeg", quality=40, full_page=False)
        print("UI flow success")
    except Exception as e:
        print(f"UI flow failure: {str(e)}")

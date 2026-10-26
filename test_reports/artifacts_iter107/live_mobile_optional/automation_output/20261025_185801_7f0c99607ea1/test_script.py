async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        print("LIVE login page loaded")

        await page.fill('[data-testid="login-company-code"]', "ZZ3639")
        await page.fill('[data-testid="login-phone"]', "9792953639")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)

        await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=20000)
        print("LIVE mobile shell hydrated with menu button")

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(700)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=15000)
        print("LIVE mobile sidebar opened")

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_timeout(1200)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)

        token_after = await page.evaluate("""() => localStorage.getItem('token')""")
        overflow_state = await page.evaluate("""() => {
          const bodyOverflow = getComputedStyle(document.body).overflowX;
          const htmlOverflow = getComputedStyle(document.documentElement).overflowX;
          return { bodyOverflow, htmlOverflow };
        }""")
        print(f"LIVE token after logout: {token_after}")
        print(f"LIVE overflow state: {overflow_state}")

        await page.screenshot(path="/app/test_reports/artifacts_iter107/live_mobile_optional/automation_output/20261025_185801_7f0c99607ea1/live_mobile_logout_confirm.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"LIVE mobile confirmation failed: {str(e)}")

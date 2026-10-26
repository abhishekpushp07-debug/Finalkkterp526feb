async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step M1: Mobile viewport set")

        created_code = 'ZZ3639'
        owner_phone = '9792953639'

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        login_overflow = await page.evaluate("""() => ({
          scroll_width: document.documentElement.scrollWidth,
          inner_width: window.innerWidth,
          has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step M2: Login overflow={login_overflow}")

        await page.fill('[data-testid="login-company-code"]', '  zz3639  ')
        login_value = await page.locator('[data-testid="login-company-code"]').input_value()
        login_max = await page.locator('[data-testid="login-company-code"]').get_attribute('maxlength')
        print(f"Step M3: Mobile login code normalized={login_value}, maxlength={login_max}")
        if login_value != created_code:
            raise Exception(f"Mobile login normalization failed: {login_value}")

        await page.click('[data-testid="login-join-team"]', force=True)
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=15000)
        join_overflow = await page.evaluate("""() => ({
          scroll_width: document.documentElement.scrollWidth,
          inner_width: window.innerWidth,
          has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step M4: Join Team overflow={join_overflow}")

        await page.fill('[data-testid="employee-signup-company-code"]', '  zz3639  ')
        join_value = await page.locator('[data-testid="employee-signup-company-code"]').input_value()
        join_max = await page.locator('[data-testid="employee-signup-company-code"]').get_attribute('maxlength')
        print(f"Step M5: Mobile join code normalized={join_value}, maxlength={join_max}")
        if join_value != created_code:
            raise Exception(f"Mobile join normalization failed: {join_value}")

        await page.goto('https://sitepe.app/login', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', '  zz3639  ')
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.press('[data-testid="login-phone"]', 'Enter')
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print('Step M6: Mobile owner login via Enter succeeded')

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(400)
        dashboard_overflow = await page.evaluate("""() => ({
          scroll_width: document.documentElement.scrollWidth,
          inner_width: window.innerWidth,
          has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step M7: Dashboard overflow={dashboard_overflow}")

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)
        print('Step M8: Mobile logout succeeded')

        await page.screenshot(path='/app/test_reports/artifacts_iter106/mobile_live/automation_output/20261025_184106_3e5e17852764/live_auth_mobile_login.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Test failed: {str(e)}")

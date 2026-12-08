async def run_test(page, output_dir, page_url):
    import asyncio, random

    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    CODE = "TE1475"
    PHONE = "9396144511"

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("STEP 1: Mobile viewport set")

        # Join Team 6-char handling
        await page.goto(f"{BASE}/signup/employee", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=15000)
        print("STEP 2: Employee signup page loaded")

        await page.fill('[data-testid="employee-signup-company-code"]', '  te1475  ')
        code_value = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"STEP 3: Company code normalized value='{code_value}'")

        assert code_value == 'TE1475', f"Expected TE1475, got {code_value}"

        rand_phone = '93' + ''.join(str(random.randint(0,9)) for _ in range(8))
        await page.fill('[data-testid="employee-signup-name"]', 'Mobile Emp')
        await page.fill('[data-testid="employee-signup-phone"]', rand_phone)
        await page.press('[data-testid="employee-signup-phone"]', 'Enter')
        await page.wait_for_timeout(2000)

        success_count = await page.locator('[data-testid="signup-success"]').count()
        err_count = await page.locator('[data-testid="employee-signup-error"]').count()
        print(f"STEP 4: Enter submit executed; success_count={success_count}, error_box_count={err_count}")

        # Overflow check on mobile auth screen
        overflow_ok = await page.evaluate("""() => {
          const root = document.documentElement;
          return root.scrollWidth <= window.innerWidth + 1;
        }""")
        print(f"STEP 5: Horizontal overflow clear={overflow_ok}")

        # Mobile login and session recovery contract
        await page.goto(f"{BASE}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', CODE)
        await page.fill('[data-testid="login-phone"]', PHONE)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard', timeout=25000)
        await page.wait_for_timeout(1200)
        print("STEP 6: Mobile login successful")

        await page.goto(f"{BASE}/dashboard", wait_until="domcontentloaded")
        token_before = await page.evaluate("() => localStorage.getItem('token')")

        async def me_503(route):
            await route.fulfill(status=503, content_type='application/json', body='{"detail":"mocked me 503"}')

        await page.route('**/api/auth/me', me_503)
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=20000)
        token_after = await page.evaluate("() => localStorage.getItem('token')")
        retry_visible = await page.locator('[data-testid="session-recovery-retry"]').is_visible()
        signout_visible = await page.locator('[data-testid="session-recovery-sign-out"]').is_visible()
        print(f"STEP 7: Mobile recovery shown; token_same={token_before==token_after}; retry_visible={retry_visible}; signout_visible={signout_visible}; url={page.url}")

        await page.unroute('**/api/auth/me')
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        print(f"STEP 8: Mobile retry restored route={page.url}")

        await page.screenshot(path='/app/test_reports/artifacts_iter104/mobile/automation_output/20261025_171339_c9b05202e145/mobile_recovery.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("MOBILE TEST RESULT: SUCCESS")

    except Exception as e:
        print(f"MOBILE TEST RESULT: FAILURE - {str(e)}")


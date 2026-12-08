async def run_test(page, output_dir, page_url):
    import asyncio, random

    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    CODE = "TE1475"
    PHONE = "9396144511"

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("STEP 1: Mobile viewport set")

        await page.goto(f"{BASE}/signup/employee", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=15000)

        # Reproduce paste+spaces behavior
        await page.fill('[data-testid="employee-signup-company-code"]', '  te1475  ')
        value_spaces = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"STEP 2: Paste with spaces result='{value_spaces}'")

        # Lowercase direct typing should still produce full 6 chars
        await page.fill('[data-testid="employee-signup-company-code"]', 'te1475')
        value_lower = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"STEP 3: Lowercase typing result='{value_lower}'")

        await page.fill('[data-testid="employee-signup-name"]', 'Mobile Emp')
        await page.fill('[data-testid="employee-signup-phone"]', '93' + ''.join(str(random.randint(0,9)) for _ in range(8)))
        await page.press('[data-testid="employee-signup-phone"]', 'Enter')
        await page.wait_for_timeout(2500)
        success_count = await page.locator('[data-testid="signup-success"]').count()
        print(f"STEP 4: Enter submit attempted, success_count={success_count}")

        overflow_ok = await page.evaluate("""() => {
          const root = document.documentElement;
          return root.scrollWidth <= window.innerWidth + 1;
        }""")
        print(f"STEP 5: Horizontal overflow clear={overflow_ok}")

        # Structured 422 check + no crash
        api_422 = await page.evaluate("""async () => {
          const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({company_code: 'AA0000'})
          });
          const body = await res.json();
          return {status: res.status, detailIsArray: Array.isArray(body.detail), firstMsg: body.detail?.[0]?.msg || ''};
        }""")
        print(f"STEP 6: 422 contract status={api_422['status']} detailIsArray={api_422['detailIsArray']} firstMsg='{api_422['firstMsg']}'")

        page_ok = await page.locator('[data-testid="employee-signup-form"]').count()
        print(f"STEP 7: React still stable after 422 check form_count={page_ok}")

        # Mobile session recovery
        await page.goto(f"{BASE}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', CODE)
        await page.fill('[data-testid="login-phone"]', PHONE)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard', timeout=25000)
        await page.wait_for_timeout(1000)
        print("STEP 8: Mobile login successful")

        token_before = await page.evaluate("() => localStorage.getItem('token')")

        async def me_503(route):
            await route.fulfill(status=503, content_type='application/json', body='{"detail":"mocked me 503"}')

        await page.route('**/api/auth/me', me_503)
        await page.goto(f"{BASE}/dashboard", wait_until="domcontentloaded")
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=20000)
        token_after = await page.evaluate("() => localStorage.getItem('token')")
        retry_visible = await page.locator('[data-testid="session-recovery-retry"]').is_visible()
        signout_visible = await page.locator('[data-testid="session-recovery-sign-out"]').is_visible()
        print(f"STEP 9: Mobile recovery shown; token_same={token_before==token_after}; retry={retry_visible}; signout={signout_visible}; url={page.url}")

        await page.unroute('**/api/auth/me')
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        print(f"STEP 10: Mobile retry restored route={page.url}")

        await page.screenshot(path='/app/test_reports/artifacts_iter104/mobile_followup/automation_output/20261025_171400_1dbd7f3c6f32/mobile_followup.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("MOBILE FOLLOWUP TEST RESULT: SUCCESS")

    except Exception as e:
        print(f"MOBILE FOLLOWUP TEST RESULT: FAILURE - {str(e)}")


async def run_test(page, output_dir, page_url):
    import asyncio

    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    CODE = "TE1475"
    PHONE = "9396144511"

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP 1: Desktop viewport set")

        await page.goto(f"{BASE}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)

        await page.fill('[data-testid="login-company-code"]', CODE)
        await page.fill('[data-testid="login-phone"]', PHONE)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard', timeout=25000)
        await page.wait_for_timeout(1200)
        print("STEP 2: Login successful")

        await page.goto(f"{BASE}/bills", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)
        token_initial = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 3: Reached /bills with token={bool(token_initial)}")

        # mock /me 503 on reload
        async def me_503(route):
            await route.fulfill(status=503, content_type='application/json', body='{"detail":"mocked me 503"}')

        await page.route("**/api/auth/me", me_503)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=20000)
        url_503 = page.url
        token_503 = await page.evaluate("() => localStorage.getItem('token')")
        login_count = await page.locator('[data-testid="login-form"]').count()
        print(f"STEP 4: 503 recovery shown, url={url_503}, login_form_count={login_count}, token_same={token_initial==token_503}")

        assert '/bills' in url_503, "URL changed away from requested /bills"
        assert token_initial == token_503, "Token changed during /me 503"

        # real retry must recover same route without re-login
        await page.unroute("**/api/auth/me")
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        await page.wait_for_timeout(1200)
        url_retry = page.url
        token_retry = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 5: Retry recovered route={url_retry}, token_same={token_retry==token_initial}")

        # network abort path
        async def me_abort(route):
            await route.abort('failed')

        await page.route("**/api/auth/me", me_abort)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=20000)
        token_abort = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 6: Network abort produced recovery screen; token_same={token_abort==token_initial}")

        await page.unroute("**/api/auth/me")
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        await page.wait_for_timeout(800)
        print(f"STEP 7: Retry after abort restored at {page.url}")

        # signout action from recovery must clear credentials
        await page.route("**/api/auth/me", me_503)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=20000)
        await page.click('[data-testid="session-recovery-sign-out"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        token_after_signout = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 8: Recovery signout reached login; token_cleared={token_after_signout is None}")

        await page.unroute("**/api/auth/me")

        # actual invalid token (401/403 path) should redirect and clear token
        await page.evaluate("() => localStorage.setItem('token', 'invalid.token.payload')")
        await page.goto(f"{BASE}/dashboard", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        token_invalid = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 9: Invalid token redirected login; token_cleared={token_invalid is None}")

        await page.screenshot(path="/app/test_reports/artifacts_iter104/desktop_single_login/automation_output/20261025_171307_b26f95f77c05/session_recovery_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("DESKTOP SINGLE-LOGIN TEST RESULT: SUCCESS")

    except Exception as e:
        print(f"DESKTOP SINGLE-LOGIN TEST RESULT: FAILURE - {str(e)}")


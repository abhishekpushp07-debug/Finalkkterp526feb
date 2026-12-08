async def run_test(page, output_dir, page_url):
    import asyncio

    CODE = "TE1475"
    PHONE = "9396144511"
    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    async def login():
        await page.fill('[data-testid="login-company-code"]', CODE)
        await page.fill('[data-testid="login-phone"]', PHONE)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard', timeout=20000)

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP 1: Desktop viewport set")

        await page.goto(f"{BASE}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("STEP 2: Login page loaded")

        await login()
        await page.wait_for_timeout(1200)
        print("STEP 3: Owner login successful")

        await page.goto(f"{BASE}/bills", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)
        token_before = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 4: Reached bills, token exists={bool(token_before)}")

        async def me_503(route):
            await route.fulfill(status=503, content_type='application/json', body='{"detail":"mocked me 503"}')

        await page.route("**/api/auth/me", me_503)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=15000)
        current_url = page.url
        token_after_503 = await page.evaluate("() => localStorage.getItem('token')")
        login_visible = await page.locator('[data-testid="login-form"]').count()
        print(f"STEP 5: 503 recovery visible; url={current_url}; login_form_count={login_visible}")

        assert '/bills' in current_url
        assert token_before == token_after_503

        # Signout from recovery
        await page.click('[data-testid="session-recovery-sign-out"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        token_after_signout = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 6: Recovery signout token_cleared={token_after_signout is None}")

        await login()
        await page.wait_for_timeout(1000)
        print("STEP 7: Re-login successful")

        await page.unroute("**/api/auth/me")
        await page.route("**/api/auth/me", me_503)
        token_before_retry = await page.evaluate("() => localStorage.getItem('token')")
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=15000)
        assert '/dashboard' in page.url

        await page.unroute("**/api/auth/me")
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        await page.wait_for_timeout(1200)
        token_after_retry = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 8: Retry restored; token_unchanged={token_before_retry == token_after_retry}; url={page.url}")

        # Network abort path
        token_before_abort = await page.evaluate("() => localStorage.getItem('token')")
        async def me_abort(route):
            await route.abort("failed")

        await page.route("**/api/auth/me", me_abort)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=15000)
        token_after_abort = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 9: Abort recovery shown; token_preserved={token_before_abort == token_after_abort}")

        await page.unroute("**/api/auth/me")
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        print(f"STEP 10: Retry after abort restored at {page.url}")

        # Actual invalid token path
        await page.evaluate("() => localStorage.setItem('token', 'invalid.token.payload')")
        await page.goto(f"{BASE}/dashboard", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        invalid_token_post = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 11: Invalid token redirected login; token_cleared={invalid_token_post is None}")

        await page.screenshot(path="/app/test_reports/artifacts_iter104/desktop_te1475/automation_output/20261025_170846_9a2bc116bc0e/desktop_auth_flow.jpeg", type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("DESKTOP TE1475 TEST RESULT: SUCCESS")

    except Exception as e:
        print(f"DESKTOP TE1475 TEST RESULT: FAILURE - {str(e)}")


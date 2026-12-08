async def run_test(page, output_dir, page_url):
    import asyncio

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    async def do_login(code, phone):
        await page.fill('[data-testid="login-company-code"]', code)
        await page.fill('[data-testid="login-phone"]', phone)
        await page.click('[data-testid="login-submit"]', force=True)
        try:
            await page.wait_for_url('**/dashboard', timeout=12000)
            return True
        except Exception:
            return False

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP 1: Desktop viewport set")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("STEP 2: Login page loaded")

        ok = await do_login("TE7134", "93456713401")
        if not ok:
            print("STEP 3A: TE7134 login failed, trying TE4676")
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
            ok = await do_login("TE4676", "9335430810")
        assert ok, "Unable to login with provided preview credentials"
        await page.wait_for_timeout(1200)
        print("STEP 3: Owner login successful")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills", wait_until="domcontentloaded")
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
        print(f"STEP 5: 503 recovery screen visible; url={current_url}; login_form_count={login_visible}")

        assert '/bills' in current_url, "Expected to remain on /bills during /me 503 recovery"
        assert token_before == token_after_503, "Token changed unexpectedly during 503 recovery"

        # Recovery signout must clear credentials
        await page.click('[data-testid="session-recovery-sign-out"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        token_after_signout = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 6: Recovery signout reached login, token_cleared={token_after_signout is None}")

        # Login again for retry scenario
        ok2 = await do_login("TE4676", "9335430810")
        assert ok2, "Re-login failed for retry scenario"
        await page.wait_for_timeout(1200)
        print("STEP 7: Re-login successful")

        # Force session recovery on dashboard, then retry with real backend
        await page.unroute("**/api/auth/me")
        await page.route("**/api/auth/me", me_503)
        token_before_retry = await page.evaluate("() => localStorage.getItem('token')")
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=15000)
        assert '/dashboard' in page.url, "Expected /dashboard to persist during recovery"
        await page.unroute("**/api/auth/me")
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        await page.wait_for_timeout(1200)
        token_after_retry = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 8: Retry restored real /me; token_unchanged={token_before_retry == token_after_retry}; url={page.url}")

        await page.screenshot(path="/app/test_reports/artifacts_iter104/desktop_retry/automation_output/20261025_170803_a91b5b250970/retry_success_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        # Network failure simulation
        token_before_abort = await page.evaluate("() => localStorage.getItem('token')")

        async def me_abort(route):
            await route.abort("failed")

        await page.route("**/api/auth/me", me_abort)
        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=15000)
        token_after_abort = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 9: Network-abort recovery shown; token_preserved={token_before_abort == token_after_abort}")

        await page.unroute("**/api/auth/me")
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=20000)
        print(f"STEP 10: Retry after network abort restored session at url={page.url}")

        # Actual 401 clears invalid token and redirects to login
        await page.evaluate("""() => {
            localStorage.setItem('token', 'invalid.token.payload');
        }""")
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/dashboard", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        invalid_token_post = await page.evaluate("() => localStorage.getItem('token')")
        print(f"STEP 11: Invalid token handled, token_cleared={invalid_token_post is None}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("DESKTOP RETRY TEST RESULT: SUCCESS")

    except Exception as e:
        print(f"DESKTOP RETRY TEST RESULT: FAILURE - {str(e)}")


async def run_test(page, output_dir, page_url):
    import asyncio

    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_CODE = "XX0000"
    EMP_PHONE = "9000000126"
    CLOSED_LOAN_ID = "64d9bedb-c850-49b0-82eb-62e608c06a57"

    async def login(code, phone):
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', code)
        await page.fill('[data-testid="login-phone"]', phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url("**/dashboard", timeout=30000)

    async def check_overflow_right_only():
        return await page.evaluate("""() => {
          const vw = window.innerWidth;
          const offenders = [];
          for (const el of Array.from(document.querySelectorAll('body *'))) {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') continue;
            const r = el.getBoundingClientRect();
            if (r.width <= 0 || r.height <= 0) continue;
            if (r.right - vw > 1) {
              offenders.push({ tag: el.tagName, testid: el.getAttribute('data-testid') || '', right: Math.round(r.right), vw });
            }
          }
          return offenders.slice(0, 15);
        }""")

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await login(OWNER_CODE, OWNER_PHONE)

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.wait_for_timeout(1200)

        # set status filter to all
        await page.click('[data-testid="loan-status-filter"]', force=True)
        await page.wait_for_timeout(200)
        all_opt = page.get_by_role('option', name='All', exact=True)
        if await all_opt.count() > 0:
            await all_opt.first.click(force=True)
        await page.wait_for_timeout(1200)

        found = False
        for i in range(1, 8):
            count = await page.locator(f'[data-testid="loan-card-{CLOSED_LOAN_ID}"]').count()
            print(f"Loan page {i}, closed loan card count: {count}")
            if count > 0:
                found = True
                break
            next_btn = page.locator('[data-testid="loan-list-next"]')
            if await next_btn.is_disabled():
                break
            await next_btn.click(force=True)
            await page.wait_for_timeout(900)

        print(f"Closed loan visible in list traversal: {found}")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)
        owner_overflow = await check_overflow_right_only()
        print(f"Owner budget mobile right-overflow offenders: {owner_overflow}")

        await page.evaluate("""() => { localStorage.clear(); sessionStorage.clear(); }""")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await login(EMP_CODE, EMP_PHONE)

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        current = page.url
        print(f"Employee budget navigation URL: {current}")
        budget_page = await page.locator('[data-testid="budget-page"]').count()
        session_recovery = await page.locator('[data-testid="session-recovery"]').count()
        unknown_route = await page.locator('[data-testid="unknown-route-page"]').count()
        print(f"Employee budget markers => budget:{budget_page}, session_recovery:{session_recovery}, unknown:{unknown_route}")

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
        print(f"Followup fatal error: {e}")

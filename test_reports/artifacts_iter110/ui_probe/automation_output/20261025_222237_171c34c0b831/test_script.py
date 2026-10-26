async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.wait_for_selector('input[placeholder*="KKS524"], input[name="company_code"], input[data-testid="login-company-code"]', timeout=15000)

        # login
        company = page.locator('input[data-testid="login-company-code"], input[name="company_code"], input[placeholder*="KKS524"]').first
        phone = page.locator('input[data-testid="login-phone"], input[name="phone"], input[placeholder*="registered phone"]').first
        await company.fill('JO2026')
        await phone.fill('9000000201')
        await page.locator('[data-testid="login-form-submit-button"], button:has-text("Sign In")').first.click(force=True)
        await page.wait_for_timeout(1500)

        # wait dashboard
        await page.wait_for_selector('[data-testid="dashboard-page"]', timeout=20000)
        print('PASS: Logged in and dashboard loaded')

        testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid'))""")
        uniq = sorted(set(testids))
        print('DATA_TESTIDS_COUNT:', len(uniq))
        print('DATA_TESTIDS_SAMPLE:', uniq[:120])

        menu_related = [t for t in uniq if 'menu' in t or 'sidebar' in t or 'logout' in t or 'header' in t or 'nav' in t]
        print('MENU_RELATED_TESTIDS:', menu_related)

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(", ");
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f'FAIL: UI selector probe failed: {str(e)}')

async def run_test(page, output_dir, page_url):
    BASE_URL = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

    async def login(code, phone):
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', code)
        await page.fill('[data-testid="login-phone"]', phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_function("() => !location.pathname.includes('/login')", timeout=15000)
        await page.wait_for_timeout(800)

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type} {msg.text}"))

        print("Route smoke: login as zero-grant employee")
        await login("XX0000", "9000000126")

        paths = ["/fd", "/bg", "/inventory/stock-count", "/market-rates", "/audit-trail", "/some-unknown-route-136"]
        for p in paths:
            await page.goto(f"{BASE_URL}{p}", wait_until="domcontentloaded")
            await page.wait_for_timeout(900)
            denied = await page.locator('[data-testid="page-access-denied"]').count()
            current = page.url
            print(f"Path {p} -> url={current} denied={denied}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: Route map smoke failed: {str(e)}")

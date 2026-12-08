async def run_test(page, output_dir, page_url):
    try:
        # Step 1: Mobile login page overflow check + screenshot (requested)
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Set mobile viewport 390x844")
        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        print("Login page visible")

        login_overflow = await page.evaluate("""() => {
            const offenders = [];
            document.querySelectorAll('*').forEach(el => {
                if (el.scrollWidth - el.clientWidth > 1) {
                    offenders.push({
                        tag: el.tagName,
                        testid: el.getAttribute('data-testid') || '',
                        className: (el.className || '').toString().slice(0, 120),
                        delta: el.scrollWidth - el.clientWidth
                    });
                }
            });
            return offenders.slice(0, 20);
        }""")
        print(f"Login overflow offenders (mobile): {len(login_overflow)}")
        await page.screenshot(path="/app/test_reports/artifacts_iter92/automation_output/20261024_220201_496c24bc903d/login_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        print("Captured login mobile screenshot")

        # Step 2: Login
        await page.fill('[data-testid="login-company-code"]', 'GC0001')
        await page.fill('[data-testid="login-phone"]', '9000000001')
        await page.wait_for_timeout(300)
        await page.click('[data-testid="login-submit"]', force=True)
        print("Submitted login")
        await page.wait_for_timeout(2500)

        # Step 3: Desktop bill detail checks + screenshot
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Set desktop viewport 1920x800")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills/6186dd9b-ff86-49fb-9ad1-7f50569db718', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="bill-detail-page"]', timeout=20000)
        await page.wait_for_selector('[data-testid="bill-total"]', timeout=10000)

        bill_total = (await page.locator('[data-testid="bill-total"]').inner_text()).strip()
        print(f"Bill total text: {bill_total}")
        if '48,380' in bill_total or '48380' in bill_total:
            print("Bill total matches expected 48380")
        else:
            print("Bill total mismatch against expected 48380")

        await page.screenshot(path="/app/test_reports/artifacts_iter92/automation_output/20261024_220201_496c24bc903d/bill_detail_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("Captured bill detail desktop screenshot")

        # Step 4: Mobile bill details checks + screenshot
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Set mobile viewport 390x844 for bill detail")
        await page.wait_for_selector('[data-testid="bill-lines-mobile"]', timeout=12000)
        await page.locator('[data-testid="bill-lines-mobile"]').scroll_into_view_if_needed()
        await page.wait_for_timeout(300)

        qty_text = (await page.locator('[data-testid="bill-line-0-quantity-mobile"]').inner_text()).strip()
        rate_text = (await page.locator('[data-testid="bill-line-0-rate-mobile"]').inner_text()).strip()
        amount_text = (await page.locator('[data-testid="bill-line-0-amount-mobile"]').inner_text()).strip()

        print(f"Mobile line0 quantity: {qty_text}")
        print(f"Mobile line0 rate: {rate_text}")
        print(f"Mobile line0 amount: {amount_text}")

        mobile_overflow = await page.evaluate("""() => {
            const offenders = [];
            document.querySelectorAll('*').forEach(el => {
                if (el.scrollWidth - el.clientWidth > 1) {
                    offenders.push({
                        tag: el.tagName,
                        testid: el.getAttribute('data-testid') || '',
                        className: (el.className || '').toString().slice(0, 120),
                        delta: el.scrollWidth - el.clientWidth
                    });
                }
            });
            return offenders.slice(0, 30);
        }""")
        print(f"Bill detail mobile overflow offenders: {len(mobile_overflow)}")
        if mobile_overflow:
            print(f"Top overflow offenders: {mobile_overflow[:5]}")

        await page.screenshot(path="/app/test_reports/artifacts_iter92/automation_output/20261024_220201_496c24bc903d/bill_detail_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        print("Captured bill detail mobile screenshot")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI bill-detail integration checks completed")
    except Exception as e:
        print(f"UI test failed: {str(e)}")

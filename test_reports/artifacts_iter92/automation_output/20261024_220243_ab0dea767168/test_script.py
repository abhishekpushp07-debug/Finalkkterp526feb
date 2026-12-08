async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Viewport mobile set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)

        await page.fill('[data-testid="login-company-code"]', 'GC0001')
        await page.fill('[data-testid="login-phone"]', '9000000001')
        await page.wait_for_timeout(300)
        await page.click('[data-testid="login-submit"]', force=True)
        print("Clicked login submit")

        await page.wait_for_timeout(4000)
        current_url = page.url
        token_present = await page.evaluate("() => !!localStorage.getItem('token')")
        print(f"Post-login url: {current_url}")
        print(f"Token present: {token_present}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        if not token_present:
            raise Exception("Login token not present after submit")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills/6186dd9b-ff86-49fb-9ad1-7f50569db718', wait_until='networkidle')
        await page.wait_for_timeout(1000)
        print(f"Bill page navigation url: {page.url}")

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="bill-detail-page"]', timeout=30000)
        await page.wait_for_selector('[data-testid="bill-total"]', timeout=10000)
        bill_total = (await page.locator('[data-testid="bill-total"]').inner_text()).strip()
        print(f"Bill total text: {bill_total}")

        await page.screenshot(path='/app/test_reports/artifacts_iter92/automation_output/20261024_220243_ab0dea767168/bill_detail_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print("Desktop screenshot captured")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="bill-lines-mobile"]', timeout=15000)
        await page.locator('[data-testid="bill-lines-mobile"]').scroll_into_view_if_needed()
        await page.wait_for_timeout(300)

        qty_text = (await page.locator('[data-testid="bill-line-0-quantity-mobile"]').inner_text()).strip()
        rate_text = (await page.locator('[data-testid="bill-line-0-rate-mobile"]').inner_text()).strip()
        amount_text = (await page.locator('[data-testid="bill-line-0-amount-mobile"]').inner_text()).strip()
        print(f"QTY={qty_text} RATE={rate_text} AMOUNT={amount_text}")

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
            return offenders;
        }""")
        print(f"Mobile overflow offenders count: {len(mobile_overflow)}")
        if mobile_overflow:
            print(f"Mobile overflow sample: {mobile_overflow[:5]}")

        await page.screenshot(path='/app/test_reports/artifacts_iter92/automation_output/20261024_220243_ab0dea767168/bill_detail_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print("Mobile screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Bill detail UI validation done")
    except Exception as e:
        print(f"UI validation failed: {str(e)}")

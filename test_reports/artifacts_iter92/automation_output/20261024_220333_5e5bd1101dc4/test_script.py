async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'GC0001')
        await page.fill('[data-testid="login-phone"]', '9000000001')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(3000)
        print(f"Login URL: {page.url}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills/6186dd9b-ff86-49fb-9ad1-7f50569db718', wait_until='domcontentloaded')
        await page.wait_for_timeout(2500)

        # Desktop verification at exact size requested
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('text=Grand Total', timeout=20000)
        page_text = await page.inner_text('body')
        print(f"Contains 48380: {'48,380' in page_text or '48380' in page_text}")

        await page.screenshot(path='/app/test_reports/artifacts_iter92/automation_output/20261024_220333_5e5bd1101dc4/bill_detail_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print('Desktop screenshot captured 1920x800')

        # Mobile verification at exact size requested
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)

        mobile_text = await page.inner_text('body')
        print(f"Mobile contains qty 100: {'100' in mobile_text}")
        print(f"Mobile contains rate 400: {'₹400' in mobile_text or '400' in mobile_text}")
        print(f"Mobile contains amount 40000: {'40,000' in mobile_text or '40000' in mobile_text}")

        mobile_overflow = await page.evaluate("""() => {
            const offenders = [];
            document.querySelectorAll('*').forEach(el => {
                if (el.scrollWidth - el.clientWidth > 1) {
                    offenders.push({
                        tag: el.tagName,
                        testid: el.getAttribute('data-testid') || '',
                        cls: (el.className || '').toString().slice(0,120),
                        delta: el.scrollWidth - el.clientWidth
                    });
                }
            });
            return offenders.slice(0, 30);
        }""")
        print(f"Mobile overflow offenders: {len(mobile_overflow)}")
        if mobile_overflow:
            print(f"Overflow sample: {mobile_overflow[:5]}")

        await page.screenshot(path='/app/test_reports/artifacts_iter92/automation_output/20261024_220333_5e5bd1101dc4/bill_detail_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Mobile screenshot captured 390x844')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

    except Exception as e:
        print(f"UI fallback validation failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        await page.wait_for_timeout(500)
        # Login only if login form is shown
        login_form = page.get_by_test_id("login-form")
        if await login_form.count() > 0:
            await page.get_by_test_id("login-company-code").fill("FU1750")
            await page.get_by_test_id("login-phone").fill("9017532522")
            await page.get_by_test_id("login-submit").click(force=True)
            await page.wait_for_timeout(1200)
            print("Step 2: Login submitted")
        else:
            print("Step 2: Reused existing session")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/wp-reports", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)
        await page.get_by_test_id("wp-reports-heading").wait_for(timeout=15000)
        print("Step 3: WP Reports page loaded")

        site_a = page.get_by_test_id("wp-site-784cea58-f95f-4a1a-9ecb-b02c01269803")
        await site_a.click(force=True)
        await page.wait_for_timeout(500)
        print("Step 4: Site A selected (not Office)")

        await page.get_by_test_id("wp-open-S1").click(force=True)
        await page.wait_for_timeout(1500)
        await page.get_by_test_id("wp-report-table").first.wait_for(timeout=15000)
        print("Step 5: S1 opened with desktop report table")

        overflow_desktop_s1 = await page.evaluate("""() => {
          const cands = Array.from(document.querySelectorAll('[data-testid="mobile-app-header"], [data-testid="wp-reports-heading"], [data-testid="wp-report-title"], button, h1, h2'));
          const over = cands.filter(el => el.scrollWidth > el.clientWidth + 1)
            .slice(0, 20)
            .map(el => ({testid: el.getAttribute('data-testid') || '', text: (el.textContent || '').trim().slice(0, 80), sw: el.scrollWidth, cw: el.clientWidth}));
          return over;
        }""")
        print(f"OVERFLOW_DESKTOP_S1[{overflow_desktop_s1}]")

        await page.screenshot(path="/app/test_reports/screenshots_iter185/automation_output/20261028_113621_461b84ce5f71/wp_desktop_s1.jpeg", type="jpeg", quality=40, full_page=False)

        await page.get_by_test_id("wp-open-S4").click(force=True)
        await page.wait_for_timeout(1800)
        await page.get_by_test_id("wp-report-table").first.wait_for(timeout=15000)
        print("Step 6: S4 opened with desktop report table")

        overflow_desktop_s4 = await page.evaluate("""() => {
          const cands = Array.from(document.querySelectorAll('[data-testid="mobile-app-header"], [data-testid="wp-reports-heading"], [data-testid="wp-report-title"], button, h1, h2'));
          const over = cands.filter(el => el.scrollWidth > el.clientWidth + 1)
            .slice(0, 20)
            .map(el => ({testid: el.getAttribute('data-testid') || '', text: (el.textContent || '').trim().slice(0, 80), sw: el.scrollWidth, cw: el.clientWidth}));
          return over;
        }""")
        print(f"OVERFLOW_DESKTOP_S4[{overflow_desktop_s4}]")

        await page.screenshot(path="/app/test_reports/screenshots_iter185/automation_output/20261028_113621_461b84ce5f71/wp_desktop_s4.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(800)
        print("Step 7: Mobile viewport set")

        await page.get_by_test_id("wp-open-S4").click(force=True)
        await page.wait_for_timeout(1800)
        await page.get_by_test_id("wp-report-mobile-rows").first.wait_for(timeout=15000)
        print("Step 8: S4 mobile rows rendered")

        overflow_mobile_s4 = await page.evaluate("""() => {
          const cands = Array.from(document.querySelectorAll('[data-testid="mobile-app-header"], [data-testid="wp-reports-heading"], [data-testid="wp-report-title"], button, h1, h2'));
          const over = cands.filter(el => el.scrollWidth > el.clientWidth + 1)
            .slice(0, 20)
            .map(el => ({testid: el.getAttribute('data-testid') || '', text: (el.textContent || '').trim().slice(0, 80), sw: el.scrollWidth, cw: el.clientWidth}));
          return over;
        }""")
        print(f"OVERFLOW_MOBILE_S4[{overflow_mobile_s4}]")

        await page.screenshot(path="/app/test_reports/screenshots_iter185/automation_output/20261028_113621_461b84ce5f71/wp_mobile_s4.jpeg", type="jpeg", quality=40, full_page=False)

        await page.get_by_test_id("wp-open-S1").click(force=True)
        await page.wait_for_timeout(1800)
        await page.get_by_test_id("wp-report-mobile-rows").first.wait_for(timeout=15000)
        print("Step 9: S1 mobile rows rendered")

        overflow_mobile_s1 = await page.evaluate("""() => {
          const cands = Array.from(document.querySelectorAll('[data-testid="mobile-app-header"], [data-testid="wp-reports-heading"], [data-testid="wp-report-title"], button, h1, h2'));
          const over = cands.filter(el => el.scrollWidth > el.clientWidth + 1)
            .slice(0, 20)
            .map(el => ({testid: el.getAttribute('data-testid') || '', text: (el.textContent || '').trim().slice(0, 80), sw: el.scrollWidth, cw: el.clientWidth}));
          return over;
        }""")
        print(f"OVERFLOW_MOBILE_S1[{overflow_mobile_s1}]")

        await page.screenshot(path="/app/test_reports/screenshots_iter185/automation_output/20261028_113621_461b84ce5f71/wp_mobile_s1.jpeg", type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("WP visual acceptance script completed")
    except Exception as e:
        print(f"WP visual acceptance script failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type} {msg.text}"))

        # Desktop pass
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_timeout(300)
        print("Step 1: Opened root URL on desktop")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'FU1750')
        await page.fill('[data-testid="login-phone"]', '9017532522')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print("Step 2: Login submitted")

        current_url = page.url
        print(f"Current URL after login: {current_url}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/work-programme/reports', wait_until='domcontentloaded')
        await page.wait_for_timeout(2500)
        await page.wait_for_selector('[data-testid="wp-reports"]', timeout=15000)
        print("Step 3: WP Reports page loaded")

        # Select site and open key report
        site_button = page.get_by_role('button', name='Full175 Site A', exact=True)
        await site_button.click(force=True)
        await page.wait_for_timeout(600)
        print("Step 4: Selected Full175 Site A")

        stock_btn = page.get_by_role('button', name='Stock vs Planned Requirement', exact=True)
        await stock_btn.click(force=True)
        await page.wait_for_timeout(1500)
        print("Step 5: Loaded S1 report")

        # Verify source data appears in table
        has_cement = await page.get_by_text('Full175 Cement', exact=True).is_visible()
        print(f"Step 6: Cement row visible = {has_cement}")

        # Overflow check on detail table container
        desktop_overflow = await page.evaluate('''() => {
            const containers = Array.from(document.querySelectorAll('div')).filter(d => {
                const s = window.getComputedStyle(d);
                return (s.overflowX === 'auto' || s.overflowX === 'scroll') && d.querySelector('table');
            });
            if (!containers.length) return {found:false, overflow:false};
            const c = containers[0];
            return {found:true, overflow: c.scrollWidth > c.clientWidth, scrollWidth:c.scrollWidth, clientWidth:c.clientWidth};
        }''')
        print(f"Step 7: Desktop overflow probe = {desktop_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter182_wp_ui/automation_output/20261028_104554_90422a27c27a/wp_reports_desktop_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 8: Desktop screenshot captured')

        # Mandatory error scan
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        # Mobile pass
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/work-programme/reports', wait_until='domcontentloaded')
        await page.wait_for_timeout(2500)
        await page.wait_for_selector('[data-testid="wp-reports"]', timeout=15000)
        print("Step 9: WP Reports page loaded on mobile")

        mobile_site_button = page.get_by_role('button', name='Full175 Site A', exact=True)
        await mobile_site_button.click(force=True)
        await page.wait_for_timeout(500)
        mobile_stock_btn = page.get_by_role('button', name='Stock vs Planned Requirement', exact=True)
        await mobile_stock_btn.click(force=True)
        await page.wait_for_timeout(1200)
        print("Step 10: S1 loaded on mobile")

        mobile_overflow = await page.evaluate('''() => {
            const containers = Array.from(document.querySelectorAll('div')).filter(d => {
                const s = window.getComputedStyle(d);
                return (s.overflowX === 'auto' || s.overflowX === 'scroll') && d.querySelector('table');
            });
            if (!containers.length) return {found:false, overflow:false};
            const c = containers[0];
            return {found:true, overflow: c.scrollWidth > c.clientWidth, scrollWidth:c.scrollWidth, clientWidth:c.clientWidth};
        }''')
        print(f"Step 11: Mobile overflow probe = {mobile_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter182_wp_ui/automation_output/20261028_104554_90422a27c27a/wp_reports_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 12: Mobile screenshot captured')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print('UI WP reports verification completed successfully')

    except Exception as e:
        print(f"UI test failed: {str(e)}")


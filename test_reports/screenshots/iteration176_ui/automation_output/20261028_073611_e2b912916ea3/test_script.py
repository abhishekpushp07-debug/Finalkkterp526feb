async def run_test(page, output_dir, page_url):
    try:
        base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

        async def login_owner():
            print("Step 1: Login with existing owner")
            await page.set_viewport_size({"width": 1920, "height": 800})
            await page.wait_for_selector('[data-testid="login-company-code"]', timeout=10000)
            await page.fill('[data-testid="login-company-code"]', 'IT5105')
            await page.fill('[data-testid="login-phone"]', '9348751676')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1500)
            await page.wait_for_url('**/dashboard**', timeout=20000)
            print("Login success")

        async def open_report_page(path, prefix, tag, take_source_disclosure=False):
            print(f"Step: Open {tag}")
            await page.goto(f"{base_url}{path}")
            await page.wait_for_timeout(1200)
            await page.wait_for_selector(f'[data-testid="{prefix}-home-grid"]', timeout=20000)
            card = page.locator(f'[data-testid^="{prefix}-card-"]').first
            await card.click(force=True)
            await page.wait_for_timeout(1000)
            await page.wait_for_selector('[data-testid="report-content"]', timeout=20000)

            date_toggle = page.locator('[data-testid="report-filter-date-toggle"]')
            if await date_toggle.count() > 0:
                await date_toggle.first.click(force=True)
                await page.wait_for_timeout(300)
                preset = page.locator('[data-testid="report-date-preset-all-time"]')
                if await preset.count() > 0:
                    await preset.first.click(force=True)
                await page.click('[data-testid="report-filter-apply"]', force=True)
                await page.wait_for_timeout(1500)

            if take_source_disclosure and await page.locator('[data-testid="source-position-report"]').count() > 0:
                details = page.locator('[data-testid$="-details"]').first
                if await details.count() > 0:
                    await details.locator('summary').first.click(force=True)
                    await page.wait_for_timeout(300)
                refs_toggle = page.locator('[data-testid$="-references-toggle"]').first
                if await refs_toggle.count() > 0:
                    await refs_toggle.click(force=True)
                    await page.wait_for_timeout(300)

                link = page.locator('[data-testid$="-source-link"]').first
                if await link.count() > 0:
                    try:
                        async with page.expect_popup(timeout=3000) as popup_info:
                            await link.click(force=True)
                        popup = await popup_info.value
                        await popup.wait_for_timeout(500)
                        await popup.close()
                        print(f"Opened source link popup for {tag}")
                    except Exception:
                        print(f"No popup opened for {tag} source link")

            await page.screenshot(path=f"/app/test_reports/screenshots/iteration176_ui/automation_output/20261028_073611_e2b912916ea3/{tag}_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
            print(f"Desktop screenshot captured: {tag}")

        async def mobile_capture(path, prefix, tag):
            print(f"Step: Mobile capture for {tag}")
            await page.set_viewport_size({"width": 390, "height": 844})
            await page.goto(f"{base_url}{path}")
            await page.wait_for_timeout(1200)
            await page.wait_for_selector(f'[data-testid="{prefix}-home-grid"]', timeout=20000)
            await page.locator(f'[data-testid^="{prefix}-card-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="report-content"]', timeout=20000)
            await page.wait_for_timeout(1000)
            await page.screenshot(path=f"/app/test_reports/screenshots/iteration176_ui/automation_output/20261028_073611_e2b912916ea3/{tag}_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
            print(f"Mobile screenshot captured: {tag}")

        await login_owner()

        await open_report_page('/reports/inventory', 'inventory-report', 'inventory', True)
        await open_report_page('/reports/site-transfers', 'st-report', 'site_transfers', False)
        await open_report_page('/reports/roznamcha', 'rz-report', 'roznamcha', False)

        await mobile_capture('/reports/inventory', 'inventory-report', 'inventory')
        await mobile_capture('/reports/site-transfers', 'st-report', 'site_transfers')
        await mobile_capture('/reports/roznamcha', 'rz-report', 'roznamcha')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI run failed: {str(e)}")

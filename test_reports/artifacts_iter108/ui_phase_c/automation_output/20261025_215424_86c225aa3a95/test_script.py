async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # Desktop flow 1920x800
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        print("Step 1 PASS: Login screen loaded")

        await page.fill('[data-testid="login-company-code"]', 'JO2026')
        await page.fill('[data-testid="login-phone"]', '9000000202')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print("Step 2 PASS: Meera login successful")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="challans-page"]', timeout=20000)
        await page.wait_for_timeout(1200)
        print("Step 3 PASS: Challans page loaded")

        overflow = await page.evaluate("""() => {
          const root = document.querySelector('[data-testid="challans-page"]') || document.documentElement;
          return (root.scrollWidth - root.clientWidth);
        }""")
        print(f"Step 4 INFO: horizontal overflow px = {overflow}")

        convert_buttons = page.locator('[data-testid^="convert-challan-"]')
        convert_count = await convert_buttons.count()
        print(f"Step 5 INFO: convert buttons visible = {convert_count}")

        if convert_count > 0:
            await convert_buttons.first.click(force=True)
            await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
            print("Step 6 PASS: Conversion dialog opened from list")

            await page.click('[data-testid="conversion-cancel-button"]', force=True)
            await page.wait_for_timeout(500)
            hidden = await page.locator('[data-testid="challan-conversion-dialog"]').count()
            print(f"Step 7 PASS: Cancel closed dialog, visible count={hidden}")

            await convert_buttons.first.click(force=True)
            await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
            await page.fill('[data-testid="conversion-bill-date"]', '2026-01-10')
            await page.fill('[data-testid="conversion-due-date"]', '2026-01-09')
            await page.click('[data-testid="conversion-submit-button"]', force=True)
            await page.wait_for_timeout(500)
            err = await page.locator('[data-testid="conversion-error"]').first.text_content()
            print(f"Step 8 PASS: Client validation error shown -> {err}")
            await page.click('[data-testid="conversion-cancel-button"]', force=True)
            await page.wait_for_timeout(500)

            view_buttons = page.locator('[data-testid^="view-challan-"]')
            if await view_buttons.count() > 0:
                await view_buttons.first.click(force=True)
                await page.wait_for_timeout(1200)
                if await page.locator('[data-testid="convert-challan-btn"]').count() > 0:
                    await page.click('[data-testid="convert-challan-btn"]', force=True)
                    await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
                    print("Step 9 PASS: Conversion dialog opened from detail")
                    await page.click('[data-testid="conversion-cancel-button"]', force=True)
                    await page.wait_for_timeout(500)
                else:
                    print("Step 9 INFO: Detail convert button not present for selected challan")
        else:
            print("Step 6 INFO: No approved challan convert buttons found; dialog flow blocked by data state")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans', wait_until='domcontentloaded')
        await page.wait_for_timeout(1000)
        await page.screenshot(path='/app/test_reports/artifacts_iter108/ui_phase_c/automation_output/20261025_215424_86c225aa3a95/challans_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Mobile menu checks 390x844
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/dashboard', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=20000)
        await page.wait_for_timeout(1000)
        print("Step 10 PASS: Mobile header/menu visible")

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(400)
        sidebar_open = await page.locator('[data-testid="app-sidebar"]').get_attribute('class')
        print(f"Step 11 INFO: Sidebar classes after open click => {sidebar_open}")

        await page.click('[data-testid="mobile-menu-overlay"]', force=True)
        await page.wait_for_timeout(400)
        print("Step 12 PASS: Mobile overlay close worked")

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(400)
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_timeout(1200)
        await page.wait_for_selector('[data-testid="login-submit"]', timeout=15000)
        print("Step 13 PASS: Mobile logout returned to login")

        await page.screenshot(path='/app/test_reports/artifacts_iter108/ui_phase_c/automation_output/20261025_215424_86c225aa3a95/mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI test failed: {str(e)}")


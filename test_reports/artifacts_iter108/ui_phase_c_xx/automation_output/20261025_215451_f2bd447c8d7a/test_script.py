async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print('XX Step 1 PASS: login success')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="challans-page"]', timeout=20000)
        await page.wait_for_timeout(1200)

        convert_buttons = page.locator('[data-testid^="convert-challan-"]')
        count = await convert_buttons.count()
        print(f'XX Step 2 INFO: convert buttons count={count}')

        if count > 0:
            await convert_buttons.first.click(force=True)
            await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
            print('XX Step 3 PASS: dialog opens from list')

            await page.fill('[data-testid="conversion-bill-date"]', '2026-01-10')
            await page.fill('[data-testid="conversion-due-date"]', '2026-01-09')
            await page.click('[data-testid="conversion-submit-button"]', force=True)
            await page.wait_for_timeout(500)
            txt = await page.locator('[data-testid="conversion-error"]').first.text_content()
            print(f'XX Step 4 PASS: due-date validation -> {txt}')
            await page.click('[data-testid="conversion-cancel-button"]', force=True)
            await page.wait_for_timeout(500)

            view_buttons = page.locator('[data-testid^="view-challan-"]')
            if await view_buttons.count() > 0:
                await view_buttons.first.click(force=True)
                await page.wait_for_timeout(1200)
                if await page.locator('[data-testid="convert-challan-btn"]').count() > 0:
                    await page.click('[data-testid="convert-challan-btn"]', force=True)
                    await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
                    print('XX Step 5 PASS: dialog opens from detail')
                    await page.click('[data-testid="conversion-cancel-button"]', force=True)
                else:
                    print('XX Step 5 INFO: detail convert button missing')
        else:
            print('XX Step 3 INFO: no approved challan for dialog test in XX0000')

        await page.screenshot(path='/app/test_reports/artifacts_iter108/ui_phase_c_xx/automation_output/20261025_215451_f2bd447c8d7a/challans_xx_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f'XX UI test failed: {str(e)}')


async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
    issue_reference = 'PHAUD130-FUEL-UI'

    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print('Viewport set: 390x844 before navigation')
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com', wait_until='domcontentloaded')
        await page.wait_for_timeout(1200)

        if await page.locator('[data-testid="login-form"]').count() > 0:
            await page.fill('[data-testid="login-company-code"]', 'XX0000')
            await page.fill('[data-testid="login-phone"]', '1')
            await page.click('[data-testid="login-submit"]', force=True)
            print('Mobile login submitted')
            await page.wait_for_timeout(1500)
        else:
            print('Mobile session already authenticated')

        # Register screenshot
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/vehicle-fuel', wait_until='domcontentloaded')
        await page.wait_for_timeout(1700)
        await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=15000)
        await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_mobile/automation_output/20261026_153935_e1535e31b077/mobile_register_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Captured mobile register screenshot')

        # Open issue/source row for this voucher
        issued_row_link = page.locator('div[data-testid^="fuel-entry-"]', has_text='Fuel issued').locator('a[data-testid^="fuel-source-"]', has_text='Issue / returns')
        if await issued_row_link.count() > 0:
            await issued_row_link.first.click(force=True)
        else:
            fallback_link = page.locator('a[data-testid^="fuel-source-"]', has_text='Issue / returns')
            await fallback_link.first.click(force=True)
        await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=20000)
        await page.wait_for_timeout(1000)
        await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_mobile/automation_output/20261026_153935_e1535e31b077/mobile_source_return_page_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Captured mobile source/return page screenshot')

        # verify reference text present
        body_text = await page.locator('body').inner_text()
        print(f"Reference visible on detail page={issue_reference in body_text}")

        # back to register for final capture with totals
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/vehicle-fuel', wait_until='domcontentloaded')
        await page.wait_for_timeout(1200)
        issued = await page.locator('[data-testid="fuel-total-issued_litres"]').inner_text()
        returned = await page.locator('[data-testid="fuel-total-returned_litres"]').inner_text()
        net = await page.locator('[data-testid="fuel-total-net_litres"]').inner_text()
        cost = await page.locator('[data-testid="fuel-total-net_allocated_cost"]').inner_text()
        print(f"Mobile register totals: issued={issued}, returned={returned}, net={net}, cost={cost}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print('Mobile evidence capture completed')
    except Exception as e:
        print(f"Mobile capture failed: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

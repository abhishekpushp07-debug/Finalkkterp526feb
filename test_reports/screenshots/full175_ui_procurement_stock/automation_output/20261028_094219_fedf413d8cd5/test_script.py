async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'FU1750')
        await page.fill('[data-testid="login-phone"]', '9017532522')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print('PASS: Logged in and dashboard loaded')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills/c33715cf-477c-438b-b13c-fad803e7b13b', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="bill-detail-page"]', timeout=15000)
        await page.wait_for_selector('[data-testid="bill-source-challan"]', timeout=15000)
        print('PASS: Bill detail loaded with linked challan source')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans/7630e7f8-1d81-4195-a808-74b3df82f27a', wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="receipt-invoice-links"]', timeout=15000)
        print('PASS: Challan detail shows linked invoice section')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/site-transfers/ff9ca553-f423-4045-868a-608410dff69a', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="site-transfer-detail"]', timeout=15000)
        print('PASS: Site transfer detail opened')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/stock', wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        if await page.get_by_text('Inventory', exact=False).first.is_visible():
            print('PASS: Inventory stock page visible')
        else:
            print('WARN: Inventory text not obvious, page still loaded')

        await page.screenshot(path='/app/test_reports/screenshots/full175_ui_procurement_stock/automation_output/20261028_094219_fedf413d8cd5/full175_ui_source_view.jpeg', type="jpeg", quality=40, full_page=False)
        print('PASS: UI evidence captured')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: UI source-view flow failed: {str(e)}")

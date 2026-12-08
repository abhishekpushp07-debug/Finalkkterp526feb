async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Attempt3 Step 1: viewport set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        await page.wait_for_timeout(5000)
        await page.evaluate('window.scrollTo(0,0)')

        menu_ok = False
        try:
            await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=8000)
            expanded_before = await page.get_attribute('[data-testid="mobile-menu-btn"]', 'aria-expanded')
            print(f"Attempt3 Step 2: aria-expanded before => {expanded_before}")
            await page.click('[data-testid="mobile-menu-btn"]', force=True)
            await page.wait_for_timeout(500)
            expanded_after = await page.get_attribute('[data-testid="mobile-menu-btn"]', 'aria-expanded')
            sidebar_after = await page.get_attribute('[data-testid="app-sidebar"]', 'class')
            print(f"Attempt3 Step 3: aria-expanded after => {expanded_after}; sidebar => {sidebar_after}")
            await page.wait_for_selector('[data-testid="mobile-menu-close-button"]', timeout=4000)
            await page.click('[data-testid="mobile-menu-close-button"]', force=True)
            await page.wait_for_timeout(400)
            sidebar_closed = await page.get_attribute('[data-testid="app-sidebar"]', 'class')
            print(f"Attempt3 Step 4: sidebar after close => {sidebar_closed}")
            menu_ok = True
        except Exception as menu_error:
            print(f"Attempt3 Menu check failed: {str(menu_error)}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.fill('[data-testid="loan-search"]', 'PHAUD123 UI round-trip')
        await page.wait_for_timeout(900)
        await page.locator('[data-testid^="loan-card-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
        print("Attempt3 Step 5: loan detail opened")

        await page.click('[data-testid="loan-open-close"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
        btn = page.locator('[data-testid="loan-action-save"]')
        box = await btn.bounding_box()
        vp = page.viewport_size
        assert box is not None, 'Close save box missing'
        inside = box['x'] >= 0 and box['y'] >= 0 and (box['x'] + box['width']) <= vp['width'] and (box['y'] + box['height']) <= vp['height']
        print(f"Attempt3 Step 6: close save box => {box}; inside={inside}")

        await page.fill('[data-testid="loan-action-date"]', '2029-03-04')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD123 close')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1800)
        terms = (await page.locator('[data-testid="loan-detail-terms"]').text_content() or '').strip()
        print(f"Attempt3 Step 7: terms => {terms}")

        await page.screenshot(path='/app/test_reports/artifacts_iter123_ui_mobile_retry2/automation_output/20261026_123546_47b19445689a/mobile_after_close_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print(f"Attempt3 Final: mobile_menu_ok={menu_ok}")
    except Exception as e:
        print(f"Attempt3 flow failed: {str(e)}")

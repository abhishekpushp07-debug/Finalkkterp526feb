async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Retry Step 1: Viewport set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        await page.wait_for_timeout(1200)
        await page.evaluate('window.scrollTo(0,0)')
        await page.wait_for_timeout(300)
        print("Retry Step 2: Logged in and scrolled top")

        await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=10000)
        before_class = await page.get_attribute('[data-testid="app-sidebar"]', 'class')
        print(f"Retry Step 3: Sidebar before open => {before_class}")
        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(400)
        after_open_class = await page.get_attribute('[data-testid="app-sidebar"]', 'class')
        print(f"Retry Step 4: Sidebar after open click => {after_open_class}")
        assert 'translate-x-0' in (after_open_class or ''), 'Mobile menu did not open to translate-x-0 state'

        await page.wait_for_selector('[data-testid="mobile-menu-close-button"]', timeout=8000)
        await page.click('[data-testid="mobile-menu-close-button"]', force=True)
        await page.wait_for_timeout(400)
        after_close_class = await page.get_attribute('[data-testid="app-sidebar"]', 'class')
        print(f"Retry Step 5: Sidebar after close click => {after_close_class}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.fill('[data-testid="loan-search"]', 'PHAUD123 UI round-trip')
        await page.wait_for_timeout(1000)
        await page.locator('[data-testid^="loan-card-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
        print("Retry Step 6: Opened loan detail")

        await page.click('[data-testid="loan-open-close"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
        btn = page.locator('[data-testid="loan-action-save"]')
        box = await btn.bounding_box()
        vp = page.viewport_size
        assert box is not None, 'Close save button box missing'
        inside = box['x'] >= 0 and box['y'] >= 0 and (box['x'] + box['width']) <= vp['width'] and (box['y'] + box['height']) <= vp['height']
        assert inside, f"Close save out of viewport: {box} vs {vp}"
        print(f"Retry Step 7: Close save in viewport => {box}")

        overflow = await page.evaluate("""() => {
            const nodes = Array.from(document.querySelectorAll('*'));
            const bad = [];
            for (const el of nodes) {
                const s = getComputedStyle(el);
                if (['auto','scroll'].includes(s.overflow) || ['auto','scroll'].includes(s.overflowY) || ['auto','scroll'].includes(s.overflowX)) {
                    const r = el.getBoundingClientRect();
                    if (r.width > window.innerWidth + 1 || r.height > window.innerHeight + 1) {
                        bad.push((el.getAttribute('data-testid') || el.tagName.toLowerCase()) + `:${Math.round(r.width)}x${Math.round(r.height)}`);
                    }
                }
            }
            return bad;
        }""")
        print(f"Retry Step 8: Overflow list => {overflow}")

        await page.fill('[data-testid="loan-action-date"]', '2029-03-04')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD123 close')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1700)
        terms = (await page.locator('[data-testid="loan-detail-terms"]').text_content() or '').strip()
        print(f"Retry Step 9: Terms after close => {terms}")

        await page.screenshot(path='/app/test_reports/artifacts_iter123_ui_mobile_retry1/automation_output/20261026_123511_eeb1fc1f42bb/mobile_close_success_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Mobile retry flow failed: {str(e)}")

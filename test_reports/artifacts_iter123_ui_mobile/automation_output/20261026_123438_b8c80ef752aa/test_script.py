async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 1: Viewport set to 390x844")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        print("Step 2: Logged in on mobile")

        # Required mobile menu open/close check with proper controls
        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(300)
        await page.wait_for_selector('[data-testid="mobile-menu-close-button"]', timeout=8000)
        print("Step 3: Mobile menu opened")
        await page.click('[data-testid="mobile-menu-close-button"]', force=True)
        await page.wait_for_timeout(300)
        sidebar_class = await page.get_attribute('[data-testid="app-sidebar"]', 'class')
        print(f"Step 4: Sidebar classes after close => {sidebar_class}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        print("Step 5: Loans page loaded on mobile")

        await page.fill('[data-testid="loan-search"]', 'PHAUD123 UI round-trip')
        await page.wait_for_timeout(1000)
        loan_card = page.locator('[data-testid^="loan-card-"]').first
        await loan_card.wait_for(timeout=10000)
        await loan_card.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
        print("Step 6: Opened PHAUD123 detail")

        await page.click('[data-testid="loan-open-close"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)

        btn = page.locator('[data-testid="loan-action-save"]')
        await btn.wait_for(timeout=8000)
        box = await btn.bounding_box()
        vp = page.viewport_size
        assert box is not None, "Close dialog save button box missing"
        inside = box['x'] >= 0 and box['y'] >= 0 and (box['x'] + box['width']) <= vp['width'] and (box['y'] + box['height']) <= vp['height']
        assert inside, f"Close dialog save button not fully in viewport: {box} vs {vp}"
        print(f"Step 7: Close save button in viewport: {box}")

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
        if overflow:
            print(f"Step 8: Overflow elements => {overflow}")
        else:
            print("Step 8: Overflow elements list is empty")

        await page.fill('[data-testid="loan-action-date"]', '2029-03-04')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD123 close')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1700)
        print("Step 9: Close submitted via mobile UI")

        title = (await page.locator('[data-testid="loan-detail-terms"]').text_content() or '').strip()
        print(f"Step 10: Loan terms text after close => {title}")

        await page.screenshot(path='/app/test_reports/artifacts_iter123_ui_mobile/automation_output/20261026_123438_b8c80ef752aa/mobile_after_close_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Mobile flow failed: {str(e)}")

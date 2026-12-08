async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print('Step 1: Login directly on mobile')
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.fill('[data-testid="loan-search"]', 'PHAUD122')
        await page.wait_for_timeout(1000)
        await page.get_by_text('PHAUD122 Loan', exact=False).first.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)

        overlay = page.locator('[data-testid="mobile-menu-overlay"]').first
        if await overlay.count() > 0 and await overlay.is_visible():
            await overlay.click(force=True)
            await page.wait_for_timeout(300)
            print('Closed mobile menu via overlay')

        close_nav = page.locator('[data-testid="mobile-menu-close-button"]').first
        if await close_nav.count() > 0 and await close_nav.is_visible():
            try:
                await close_nav.click(force=True)
                await page.wait_for_timeout(300)
            except Exception as e:
                print(f'Close button still blocked: {e}')

        await page.fill('[data-testid="loan-as-of"]', '2029-02-17')
        await page.click('[data-testid="loan-open-close"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="loan-action-date"]', '2029-02-17')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD122 close via mobile retry')

        save_btn = page.locator('[data-testid="loan-action-save"]').first
        await save_btn.scroll_into_view_if_needed()
        await page.wait_for_timeout(200)
        await save_btn.click(force=True)
        await page.wait_for_timeout(2500)

        terms = (await page.locator('[data-testid="loan-detail-terms"]').inner_text()).strip()
        print(f'Close terms: {terms}')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui_mobile_retry/automation_output/20261026_122653_4478019e1052/mobile_after_close_attempt.jpeg', type="jpeg", quality=40, full_page=False)
        print('Mobile retry complete')
    except Exception as e:
        print(f'Mobile retry failed: {str(e)}')

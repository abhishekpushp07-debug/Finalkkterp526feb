async def run_test(page, output_dir, page_url):
    try:
        print('Step 1: Login and open PHAUD122 loan')
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.click('[data-testid="loan-status-filter"]', force=True)
        await page.wait_for_timeout(200)
        await page.get_by_role('option', name='All', exact=True).click(force=True)
        await page.fill('[data-testid="loan-search"]', 'PHAUD122')
        await page.wait_for_timeout(1000)
        await page.get_by_text('PHAUD122 Loan', exact=False).first.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)

        print('Step 2: Switch to mobile and close sidebar if needed')
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        close_btn = page.locator('[data-testid="mobile-menu-close-button"]').first
        if await close_btn.count() > 0 and await close_btn.is_visible():
            try:
                await close_btn.scroll_into_view_if_needed()
                await page.wait_for_timeout(200)
                await close_btn.click(force=True)
                print('Closed mobile sidebar')
            except Exception as e:
                print(f'Mobile sidebar close skipped: {e}')

        print('Step 3: Mobile close action')
        await page.fill('[data-testid="loan-as-of"]', '2029-02-17')
        await page.wait_for_timeout(800)
        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui_mobile/automation_output/20261026_122629_f48f4c6d3a9b/mobile_loan_detail_before_close.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="loan-open-close"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="loan-action-date"]', '2029-02-17')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD122 close via mobile UI')
        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui_mobile/automation_output/20261026_122629_f48f4c6d3a9b/mobile_close_dialog.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(2500)

        terms = (await page.locator('[data-testid="loan-detail-terms"]').inner_text()).strip()
        principal = (await page.locator('[data-testid="loan-principal-outstanding"]').inner_text()).strip()
        prepaid = (await page.locator('[data-testid="loan-prepaid"]').inner_text()).strip()
        accrued_unpaid = (await page.locator('[data-testid="loan-accrued-unpaid"]').inner_text()).strip()
        print(f'Close metrics: principal={principal}, prepaid={prepaid}, accrued_unpaid={accrued_unpaid}, terms={terms}')

        overflow = await page.evaluate("""() => {
          const root = document.documentElement;
          return {scrollWidth: root.scrollWidth, clientWidth: root.clientWidth, hasOverflow: root.scrollWidth > root.clientWidth};
        }""")
        print(f'Overflow check: {overflow}')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

        if '₹0.00' not in principal or '₹0.00' not in prepaid or '₹0.00' not in accrued_unpaid:
            raise Exception(f'Unexpected final values: {principal}, {prepaid}, {accrued_unpaid}')
        if overflow.get('hasOverflow'):
            raise Exception(f'Horizontal overflow detected: {overflow}')

        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui_mobile/automation_output/20261026_122629_f48f4c6d3a9b/mobile_loan_detail_after_close.jpeg', type="jpeg", quality=40, full_page=False)
        print('Mobile close flow completed successfully')
    except Exception as e:
        print(f'Mobile close flow failed: {str(e)}')

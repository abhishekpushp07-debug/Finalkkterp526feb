async def run_test(page, output_dir, page_url):
    try:
        print("Step 1: Login on desktop")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print(f"Logged in URL: {page.url}")

        print("Step 2: Open loans page and target PHAUD122")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.click('[data-testid="loan-status-filter"]', force=True)
        await page.wait_for_timeout(200)
        await page.get_by_role('option', name='All', exact=True).click(force=True)
        await page.fill('[data-testid="loan-search"]', 'PHAUD122')
        await page.wait_for_timeout(1200)
        await page.get_by_text('PHAUD122 Loan', exact=False).first.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)

        print("Step 3: Set as-of and refund on desktop")
        await page.fill('[data-testid="loan-as-of"]', '2029-02-17')
        await page.wait_for_timeout(1200)
        await page.click('[data-testid="loan-open-refund"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="loan-action-amount"]', '61.50')
        await page.select_option('[data-testid="loan-action-bank"]', index=1)
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD122 refund via desktop UI')
        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui/automation_output/20261026_122600_c66834a0fba1/desktop_refund_dialog.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(2000)

        prepaid_text = (await page.locator('[data-testid="loan-prepaid"]').inner_text()).strip()
        principal_text = (await page.locator('[data-testid="loan-principal-outstanding"]').inner_text()).strip()
        paid_text = (await page.locator('[data-testid="loan-paid"]').inner_text()).strip()
        earned_text = (await page.locator('[data-testid="loan-earned"]').inner_text()).strip()
        print(f"Desktop metrics after refund: principal={principal_text}, prepaid={prepaid_text}, paid={paid_text}, earned={earned_text}")
        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui/automation_output/20261026_122600_c66834a0fba1/desktop_loan_detail_after_refund.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 4: Mobile verification and close loan")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1000)
        close_btn = page.locator('[data-testid="mobile-menu-close-button"]')
        if await close_btn.count() > 0 and await close_btn.first.is_visible():
            await close_btn.first.click(force=True)
            await page.wait_for_timeout(400)

        await page.fill('[data-testid="loan-as-of"]', '2029-02-17')
        await page.wait_for_timeout(1000)
        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui/automation_output/20261026_122600_c66834a0fba1/mobile_loan_detail_pre_close.jpeg', type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="loan-open-close"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="loan-action-date"]', '2029-02-17')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD122 close via mobile UI')
        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui/automation_output/20261026_122600_c66834a0fba1/mobile_close_dialog.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(2500)

        terms = (await page.locator('[data-testid="loan-detail-terms"]').inner_text()).strip()
        prepaid_close = (await page.locator('[data-testid="loan-prepaid"]').inner_text()).strip()
        principal_close = (await page.locator('[data-testid="loan-principal-outstanding"]').inner_text()).strip()
        accrued_unpaid_close = (await page.locator('[data-testid="loan-accrued-unpaid"]').inner_text()).strip()
        print(f"Mobile metrics after close: principal={principal_close}, prepaid={prepaid_close}, accrued_unpaid={accrued_unpaid_close}, terms={terms}")

        overflow = await page.evaluate("""() => {
          const root = document.documentElement;
          return {scrollWidth: root.scrollWidth, clientWidth: root.clientWidth, hasOverflow: root.scrollWidth > root.clientWidth};
        }""")
        print(f"Overflow check: {overflow}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        if '₹0.00' not in prepaid_close or '₹0.00' not in principal_close or '₹0.00' not in accrued_unpaid_close:
            raise Exception(f"Unexpected close figures: principal={principal_close}, prepaid={prepaid_close}, accrued_unpaid={accrued_unpaid_close}")

        if overflow.get('hasOverflow'):
            raise Exception(f"Horizontal overflow detected: {overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter122_ui/automation_output/20261026_122600_c66834a0fba1/mobile_loan_detail_after_close.jpeg', type="jpeg", quality=40, full_page=False)
        print("UI flow completed successfully")
    except Exception as e:
        print(f"UI flow failed: {str(e)}")

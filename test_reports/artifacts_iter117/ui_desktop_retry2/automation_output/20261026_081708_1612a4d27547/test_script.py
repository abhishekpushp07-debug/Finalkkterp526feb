async def run_test(page, output_dir, page_url):
    staff_party_id = "183306c7-abc7-4fa4-8d76-a3a11c8ffcec"
    slip_id = "add58642-089d-462c-8bab-6a69c8895359"
    site_id = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
    bank_id = "e4a77608-359d-494e-afac-ce03be4f1618"

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)
        print('R2 Step1 login ok')

        await page.click('[data-testid="site-selector"]', force=True)
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="site-option-{site_id}"]', force=True)
        await page.wait_for_timeout(700)
        print('R2 Step2 site selected')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=15000)
        await page.wait_for_timeout(1200)
        await page.fill('[data-testid="advance-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(1200)

        rows = await page.locator('[data-testid^="advance-row-"]').count()
        print(f'R2 Step3 existing rows={rows}')

        if rows == 0:
            await page.click('[data-testid="new-advance-btn"]', force=True)
            await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
            await page.click('[data-testid="advance-staff-trigger"]', force=True)
            await page.wait_for_timeout(250)
            await page.fill('[data-testid="advance-staff-search"]', 'PHAUD117 UI Staff')
            await page.wait_for_timeout(350)
            await page.click(f'[data-testid="advance-staff-option-{staff_party_id}"]', force=True)
            await page.select_option('[data-testid="advance-site"]', site_id)
            await page.fill('[data-testid="advance-effective-date"]', '2027-03-15')
            await page.fill('[data-testid="advance-amount"]', '40')
            await page.select_option('[data-testid="advance-bank"]', bank_id)
            await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI advance40 bank')
            await page.click('[data-testid="advance-save"]', force=True)
            await page.wait_for_timeout(1600)
            print('R2 Step4 created advance')
            await page.fill('[data-testid="advance-search"]', 'PHAUD117 UI Staff')
            await page.wait_for_timeout(1200)

        settles = await page.locator('[data-testid^="settle-"]').count()
        print(f'R2 Step5 settle buttons={settles}')
        if settles > 0:
            await page.locator('[data-testid^="settle-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
            await page.select_option('[data-testid="advance-settlement-type"]', 'salary_recovery')
            await page.wait_for_timeout(300)
            await page.select_option('[data-testid="advance-salary-slip"]', slip_id)
            await page.fill('[data-testid="advance-amount"]', '20')
            await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI salary recovery20 mar31')
            await page.click('[data-testid="advance-save"]', force=True)
            await page.wait_for_timeout(1600)
            print('R2 Step6 salary recovery done')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=15000)
        await page.fill('[data-testid="filter-month"]', '2027-03')
        await page.wait_for_timeout(1000)
        await page.click(f'[data-testid="pay-btn-{slip_id}"]', force=True)
        await page.wait_for_selector('[data-testid="salary-slip-payment-dialog"]', timeout=12000)
        await page.fill('[data-testid="pay-amount"]', '100')
        await page.fill('[data-testid="slip-payment-date"]', '2027-04-05')
        await page.select_option('[data-testid="slip-payment-bank"]', bank_id)
        await page.fill('[data-testid="slip-payment-remarks"]', 'PHAUD117-UI desktop payout100')
        await page.click('[data-testid="confirm-pay-btn"]', force=True)
        await page.wait_for_timeout(1700)
        print('R2 Step7 desktop payout done')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=15000)
        await page.fill('[data-testid="advance-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(1000)
        if await page.locator('[data-testid^="settle-"]').count() > 0:
            await page.locator('[data-testid^="settle-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
            await page.select_option('[data-testid="advance-settlement-type"]', 'bank_refund')
            await page.fill('[data-testid="advance-effective-date"]', '2027-04-10')
            await page.fill('[data-testid="advance-amount"]', '20')
            await page.select_option('[data-testid="advance-bank"]', bank_id)
            await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI bank refund20 apr10')
            await page.click('[data-testid="advance-save"]', force=True)
            await page.wait_for_timeout(1600)
            print('R2 Step8 bank refund done')

        await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop_retry2/automation_output/20261026_081708_1612a4d27547/advances_post_refund_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print('No error messages found on the page')

    except Exception as e:
        print(f'R2 flow failed: {str(e)}')

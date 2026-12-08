async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(1000)

        await page.locator('[data-testid^="loan-link-"]').first.click(force=True)
        await page.wait_for_timeout(500)
        site_label = await page.locator('[data-testid="payment-site"]').inner_text()
        print(f"Site label after selecting loan source: '{site_label}'")

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(900)
        save_err = ''
        if await page.locator('[data-testid="payment-save-error"]').count() > 0:
            save_err = await page.locator('[data-testid="payment-save-error"]').inner_text()
        print(f"Post-submit inline save error: '{save_err}'")
    except Exception as e:
        print(f'FAIL: auto-site probe {str(e)}')

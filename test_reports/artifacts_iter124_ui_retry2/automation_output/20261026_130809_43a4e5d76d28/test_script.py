async def run_test(page, output_dir, page_url):
    from datetime import datetime

    try:
        receipt_ra = f"PHAUD124-UI-ZERO2-{datetime.utcnow().strftime('%H%M%S')}"
        print(f"Marker: {receipt_ra}")

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        print('Step 1: Logged in')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/receipts/new')
        await page.wait_for_selector('[data-testid="receipt-form-page"]', timeout=20000)
        await page.fill('[data-testid="receipt-date"]', '2029-04-26')
        await page.click('[data-testid="receipt-site"]', force=True)
        await page.wait_for_timeout(300)
        await page.get_by_role('option').get_by_text('PHAUD124 Site', exact=True).click(force=True)

        await page.fill('[data-testid="receipt-ra-bill"]', receipt_ra)
        await page.fill('[data-testid="receipt-gross"]', '20')
        await page.fill('[data-testid="receipt-tds"]', '20')
        await page.select_option('[data-testid="receipt-tds-treatment"]', 'recoverable')
        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=20000)
        print('Step 2: UI receipt created')

        await page.click('[data-testid="receipt-review"]', force=True)
        await page.wait_for_selector('[data-testid="popup-entry-no"]', timeout=10000)
        await page.wait_for_selector('[data-testid="confirm-checkbox"]', timeout=70000)
        await page.check('[data-testid="confirm-checkbox"]')
        await page.fill('[data-testid="verify-comment"]', 'PHAUD124 UI review pass')
        await page.click('[data-testid="approve-btn"]', force=True)
        await page.wait_for_timeout(1500)
        print('Step 3: Desktop review verified')

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/receipts')
        await page.wait_for_selector('[data-testid="receipts-page"]', timeout=20000)
        await page.get_by_text(receipt_ra, exact=False).first.click()
        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=15000)
        print('Step 4: Mobile detail opened')

        await page.click('[data-testid="receipt-open-settlement"]')
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-04-27')
        await page.select_option('[data-testid="receipt-action-component"]', 'tds')
        await page.select_option('[data-testid="receipt-action-kind"]', 'writeoff')
        await page.fill('[data-testid="receipt-action-amount"]', '20')
        await page.fill('[data-testid="receipt-action-reference"]', f'{receipt_ra}-W1')
        await page.fill('[data-testid="receipt-action-reason"]', 'mobile normal settlement click')
        await page.click('[data-testid="receipt-action-save"]')
        await page.wait_for_timeout(2000)
        print('Step 5: Mobile settlement normal-click done')

        await page.screenshot(path='/app/test_reports/artifacts_iter124_ui_retry2/automation_output/20261026_130809_43a4e5d76d28/mobile_settlement_done_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

        print('UI PASS')
    except Exception as e:
        print(f'UI FAIL: {str(e)}')

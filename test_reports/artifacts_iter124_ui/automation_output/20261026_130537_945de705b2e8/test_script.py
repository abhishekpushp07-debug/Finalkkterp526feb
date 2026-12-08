async def run_test(page, output_dir, page_url):
    from datetime import datetime

    try:
        receipt_ra = f"PHAUD124-UI-{datetime.utcnow().strftime('%H%M%S')}"
        receipt_ref = f"PHAUD124-UI-REF-{datetime.utcnow().strftime('%H%M%S')}"
        print(f"Using UI receipt marker: {receipt_ra}")

        # Desktop create + review
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        print("Step 2: Logged in")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/receipts/new')
        await page.wait_for_selector('[data-testid="receipt-form-page"]', timeout=20000)
        print("Step 3: Receipt form opened")

        await page.fill('[data-testid="receipt-date"]', '2029-04-26')
        await page.click('[data-testid="receipt-site"]', force=True)
        await page.wait_for_timeout(300)
        await page.get_by_role('option').get_by_text('PHAUD124 Site', exact=True).click(force=True)

        await page.fill('[data-testid="receipt-ra-bill"]', receipt_ra)
        await page.fill('[data-testid="receipt-gross"]', '100')
        await page.fill('[data-testid="receipt-tds"]', '20')
        await page.fill('[data-testid="receipt-gst"]', '0')
        await page.fill('[data-testid="receipt-retention"]', '0')
        await page.fill('[data-testid="receipt-other"]', '0')

        await page.select_option('[data-testid="receipt-tds-treatment"]', 'recoverable')
        await page.select_option('[data-testid="receipt-gst-treatment"]', 'expense')
        await page.select_option('[data-testid="receipt-other-treatment"]', 'expense')
        await page.select_option('[data-testid="receipt-retention-basis"]', 'earned')

        await page.fill('[data-testid="receipt-cheque"]', receipt_ref)
        await page.click('[data-testid="receipt-bank"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid="receipt-bank-option-9d866707-c163-4030-9a3b-cb78f03bbcc1"]', force=True)

        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_timeout(2000)
        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=20000)
        print("Step 4: Receipt created via desktop UI")

        await page.click('[data-testid="receipt-review"]', force=True)
        await page.wait_for_selector('[data-testid="popup-entry-no"]', timeout=10000)
        await page.wait_for_timeout(31000)
        await page.check('[data-testid="confirm-checkbox"]')
        await page.fill('[data-testid="verify-comment"]', 'PHAUD124 desktop UI review complete')
        await page.click('[data-testid="approve-btn"]', force=True)
        await page.wait_for_timeout(1500)
        print("Step 5: Receipt reviewed/verified via UI popup")

        await page.screenshot(path='/app/test_reports/artifacts_iter124_ui/automation_output/20261026_130537_945de705b2e8/desktop_receipt_reviewed_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Mobile settlement with normal click (no force)
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 6: Mobile viewport set")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/receipts')
        await page.wait_for_selector('[data-testid="receipts-page"]', timeout=20000)
        await page.get_by_text(receipt_ra, exact=False).first.click()
        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=15000)
        print("Step 7: Opened created receipt on mobile")

        await page.click('[data-testid="receipt-open-settlement"]')
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-04-27')
        await page.select_option('[data-testid="receipt-action-component"]', 'tds')
        await page.select_option('[data-testid="receipt-action-kind"]', 'collection')
        await page.fill('[data-testid="receipt-action-amount"]', '20')
        await page.select_option('[data-testid="receipt-action-bank"]', '9d866707-c163-4030-9a3b-cb78f03bbcc1')
        await page.fill('[data-testid="receipt-action-reference"]', f'{receipt_ref}-M1')
        await page.fill('[data-testid="receipt-action-reason"]', 'PHAUD124 mobile settlement normal click')
        await page.click('[data-testid="receipt-action-save"]')
        await page.wait_for_timeout(2000)
        print("Step 8: Mobile settlement saved with normal click")

        await page.screenshot(path='/app/test_reports/artifacts_iter124_ui/automation_output/20261026_130537_945de705b2e8/mobile_settlement_done_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print('UI flow PASS')
    except Exception as e:
        print(f'UI flow FAIL: {str(e)}')

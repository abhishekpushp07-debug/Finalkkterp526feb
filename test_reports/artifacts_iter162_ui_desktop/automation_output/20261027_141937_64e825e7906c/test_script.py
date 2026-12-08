async def run_test(page, output_dir, page_url):
    import json, os

    captured_receipt_requests = []

    def on_request_finished(request):
        try:
            if request.method.lower() == 'post' and '/api/p2/receipts' in request.url:
                headers = request.headers
                post_data = request.post_data or ''
                captured_receipt_requests.append({
                    'url': request.url,
                    'idempotency_key': headers.get('idempotency-key') or headers.get('Idempotency-Key') or '',
                    'post_data': post_data,
                })
                print(f"Captured receipt request key: {captured_receipt_requests[-1]['idempotency_key']}")
        except Exception as e:
            print(f"Request capture warning: {e}")

    page.on('requestfinished', on_request_finished)

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print('Step 1: Desktop viewport set')

        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        print('Step 2: Login submitted')

        # Navigate directly to prepared deal detail
        deal_id = 'ab1d3d2c-b97a-47b2-9c04-f739a2d82853'
        await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/p2/{deal_id}', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="p2-deal-detail"]', timeout=15000)
        print('Step 3: P2 detail opened')

        # Add cash receipt 2000 on Jan31
        await page.click('[data-testid="add-receipt-btn"]', force=True)
        await page.wait_for_selector('[data-testid="p2-receipt-form"]', timeout=10000)
        await page.fill('[data-testid="receipt-amount"]', '2000')
        await page.fill('[data-testid="receipt-date"]', '2026-01-31')
        await page.select_option('[data-testid="receipt-mode"]', 'cash')
        await page.wait_for_selector('[data-testid="p2-receipt-cash-wallet"]', timeout=10000)
        await page.select_option('[data-testid="p2-receipt-cash-wallet"]', label='PHAUD162_CashWallet · OFFICE')
        await page.fill('[data-testid="receipt-ref"]', 'PHAUD162-CASH-1')
        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_timeout(2500)
        print('Step 4: Cash receipt submitted')

        # Add UPI receipt 3000 on Feb1 to BankB
        await page.click('[data-testid="add-receipt-btn"]', force=True)
        await page.wait_for_selector('[data-testid="p2-receipt-form"]', timeout=10000)
        await page.fill('[data-testid="receipt-amount"]', '3000')
        await page.fill('[data-testid="receipt-date"]', '2026-02-01')
        await page.select_option('[data-testid="receipt-mode"]', 'upi')
        await page.wait_for_selector('[data-testid="p2-receipt-bank"]', timeout=10000)
        await page.select_option('[data-testid="p2-receipt-bank"]', label='PHAUD162_BankB')
        await page.fill('[data-testid="receipt-ref"]', 'PHAUD162-UPI-1')
        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_timeout(2500)
        print('Step 5: UPI receipt submitted')

        await page.wait_for_selector('[data-testid="p2-financial-status"]', timeout=10000)
        status_text = await page.text_content('[data-testid="p2-financial-status"]')
        print(f'Step 6: Final status text: {status_text}')

        receipts_heading = await page.text_content('h3:has-text("Receipts")')
        print(f'Step 7: Receipts heading: {receipts_heading}')

        await page.screenshot(path='/app/test_reports/artifacts_iter162_ui_desktop/automation_output/20261027_141937_64e825e7906c/p2_closed_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)

        # Persist captured request keys for replay testing
        with open('/app/test_reports/phase162_ui_request_keys.json', 'w', encoding='utf-8') as f:
            json.dump(captured_receipt_requests, f, indent=2)
        print(f'Step 8: Saved {len(captured_receipt_requests)} captured receipt request entries')

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f'UI test failure: {str(e)}')
        try:
            await page.screenshot(path='/app/test_reports/artifacts_iter162_ui_desktop/automation_output/20261027_141937_64e825e7906c/p2_error_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)
        except Exception:
            pass


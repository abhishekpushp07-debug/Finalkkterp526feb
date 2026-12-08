async def run_test(page, output_dir, page_url):
    try:
        bill_id = "e47b46be-ebb8-4d10-9e3e-4723b0473d76"
        bank_option_testid = "payment-bank-option-3d4be097-aba5-47dd-995c-6d87db3eddbc"
        base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

        async def check_bill(module_bill_id: str, note: str):
            token = await page.evaluate("() => localStorage.getItem('token')")
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            open_resp = await page.request.post(f"{base_url}/api/checking/bills/{module_bill_id}/open", data={"page_session_id": f"iter120-{note}"}, headers=headers)
            print(f"Recheck open ({note}) status: {open_resp.status}")
            await page.wait_for_timeout(31000)
            verify_resp = await page.request.post(
                f"{base_url}/api/checking/bills/{module_bill_id}/verify",
                data={
                    "checked_status": "checked",
                    "comment": f"iter120 {note}",
                    "checkbox_confirmed": True,
                    "request_id": f"iter120-{note}-verify"
                },
                headers=headers
            )
            print(f"Recheck verify ({note}) status: {verify_resp.status}")

        # Desktop login
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print(f"Step 2: Login attempted, URL={page.url}")

        # Desktop release 40
        await page.goto(f"{base_url}/bills/{bill_id}")
        await page.wait_for_selector('[data-testid="bill-liability-panel"]', timeout=15000)
        print("Step 3: Bill detail loaded on desktop")

        await page.click('[data-testid="bill-release-retention"]', force=True)
        await page.wait_for_timeout(500)
        await page.fill('[data-testid="settlement-effective-date"]', '2028-03-10')
        await page.fill('[data-testid="settlement-event-amount"]', '40')
        await page.fill('[data-testid="settlement-event-reason"]', 'Desktop partial release 40')
        await page.click('[data-testid="settlement-event-save"]', force=True)
        await page.wait_for_timeout(1800)
        print("Step 4: Desktop retention release 40 saved")

        await page.screenshot(path="/app/test_reports/artifacts_iter120/ui_retained_flow/automation_output/20261026_095835_64247bbf7f57/desktop_after_release40.jpeg", type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="bill-pay-released"]', force=True)
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=10000)
        amount_val = await page.input_value('[data-testid="payment-amount"]')
        print(f"Step 5: Linked pay form opened with amount={amount_val}")

        await page.fill('[data-testid="payment-date"]', '2028-03-10')
        await page.click('[data-testid="payment-bank"]', force=True)
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="{bank_option_testid}"]', force=True)
        await page.fill('[data-testid="payment-reference"]', 'PHAUD120-PAY40-UI')
        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(2500)
        print(f"Step 6: Desktop linked payment submitted, URL={page.url}")

        await check_bill(bill_id, "after-desktop-pay40")

        # Mobile release 60 + pay60 + remittance20
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 7: Mobile viewport set")
        await page.goto(f"{base_url}/bills/{bill_id}")
        await page.wait_for_selector('[data-testid="bill-liability-panel"]', timeout=15000)

        await page.click('[data-testid="bill-release-retention"]', force=True)
        await page.wait_for_timeout(500)
        await page.fill('[data-testid="settlement-effective-date"]', '2028-04-10')
        await page.fill('[data-testid="settlement-event-amount"]', '60')
        await page.fill('[data-testid="settlement-event-reason"]', 'Mobile second release 60')
        await page.click('[data-testid="settlement-event-save"]', force=True)
        await page.wait_for_timeout(1800)
        print("Step 8: Mobile retention release 60 saved")

        await page.click('[data-testid="bill-pay-released"]', force=True)
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=10000)
        amount_val_mobile = await page.input_value('[data-testid="payment-amount"]')
        print(f"Step 9: Mobile linked pay form opened with amount={amount_val_mobile}")

        await page.fill('[data-testid="payment-date"]', '2028-04-10')
        await page.click('[data-testid="payment-bank"]', force=True)
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="{bank_option_testid}"]', force=True)
        await page.fill('[data-testid="payment-reference"]', 'PHAUD120-PAY60-UI')
        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(2500)
        print(f"Step 10: Mobile linked payment submitted, URL={page.url}")

        await check_bill(bill_id, "after-mobile-pay60")

        await page.goto(f"{base_url}/bills/{bill_id}")
        await page.wait_for_selector('[data-testid="bill-liability-panel"]', timeout=15000)
        await page.click('[data-testid="bill-remit-withholding"]', force=True)
        await page.wait_for_timeout(500)
        await page.fill('[data-testid="settlement-effective-date"]', '2028-04-15')
        await page.fill('[data-testid="settlement-event-amount"]', '20')
        await page.click('[data-testid="settlement-remittance-bank"]', force=True)
        await page.select_option('[data-testid="settlement-remittance-bank"]', '3d4be097-aba5-47dd-995c-6d87db3eddbc')
        await page.fill('[data-testid="settlement-remittance-reference"]', 'PHAUD120-TAX20-UI')
        await page.fill('[data-testid="settlement-event-reason"]', 'Withholding remittance 20')
        await page.click('[data-testid="settlement-event-save"]', force=True)
        await page.wait_for_timeout(2000)
        print("Step 11: Withholding remittance 20 saved")

        await check_bill(bill_id, "after-remit20")

        await page.goto(f"{base_url}/bills/{bill_id}")
        await page.wait_for_selector('[data-testid="bill-liability-panel"]', timeout=15000)
        settled = await page.locator('[data-testid="bill-settlement-closed"]').count()
        print(f"Step 12: Fully-settled label count={settled}")

        await page.screenshot(path="/app/test_reports/artifacts_iter120/ui_retained_flow/automation_output/20261026_095835_64247bbf7f57/mobile_after_remit20.jpeg", type="jpeg", quality=40, full_page=False)

        # Required error scan
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Retained UI flow failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print("Step 2: Logged in")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=20000)
        print("Step 3: Salary slips page opened")

        pay_buttons = await page.query_selector_all('[data-testid^="pay-btn-"]')
        if len(pay_buttons) > 0:
            await pay_buttons[0].click(force=True)
            await page.wait_for_selector('[data-testid="slip-payment-bank"]', timeout=10000)
            await page.wait_for_timeout(2500)

            bank_option_count = await page.evaluate("""() => {
                const sel = document.querySelector('[data-testid=\"slip-payment-bank\"]');
                return sel ? sel.options.length : 0;
            }""")
            print(f"Step 4: Bank option count in pay dialog = {bank_option_count}")

            if bank_option_count > 1:
                await page.select_option('[data-testid="slip-payment-bank"]', index=1)
                await page.fill('[data-testid="slip-payment-remarks"]', 'PHAUD116 desktop native bank payout retry')
                await page.click('[data-testid="confirm-pay-btn"]', force=True)
                await page.wait_for_timeout(1800)
                print("Step 5: Native salary payout submitted")
            else:
                print("Step 5: No selectable bank options in native payout dialog")

            await page.screenshot(path='/app/test_reports/artifacts_iter116/ui_desktop_retry/automation_output/20261026_080249_d69b486b3190/slip_pay_dialog_bank_options.jpeg', type="jpeg", quality=40, full_page=False)
        else:
            print("Step 4: No payable slips found")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)
        print("Step 6: Staff advances page opened")

        history_buttons = await page.query_selector_all('[data-testid^="advance-history-"]')
        if len(history_buttons) > 0:
            await history_buttons[0].click(force=True)
            await page.wait_for_selector('[data-testid="advance-history-dialog"]', timeout=10000)
            await page.screenshot(path='/app/test_reports/artifacts_iter116/ui_desktop_retry/automation_output/20261026_080249_d69b486b3190/advance_history_dialog.jpeg', type="jpeg", quality=40, full_page=False)
            print("Step 7: Advance history opened")
        else:
            print("Step 7: No advance history button found")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

        print('Desktop retry UI test completed')
    except Exception as e:
        print(f'Desktop retry UI test failed: {str(e)}')

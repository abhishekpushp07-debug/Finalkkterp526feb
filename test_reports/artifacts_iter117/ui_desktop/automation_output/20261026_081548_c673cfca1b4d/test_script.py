async def run_test(page, output_dir, page_url):
    staff_party_id = "183306c7-abc7-4fa4-8d76-a3a11c8ffcec"
    staff_id = "19bd79a5-7e14-4b7f-ac1e-132296119eee"
    slip_id = "add58642-089d-462c-8bab-6a69c8895359"
    site_id = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
    bank_id = "e4a77608-359d-494e-afac-ce03be4f1618"

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Desktop Step1: viewport set 1920x800")

        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)
        print("Desktop Step2: logged in")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=15000)
        await page.wait_for_timeout(1200)
        print("Desktop Step3: advances page loaded")

        overflow_list = await page.evaluate("""() => {
          const els = Array.from(document.querySelectorAll('[data-testid="staff-advances-page"] *')).filter(el => el.offsetParent !== null);
          const bad = els.filter(el => el.scrollWidth > el.clientWidth + 1);
          return bad.slice(0, 8).map(el => el.getAttribute('data-testid') || el.className || el.tagName);
        }""")
        print(f"Desktop overflow list issues: {overflow_list}")

        await page.click('[data-testid="new-advance-btn"]', force=True)
        await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
        await page.wait_for_timeout(300)
        print("Desktop Step4: new advance dialog opened")

        overflow_dialog = await page.evaluate("""() => {
          const root = document.querySelector('[data-testid="advance-action-dialog"]');
          if (!root) return ['dialog_missing'];
          const els = Array.from(root.querySelectorAll('*')).filter(el => el.offsetParent !== null);
          const bad = els.filter(el => el.scrollWidth > el.clientWidth + 1);
          return bad.slice(0, 8).map(el => el.getAttribute('data-testid') || el.className || el.tagName);
        }""")
        print(f"Desktop overflow dialog issues: {overflow_dialog}")

        await page.click('[data-testid="advance-staff-trigger"]', force=True)
        await page.wait_for_timeout(250)
        await page.fill('[data-testid="advance-staff-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="advance-staff-option-{staff_party_id}"]', force=True)
        await page.wait_for_timeout(200)

        await page.select_option('[data-testid="advance-site"]', site_id)
        await page.fill('[data-testid="advance-effective-date"]', '2027-03-15')
        await page.fill('[data-testid="advance-amount"]', '40')
        await page.select_option('[data-testid="advance-bank"]', bank_id)
        await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI advance40 bank')
        await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop/automation_output/20261026_081548_c673cfca1b4d/advance_create_dialog_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="advance-save"]', force=True)
        await page.wait_for_timeout(1600)
        print("Desktop Step5: advance create submitted")

        await page.click('[data-testid="advance-search"]', force=True)
        await page.fill('[data-testid="advance-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(1200)

        settle_btn = page.locator('[data-testid^="settle-"]').first
        await settle_btn.click(force=True)
        await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
        await page.select_option('[data-testid="advance-settlement-type"]', 'salary_recovery')
        await page.wait_for_timeout(300)
        await page.select_option('[data-testid="advance-salary-slip"]', slip_id)
        await page.fill('[data-testid="advance-amount"]', '20')
        await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI salary recovery20 mar31')
        await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop/automation_output/20261026_081548_c673cfca1b4d/advance_salary_recovery_dialog_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="advance-save"]', force=True)
        await page.wait_for_timeout(1700)
        print("Desktop Step6: salary recovery submitted")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=15000)
        await page.fill('[data-testid="filter-month"]', '2027-03')
        await page.wait_for_timeout(1200)
        print("Desktop Step7: salary slips loaded")

        await page.click(f'[data-testid="pay-btn-{slip_id}"]', force=True)
        await page.wait_for_selector('[data-testid="salary-slip-payment-dialog"]', timeout=12000)
        await page.fill('[data-testid="pay-amount"]', '100')
        await page.fill('[data-testid="slip-payment-date"]', '2027-04-05')
        await page.select_option('[data-testid="slip-payment-bank"]', bank_id)
        await page.fill('[data-testid="slip-payment-remarks"]', 'PHAUD117-UI desktop payout100')
        await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop/automation_output/20261026_081548_c673cfca1b4d/slip_payment_dialog_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="confirm-pay-btn"]', force=True)
        await page.wait_for_timeout(1700)
        print("Desktop Step8: desktop salary payout submitted")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=15000)
        await page.fill('[data-testid="advance-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(1000)
        await page.locator('[data-testid^="settle-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
        await page.select_option('[data-testid="advance-settlement-type"]', 'bank_refund')
        await page.fill('[data-testid="advance-effective-date"]', '2027-04-10')
        await page.fill('[data-testid="advance-amount"]', '20')
        await page.select_option('[data-testid="advance-bank"]', bank_id)
        await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI bank refund20 apr10')
        await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop/automation_output/20261026_081548_c673cfca1b4d/advance_bank_refund_dialog_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="advance-save"]', force=True)
        await page.wait_for_timeout(1700)
        print("Desktop Step9: bank refund submitted")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        await page.wait_for_timeout(700)

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-staff_advance"]', force=True)

        await page.fill('[data-testid="payment-date"]', '2027-04-12')
        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.click(f'[data-testid="payment-site-option-{site_id}"]', force=True)

        await page.click('[data-testid="payment-party-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-party-type-option-staff"]', force=True)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(250)
        await page.fill('[data-testid="payment-party-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(350)
        await page.click(f'[data-testid="payment-party-option-{staff_party_id}"]', force=True)

        cash_switch = page.locator('[data-testid="is-cash-switch"]')
        aria_checked = await cash_switch.get_attribute('aria-checked')
        if aria_checked != 'true':
            await cash_switch.click(force=True)
            await page.wait_for_timeout(150)

        await page.fill('[data-testid="payment-remarks"]', 'PHAUD117-UI generic cash advance10')
        await page.fill('[data-testid="payment-amount"]', '10')
        await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop/automation_output/20261026_081548_c673cfca1b4d/payment_generic_cash_dialog_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1800)
        print("Desktop Step10: generic cash payment submitted")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Desktop flow failed: {str(e)}")

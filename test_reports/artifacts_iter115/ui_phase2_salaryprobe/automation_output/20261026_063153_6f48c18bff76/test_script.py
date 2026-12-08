async def run_test(page, output_dir, page_url):
    import time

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
        await page.click('[data-testid="payment-type-option-staff_salary"]', force=True)

        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid^="payment-site-option-"]', force=True)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.fill('[data-testid="payment-party-search"]', 'PH2V114 Staff S3')
        await page.wait_for_timeout(500)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(1200)

        slip_count = await page.locator('[data-testid^="slip-link-"]').count()
        print(f"Slip options count after targeted search={slip_count}")

        if slip_count > 0:
            await page.locator('[data-testid^="slip-link-"]').first.click(force=True)
            await page.fill('[data-testid="payment-amount"]', '999999')
            await page.fill('[data-testid="payment-date"]', '2026-12-31')
            await page.fill('[data-testid="payment-remarks"]', f"UI115_SALARY_ERR_{int(time.time())}")
            await page.click('[data-testid="payment-bank"]', force=True)
            await page.wait_for_timeout(250)
            await page.click('[data-testid^="payment-bank-option-"]', force=True)
            await page.click('[data-testid="submit-payment-btn"]', force=True)
            await page.wait_for_timeout(1200)

            if await page.locator('[data-testid="payment-save-error"]').count() > 0:
                msg = await page.locator('[data-testid="payment-save-error"]').inner_text()
                print(f"PASS: overpay inline error shown: {msg}")
            else:
                print('FAIL: expected overpay inline error missing')

            await page.click('[data-testid="payment-type"]', force=True)
            await page.wait_for_timeout(250)
            await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)
            await page.wait_for_timeout(500)
            stale = await page.locator('[data-testid^="slip-link-"]').count()
            print(f"Stale slip links after switch={stale}")
        else:
            print('WARN: no pending salary slip found for targeted staff')

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2_salaryprobe/automation_output/20261026_063153_6f48c18bff76/salary_probe_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')
    except Exception as e:
        print(f'FAIL: salary probe {str(e)}')

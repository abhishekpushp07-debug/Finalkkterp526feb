async def run_test(page, output_dir, page_url):
    import time

    async def api_get(path):
        return await page.evaluate("""async (path) => {
            const token = localStorage.getItem('token');
            const res = await fetch(path, {headers: {Authorization: `Bearer ${token}`}});
            let data = {};
            try { data = await res.json(); } catch(e) {}
            return {status: res.status, data};
        }""", path)

    async def pick_first_option(trigger_tid, option_prefix):
        await page.click(trigger_tid, force=True)
        await page.wait_for_timeout(250)
        opt = page.locator(option_prefix).first
        await opt.click(force=True)
        await page.wait_for_timeout(250)
        tid = await opt.get_attribute('data-testid')
        return tid

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('PASS: Login once complete')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)

        overflow_desktop = await page.evaluate("""() => document.documentElement.scrollWidth > window.innerWidth""")
        print(f"Desktop overflow={overflow_desktop}")

        # loan flow desktop
        await pick_first_option('[data-testid="payment-type"]', '[data-testid="payment-type-option-loan_repayment"]')

        # pick site explicitly first (safety for save)
        site_tid = await pick_first_option('[data-testid="payment-site"]', '[data-testid^="payment-site-option-"]')
        print(f"Selected site option {site_tid}")

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(900)

        loan_btn = page.locator('[data-testid^="loan-link-"]').first
        if await loan_btn.count() == 0:
            raise Exception('No loan-link options shown after lender party selection')

        await loan_btn.click(force=True)
        loan_tid = await loan_btn.get_attribute('data-testid')
        loan_id = loan_tid.replace('loan-link-', '') if loan_tid else ''

        # check auto-site behavior after selecting source
        site_text = await page.locator('[data-testid="payment-site"]').inner_text()
        print(f"Site trigger text after source select: {site_text}")

        await page.fill('[data-testid="loan-payment-principal"]', '1000')
        await page.fill('[data-testid="loan-payment-interest"]', '100')
        await page.fill('[data-testid="payment-date"]', '2026-12-26')
        remark = f"UI115_LOAN_DESK_{int(time.time())}"
        await page.fill('[data-testid="payment-remarks"]', remark)

        bank_tid = await pick_first_option('[data-testid="payment-bank"]', '[data-testid^="payment-bank-option-"]')
        bank_id = bank_tid.replace('payment-bank-option-', '') if bank_tid else ''

        before_loan = await api_get(f"/api/loans-v2/{loan_id}")
        before_bank = await api_get(f"/api/reports/bank-book?bank_account_id={bank_id}&from_date=2026-12-26&to_date=2026-12-26")

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1200)
        current = page.url
        if current.endswith('/payments/new') or '/payments/new' in current:
            print(f"FAIL: Desktop save stayed on form url={current}")
        else:
            print(f"PASS: Desktop save navigated url={current}")

        payments_resp = await api_get('/api/payments?limit=200&page=1')
        rows = (payments_resp.get('data') or {}).get('payments', [])
        hit = next((r for r in rows if (r.get('remarks') or '') == remark), None)
        if hit:
            print(f"PASS: Desktop payment persisted id={hit.get('id')} source_loan_id={hit.get('source_loan_id')} principal={hit.get('loan_allocation_principal')} interest={hit.get('loan_allocation_interest')}")
        else:
            print('FAIL: Desktop payment not found by remark in first 200 rows')

        after_loan = await api_get(f"/api/loans-v2/{loan_id}")
        after_bank = await api_get(f"/api/reports/bank-book?bank_account_id={bank_id}&from_date=2026-12-26&to_date=2026-12-26")
        print(f"Loan stats delta before={before_loan.get('data',{}).get('stats',{})} after={after_loan.get('data',{}).get('stats',{})}")
        print(f"Bank day before={before_bank.get('data',{}).get('banks',[])} after={after_bank.get('data',{}).get('banks',[])}")

        # salary + overpay
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        await pick_first_option('[data-testid="payment-type"]', '[data-testid="payment-type-option-staff_salary"]')
        await pick_first_option('[data-testid="payment-site"]', '[data-testid^="payment-site-option-"]')

        # iterate a few staff parties until slips appear
        found_slip = False
        for _i in range(4):
            await page.click('[data-testid="payment-party-trigger"]', force=True)
            await page.wait_for_timeout(300)
            opt = page.locator('[data-testid^="payment-party-option-"]').nth(_i)
            if await opt.count() == 0:
                break
            await opt.click(force=True)
            await page.wait_for_timeout(900)
            if await page.locator('[data-testid^="slip-link-"]').count() > 0:
                found_slip = True
                break

        if found_slip:
            await page.locator('[data-testid^="slip-link-"]').first.click(force=True)
            await page.fill('[data-testid="payment-amount"]', '999999')
            await page.fill('[data-testid="payment-date"]', '2026-12-27')
            await page.fill('[data-testid="payment-remarks"]', f"UI115_SALARY_OVR_{int(time.time())}")
            await pick_first_option('[data-testid="payment-bank"]', '[data-testid^="payment-bank-option-"]')
            await page.click('[data-testid="submit-payment-btn"]', force=True)
            await page.wait_for_timeout(1000)
            if await page.locator('[data-testid="payment-save-error"]').count() > 0:
                txt = await page.locator('[data-testid="payment-save-error"]').inner_text()
                print(f"PASS: Salary overpay inline error shown: {txt}")
            else:
                print('FAIL: Salary overpay inline error not visible')
        else:
            print('WARN: Could not find any staff party with pending slip in first 4 options')

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)
        await page.wait_for_timeout(350)
        stale_links = await page.locator('[data-testid^="slip-link-"]').count()
        print(f"Stale salary link count after switch={stale_links}")

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2_retry/automation_output/20261026_062959_90f345ca838e/desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # mobile same browser session
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        overflow_mobile = await page.evaluate("""() => document.documentElement.scrollWidth > window.innerWidth""")
        print(f"Mobile overflow={overflow_mobile}")

        await pick_first_option('[data-testid="payment-type"]', '[data-testid="payment-type-option-loan_repayment"]')
        await pick_first_option('[data-testid="payment-site"]', '[data-testid^="payment-site-option-"]')
        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(900)
        mloan_btn = page.locator('[data-testid^="loan-link-"]').first
        if await mloan_btn.count() > 0:
            await mloan_btn.click(force=True)
            await page.fill('[data-testid="loan-payment-principal"]', '120')
            await page.fill('[data-testid="loan-payment-interest"]', '12')
            await page.fill('[data-testid="payment-date"]', '2026-12-28')
            await page.fill('[data-testid="payment-remarks"]', f"UI115_LOAN_MOB_{int(time.time())}")
            await pick_first_option('[data-testid="payment-bank"]', '[data-testid^="payment-bank-option-"]')
            await page.click('[data-testid="submit-payment-btn"]', force=True)
            await page.wait_for_timeout(1200)
            cur2 = page.url
            if '/payments/new' in cur2:
                print(f"FAIL: Mobile save stayed on form url={cur2}")
            else:
                print(f"PASS: Mobile save navigated url={cur2}")
        else:
            print('WARN: No mobile loan-link options found')

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2_retry/automation_output/20261026_062959_90f345ca838e/mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

    except Exception as e:
        print(f'FAIL: Retry UI phase2 flow {str(e)}')

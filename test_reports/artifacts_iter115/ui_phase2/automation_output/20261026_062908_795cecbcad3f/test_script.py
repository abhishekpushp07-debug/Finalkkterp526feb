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

    try:
        # Login once
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('PASS: Logged in once for shared browser session')

        # Desktop overflow check
        overflow_desktop = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            doc: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Desktop overflow flags: {overflow_desktop}")

        # Desktop loan split save
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)
        print('PASS: Selected loan repayment type')

        # Party select (lender)
        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(1200)
        print('PASS: Selected lender party')

        # Select first linked loan
        loan_btn = page.locator('[data-testid^="loan-link-"]').first
        await loan_btn.click(force=True)
        await page.wait_for_timeout(500)
        loan_testid = await loan_btn.get_attribute('data-testid')
        loan_id = loan_testid.replace('loan-link-', '') if loan_testid else ''

        await page.fill('[data-testid="loan-payment-principal"]', '1000')
        await page.fill('[data-testid="loan-payment-interest"]', '100')

        # Set payment date and unique remarks
        await page.fill('[data-testid="payment-date"]', '2026-12-22')
        remark = f"UI115_LOAN_{int(time.time())}"
        await page.fill('[data-testid="payment-remarks"]', remark)

        # ensure bank selected
        await page.click('[data-testid="payment-bank"]', force=True)
        await page.wait_for_timeout(250)
        bank_opt = page.locator('[data-testid^="payment-bank-option-"]').first
        bank_testid = await bank_opt.get_attribute('data-testid')
        bank_id = bank_testid.replace('payment-bank-option-', '') if bank_testid else ''
        await bank_opt.click(force=True)

        # fetch before loan stats and bank debit
        before_loan = await api_get(f"/api/loans-v2/{loan_id}") if loan_id else {"status": 0, "data": {}}
        before_bank = await api_get(f"/api/reports/bank-book?bank_account_id={bank_id}&from_date=2026-12-22&to_date=2026-12-22") if bank_id else {"status": 0, "data": {}}

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_url('**/payments**', timeout=20000)
        print('PASS: Desktop loan split payment saved')

        # verify payment linkage + amount from API list
        payments_resp = await api_get('/api/payments?limit=50&page=1')
        rows = (payments_resp.get('data') or {}).get('payments', [])
        hit = None
        for row in rows:
            if (row.get('remarks') or '') == remark:
                hit = row
                break
        if hit:
            print(f"PASS: Saved payment found id={hit.get('id')}")
            print(f"Link fields source_loan_id={hit.get('source_loan_id')} principal={hit.get('loan_allocation_principal')} interest={hit.get('loan_allocation_interest')}")
        else:
            print('FAIL: Saved payment row with unique remark not found in first page')

        after_loan = await api_get(f"/api/loans-v2/{loan_id}") if loan_id else {"status": 0, "data": {}}
        after_bank = await api_get(f"/api/reports/bank-book?bank_account_id={bank_id}&from_date=2026-12-22&to_date=2026-12-22") if bank_id else {"status": 0, "data": {}}
        print(f"Loan stats before={before_loan.get('data',{}).get('stats',{})} after={after_loan.get('data',{}).get('stats',{})}")
        print(f"Bank book before={before_bank.get('data',{}).get('banks',[])} after={after_bank.get('data',{}).get('banks',[])}")

        # Salary source + overpay inline error + stale clear
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-staff_salary"]', force=True)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(1200)

        slip_btn = page.locator('[data-testid^="slip-link-"]').first
        if await slip_btn.count() > 0:
            await slip_btn.click(force=True)
            await page.fill('[data-testid="payment-amount"]', '999999')
            await page.fill('[data-testid="payment-date"]', '2026-12-23')
            await page.fill('[data-testid="payment-remarks"]', f"UI115_SALARY_OVERPAY_{int(time.time())}")
            await page.click('[data-testid="payment-bank"]', force=True)
            await page.wait_for_timeout(250)
            await page.click('[data-testid^="payment-bank-option-"]', force=True)
            await page.click('[data-testid="submit-payment-btn"]', force=True)
            await page.wait_for_timeout(1000)
            if await page.locator('[data-testid="payment-save-error"]').count() > 0:
                err = await page.locator('[data-testid="payment-save-error"]').inner_text()
                print(f"PASS: Salary overpay blocked with inline error: {err}")
            else:
                print('WARN: Expected salary overpay inline error not visible')
        else:
            print('WARN: No salary slip links found for selected staff party')

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)
        await page.wait_for_timeout(400)
        stale_count = await page.locator('[data-testid^="slip-link-"]').count()
        print(f"Switch type stale salary links count={stale_count}")

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2/automation_output/20261026_062908_795cecbcad3f/desktop_1920x800_after_flows.jpeg', type="jpeg", quality=40, full_page=False)

        # Mobile reuse same login session
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        overflow_mobile = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            doc: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Mobile overflow flags: {overflow_mobile}")

        # Mobile real save with loan split
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)
        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(1200)

        mobile_loan_btn = page.locator('[data-testid^="loan-link-"]').first
        if await mobile_loan_btn.count() > 0:
            await mobile_loan_btn.click(force=True)
            await page.fill('[data-testid="loan-payment-principal"]', '120')
            await page.fill('[data-testid="loan-payment-interest"]', '12')
            await page.fill('[data-testid="payment-date"]', '2026-12-24')
            await page.fill('[data-testid="payment-remarks"]', f"UI115_LOAN_MOBILE_{int(time.time())}")
            await page.click('[data-testid="payment-bank"]', force=True)
            await page.wait_for_timeout(250)
            await page.click('[data-testid^="payment-bank-option-"]', force=True)
            await page.click('[data-testid="submit-payment-btn"]', force=True)
            await page.wait_for_timeout(1500)
            await page.wait_for_url('**/payments**', timeout=20000)
            print('PASS: Mobile loan split payment saved')
        else:
            print('WARN: Mobile loan link not available; save flow skipped')

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2/automation_output/20261026_062908_795cecbcad3f/mobile_390x844_after_flows.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

    except Exception as e:
        print(f'FAIL: UI phase2 flow {str(e)}')

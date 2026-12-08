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
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('PASS: login')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)

        # payment type selector may already be loan in this environment; set explicitly when option visible
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(300)
        if await page.locator('[data-testid="payment-type-option-loan_repayment"]').count() > 0:
            await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)
            print('PASS: loan type selected via option')
        else:
            print('WARN: loan option list not visible; continuing with current selected type')

        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(300)
        site_opt = page.locator('[data-testid^="payment-site-option-"]').first
        if await site_opt.count() == 0:
            raise Exception('No site options available')
        await site_opt.click(force=True)
        print('PASS: site selected')

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(350)
        party_opt = page.locator('[data-testid^="payment-party-option-"]').first
        if await party_opt.count() == 0:
            raise Exception('No party options visible')
        await party_opt.click(force=True)
        await page.wait_for_timeout(1200)
        print('PASS: party selected')

        loan_btn = page.locator('[data-testid^="loan-link-"]').first
        if await loan_btn.count() == 0:
            raise Exception('No linked loan button available')
        await loan_btn.click(force=True)
        loan_tid = await loan_btn.get_attribute('data-testid')
        loan_id = loan_tid.replace('loan-link-', '') if loan_tid else ''

        await page.fill('[data-testid="loan-payment-principal"]', '250')
        await page.fill('[data-testid="loan-payment-interest"]', '25')
        await page.fill('[data-testid="payment-date"]', '2026-12-29')
        remark = f"UI115_SAVE_{int(time.time())}"
        await page.fill('[data-testid="payment-remarks"]', remark)

        await page.click('[data-testid="payment-bank"]', force=True)
        await page.wait_for_timeout(300)
        bank_opt = page.locator('[data-testid^="payment-bank-option-"]').first
        if await bank_opt.count() == 0:
            raise Exception('No bank options visible')
        bank_tid = await bank_opt.get_attribute('data-testid')
        bank_id = bank_tid.replace('payment-bank-option-', '') if bank_tid else ''
        await bank_opt.click(force=True)

        before = await api_get(f"/api/loans-v2/{loan_id}")
        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1500)
        cur = page.url
        print(f'After submit url={cur}')

        if '/payments/new' in cur:
            print('FAIL: still on new form, save likely blocked')
        else:
            print('PASS: left new form after submit')

        lst = await api_get('/api/payments?limit=200&page=1')
        rows = (lst.get('data') or {}).get('payments', [])
        hit = next((r for r in rows if (r.get('remarks') or '') == remark), None)
        if hit:
            print(f"PASS: saved payment located id={hit.get('id')} srcLoan={hit.get('source_loan_id')} principal={hit.get('loan_allocation_principal')} interest={hit.get('loan_allocation_interest')}")
        else:
            print('FAIL: saved payment not found by remark in list page1')

        after = await api_get(f"/api/loans-v2/{loan_id}")
        bank = await api_get(f"/api/reports/bank-book?bank_account_id={bank_id}&from_date=2026-12-29&to_date=2026-12-29")
        print(f"Loan before stats={before.get('data',{}).get('stats',{})}")
        print(f"Loan after stats={after.get('data',{}).get('stats',{})}")
        print(f"Bank day rows={bank.get('data',{}).get('banks',[])}")

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2_saveprobe/automation_output/20261026_063057_c19f9d8467f4/desktop_saveprobe_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')
    except Exception as e:
        print(f'FAIL: save probe {str(e)}')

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
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)

        overflow_mobile = await page.evaluate("""() => document.documentElement.scrollWidth > window.innerWidth""")
        print(f"Mobile overflow={overflow_mobile}")

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="payment-type-option-loan_repayment"]', force=True)

        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid^="payment-site-option-"]', force=True)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        await page.click('[data-testid^="payment-party-option-"]', force=True)
        await page.wait_for_timeout(900)

        loan_btn = page.locator('[data-testid^="loan-link-"]').first
        await loan_btn.click(force=True)
        loan_tid = await loan_btn.get_attribute('data-testid')
        loan_id = loan_tid.replace('loan-link-', '') if loan_tid else ''

        await page.fill('[data-testid="loan-payment-principal"]', '120')
        await page.fill('[data-testid="loan-payment-interest"]', '12')
        await page.fill('[data-testid="payment-date"]', '2026-12-30')
        remark = f"UI115_MOBILE_{int(time.time())}"
        await page.fill('[data-testid="payment-remarks"]', remark)

        await page.click('[data-testid="payment-bank"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid^="payment-bank-option-"]', force=True)

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1500)
        cur = page.url
        print(f"Mobile submit url={cur}")

        lst = await api_get('/api/payments?limit=100&page=1')
        rows = (lst.get('data') or {}).get('payments', [])
        hit = next((r for r in rows if (r.get('remarks') or '') == remark), None)
        if hit:
            print(f"PASS: mobile payment found id={hit.get('id')} source_loan_id={hit.get('source_loan_id')}")
            det = await api_get(f"/api/payments/{hit.get('id')}")
            print(f"Mobile detail allocation_principal={(det.get('data') or {}).get('payment',{}).get('allocation_principal')} allocation_interest={(det.get('data') or {}).get('payment',{}).get('allocation_interest')}")
        else:
            print('FAIL: mobile payment not found by remark')

        await page.screenshot(path='/app/test_reports/artifacts_iter115/ui_phase2_mobileprobe/automation_output/20261026_063132_c3e091a7d9a7/mobile_390x844_saveprobe.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')
    except Exception as e:
        print(f'FAIL: mobile save probe {str(e)}')

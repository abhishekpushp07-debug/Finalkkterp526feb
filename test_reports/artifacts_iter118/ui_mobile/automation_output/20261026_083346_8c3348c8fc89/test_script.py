async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step M1: Mobile viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        print("Step M2: Logged in")

        # Check existing mobile payment before creating
        await page.goto('https://sitepe-ultimate.preview.emergentagent.com/salary/payments', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="salary-payments-page"]', timeout=20000)

        existing = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const r = await fetch('/api/salary-v2/payments?staff_id=19bd79a5-7e14-4b7f-ac1e-132296119eee&month=2027-03&limit=200', { headers });
          const j = await r.json();
          const list = j.payments || [];
          const mobile = list.find(p => Number(p.amount)===100 && (p.remarks||'').toLowerCase().includes('mobile')) || null;
          return { status: r.status, mobile, payments: list };
        }''')
        print(f"Step M3 prestate: {existing}")

        if not existing.get('mobile'):
            await page.click('[data-testid="new-payment-btn"]', force=True)
            await page.wait_for_selector('[data-testid="native-salary-payment-dialog"]', timeout=10000)
            await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_mobile/automation_output/20261026_083346_8c3348c8fc89/mobile_payment_form_390x844.jpeg', type="jpeg", quality=40, full_page=False)

            # staff select
            await page.click('[data-testid="native-salary-staff"]', force=True)
            await page.wait_for_timeout(200)
            await page.click('[data-testid="native-salary-staff-option-19bd79a5-7e14-4b7f-ac1e-132296119eee"]', force=True)
            await page.wait_for_timeout(500)

            # slip select
            await page.click('[data-testid="native-salary-slip"]', force=True)
            await page.wait_for_timeout(200)
            await page.click('[data-testid="native-pay-slip-add58642-089d-462c-8bab-6a69c8895359"]', force=True)

            await page.fill('[data-testid="native-salary-amount"]', '100')
            await page.fill('[data-testid="native-salary-date"]', '2027-04-06')
            await page.select_option('[data-testid="native-salary-payment-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
            await page.fill('[data-testid="native-salary-reference"]', 'PHAUD117 mobile payout100 iter118')

            resp_task = page.wait_for_response(lambda r: '/api/salary-v2/payments' in r.url and r.request.method == 'POST', timeout=20000)
            await page.click('[data-testid="native-salary-save"]', force=True)
            resp = await resp_task
            body = None
            try:
                body = await resp.json()
            except Exception:
                body = {"parse": "failed"}
            print(f"Step M4 save response status/body: {resp.status} / {body}")
            await page.wait_for_timeout(1800)
        else:
            print("Step M4 skipped: mobile payment already exists")

        # Verify list + overflow
        await page.goto('https://sitepe-ultimate.preview.emergentagent.com/salary/payments', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="salary-payments-page"]', timeout=20000)
        overflow = await page.evaluate('''() => ({
          htmlScrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          overflow: document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Step M5 overflow: {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_mobile/automation_output/20261026_083346_8c3348c8fc89/mobile_payments_list_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        final_state = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const r = await fetch('/api/salary-v2/payments?staff_id=19bd79a5-7e14-4b7f-ac1e-132296119eee&month=2027-03&limit=200', { headers });
          const j = await r.json();
          const list = j.payments || [];
          const mobile = list.find(p => Number(p.amount)===100 && (p.remarks||'').toLowerCase().includes('mobile')) || null;
          return { status: r.status, mobile, payments: list };
        }''')
        print(f"FINAL_STATE_M: {final_state}")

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
        print(f"Mobile flow failed: {str(e)}")

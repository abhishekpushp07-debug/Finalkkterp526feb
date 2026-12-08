async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        network_events = []
        api_posts = []

        def _on_response(resp):
            url = resp.url
            if "/api/masters/smart/parties" in url:
                network_events.append(url)
            if "/api/staff-advances" in url or "/api/salary-v2/payments" in url:
                api_posts.append({"url": url, "status": resp.status})

        page.on("response", _on_response)

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', "XX0000")
        await page.fill('[data-testid="login-phone"]', "1")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        print("Step 2: Login submitted")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)
        print("Step 3: Advances page loaded")

        # Existing state probe via API in browser context
        state = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const ids = {
            staff_party_id: '183306c7-abc7-4fa4-8d76-a3a11c8ffcec',
            staff_id: '19bd79a5-7e14-4b7f-ac1e-132296119eee',
            bank_id: 'e4a77608-359d-494e-afac-ce03be4f1618',
            march_slip_id: 'add58642-089d-462c-8bab-6a69c8895359'
          };
          const advRes = await fetch(`/api/staff-advances?staff_party_id=${ids.staff_party_id}&date_from=2027-03-01&date_to=2027-04-30&limit=200`, { headers });
          const advJson = await advRes.json();
          const advances = advJson.advances || [];
          const uiAdvance = advances.find(a => Number(a.amount) === 40 && (a.remarks || '').includes('PHAUD117')) || null;

          let uiAdvanceDetail = null;
          if (uiAdvance?.id) {
            const det = await fetch(`/api/staff-advances/${uiAdvance.id}`, { headers });
            uiAdvanceDetail = await det.json();
          }

          const payRes = await fetch(`/api/salary-v2/payments?staff_id=${ids.staff_id}&month=2027-03&limit=200`, { headers });
          const payJson = await payRes.json();
          const payments = payJson.payments || [];

          return {
            ids,
            adv_status: advRes.status,
            pay_status: payRes.status,
            advance_id: uiAdvance?.id || null,
            settlements: uiAdvanceDetail?.settlements || [],
            payments
          };
        }''')
        print(f"Step 4: Existing state fetched: {state}")

        advance_id = state.get("advance_id")

        if not advance_id:
            await page.click('[data-testid="new-advance-btn"]', force=True)
            await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
            print("Step 5: New advance dialog opened")

            await page.click('[data-testid="advance-staff-trigger"]', force=True)
            await page.wait_for_timeout(200)
            await page.wait_for_selector('[data-testid="advance-staff-search"]', timeout=7000)

            focused_testid = await page.evaluate("""() => document.activeElement?.getAttribute('data-testid') || ''""")
            print(f"Step 6: Focused element after dropdown open: {focused_testid}")

            await page.locator('[data-testid="advance-staff-search"]').press_sequentially('183306c7-abc7-4fa4-8d76-a3a11c8ffcec')
            await page.wait_for_timeout(800)
            await page.click('[data-testid="advance-staff-option-183306c7-abc7-4fa4-8d76-a3a11c8ffcec"]', force=True)
            await page.wait_for_timeout(400)

            post_select_calls_before = len(network_events)
            await page.wait_for_timeout(5000)
            post_select_calls_after = len(network_events)
            print(f"Step 7: Party search requests in 5s window: {post_select_calls_after - post_select_calls_before}")

            trigger_text = await page.locator('[data-testid="advance-staff-trigger"]').inner_text()
            print(f"Step 8: Trigger text after selection: {trigger_text}")

            await page.select_option('[data-testid="advance-site"]', value='5a8493be-57c7-4e64-9fc6-1ac0ec06c942')
            await page.fill('[data-testid="advance-effective-date"]', '2027-03-01')
            await page.fill('[data-testid="advance-amount"]', '40')
            await page.select_option('[data-testid="advance-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
            await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI advance40 iter118')

            await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_desktop/automation_output/20261026_083124_df507130953f/advance_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
            await page.click('[data-testid="advance-save"]', force=True)
            await page.wait_for_timeout(1500)
            print("Step 9: Advance save attempted")

            # refetch created advance id
            refetch = await page.evaluate('''async () => {
              const token = localStorage.getItem('token');
              const headers = token ? { Authorization: `Bearer ${token}` } : {};
              const staff_party_id = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
              const r = await fetch(`/api/staff-advances?staff_party_id=${staff_party_id}&date_from=2027-03-01&date_to=2027-04-30&limit=200`, { headers });
              const j = await r.json();
              const adv = (j.advances || []).find(a => Number(a.amount) === 40 && (a.remarks || '').includes('PHAUD117'));
              return { status: r.status, advance_id: adv?.id || null, source_payment_id: adv?.source_payment_id || null };
            }''')
            print(f"Step 10: Advance refetch result: {refetch}")
            advance_id = refetch.get('advance_id')

        if advance_id:
            # Open settle dialog
            settle_btn = f'[data-testid="settle-{advance_id}"]'
            if await page.locator(settle_btn).count() > 0:
                await page.click(settle_btn, force=True)
                await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                print("Step 11: Settle dialog opened")

                # salary recovery 20 if missing
                detail = await page.evaluate(f'''async () => {{
                    const token = localStorage.getItem('token');
                    const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
                    const d = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
                    const j = await d.json();
                    const settlements = j.settlements || [];
                    const hasRecovery = settlements.some(s => s.settlement_type === 'salary_recovery' && Number(s.amount) === 20);
                    const hasRefund = settlements.some(s => s.settlement_type === 'bank_refund' && Number(s.amount) === 20);
                    return {{ hasRecovery, hasRefund }};
                }}''')
                print(f"Step 12: Existing settlements: {detail}")

                if not detail.get('hasRecovery'):
                    await page.select_option('[data-testid="advance-settlement-type"]', value='salary_recovery')
                    await page.wait_for_timeout(300)
                    await page.select_option('[data-testid="advance-salary-slip"]', value='add58642-089d-462c-8bab-6a69c8895359')
                    await page.fill('[data-testid="advance-amount"]', '20')
                    await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 salary recovery 20')
                    # date may be readonly after salary_recovery; try fill gracefully
                    if await page.locator('[data-testid="advance-effective-date"]').is_editable():
                        await page.fill('[data-testid="advance-effective-date"]', '2027-03-31')
                    await page.click('[data-testid="advance-save"]', force=True)
                    await page.wait_for_timeout(1500)
                    print("Step 13: Salary recovery save attempted")

                # Re-open for bank refund after salary operations later

        # Salary slips final 22 payment
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=20000)
        await page.fill('[data-testid="filter-month"]', '2027-03')
        await page.wait_for_timeout(1000)

        pay_selector = '[data-testid="pay-btn-add58642-089d-462c-8bab-6a69c8895359"]'
        if await page.locator(pay_selector).count() > 0:
            await page.click(pay_selector, force=True)
            await page.wait_for_selector('[data-testid="salary-slip-payment-dialog"]', timeout=8000)
            await page.fill('[data-testid="pay-amount"]', '22')
            await page.fill('[data-testid="slip-payment-date"]', '2027-04-07')
            await page.select_option('[data-testid="slip-payment-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
            await page.fill('[data-testid="slip-payment-remarks"]', 'PHAUD117 final 22')
            await page.click('[data-testid="confirm-pay-btn"]', force=True)
            await page.wait_for_timeout(1600)
            print("Step 14: Final salary 22 payment attempted")
        else:
            print("Step 14: Final 22 payment button not visible (possibly already settled)")

        # Bank refund 20
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)
        if advance_id and await page.locator(f'[data-testid="settle-{advance_id}"]').count() > 0:
            await page.click(f'[data-testid="settle-{advance_id}"]', force=True)
            await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
            await page.select_option('[data-testid="advance-settlement-type"]', value='bank_refund')
            await page.fill('[data-testid="advance-effective-date"]', '2027-04-10')
            await page.fill('[data-testid="advance-amount"]', '20')
            await page.select_option('[data-testid="advance-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
            await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 bank refund 20')
            await page.click('[data-testid="advance-save"]', force=True)
            await page.wait_for_timeout(1500)
            print("Step 15: Bank refund 20 attempted")

        # Overflow check + screenshot
        overflow = await page.evaluate('''() => ({
          bodyScrollWidth: document.body.scrollWidth,
          innerWidth: window.innerWidth,
          hasRightOverflow: document.body.scrollWidth > window.innerWidth || document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Step 16: Overflow check: {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_desktop/automation_output/20261026_083124_df507130953f/advances_list_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        # Final status probe
        final_probe = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const ids = {
            staff_party_id: '183306c7-abc7-4fa4-8d76-a3a11c8ffcec',
            staff_id: '19bd79a5-7e14-4b7f-ac1e-132296119eee',
            bank_id: 'e4a77608-359d-494e-afac-ce03be4f1618'
          };
          const advRes = await fetch(`/api/staff-advances?staff_party_id=${ids.staff_party_id}&date_from=2027-03-01&date_to=2027-04-30&limit=200`, { headers });
          const adv = await advRes.json();
          const target = (adv.advances || []).find(a => Number(a.amount) === 40 && (a.remarks || '').includes('PHAUD117'));
          let detail = null;
          if (target?.id) {
            const d = await fetch(`/api/staff-advances/${target.id}`, { headers });
            detail = await d.json();
          }
          const payRes = await fetch(`/api/salary-v2/payments?staff_id=${ids.staff_id}&month=2027-03&limit=200`, { headers });
          const pay = await payRes.json();
          const bankRes = await fetch(`/api/reports/bank-book?bank_account_id=${ids.bank_id}&from_date=2027-03-01&to_date=2027-04-30`, { headers });
          const bank = await bankRes.json();
          return {
            statuses: {adv: advRes.status, pay: payRes.status, bank: bankRes.status},
            advance: target || null,
            settlements: detail?.settlements || [],
            payments: pay.payments || [],
            bank: (bank.banks || [])[0] || null
          };
        }''')
        print(f"FINAL_PROBE: {final_probe}")
        print(f"API_POSTS_CAPTURED: {api_posts}")

    except Exception as e:
        print(f"Desktop flow failed: {str(e)}")

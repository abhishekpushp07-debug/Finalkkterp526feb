async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step A1: Desktop viewport set")

        party_calls = []
        captured_posts = []

        def on_response(resp):
            u = resp.url
            if "/api/masters/smart/parties" in u:
                party_calls.append({"url": u, "status": resp.status})
            if resp.request.method == "POST" and (
                "/api/staff-advances" in u or "/api/salary-v2/payments" in u
            ):
                captured_posts.append({"url": u, "status": resp.status})

        page.on("response", on_response)

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        print("Step A2: Logged in")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)

        state = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const partyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const staffId = '19bd79a5-7e14-4b7f-ac1e-132296119eee';
          const bankId = 'e4a77608-359d-494e-afac-ce03be4f1618';
          const advRes = await fetch(`/api/staff-advances?limit=200&search=PHAUD117`, { headers });
          const advJson = await advRes.json();
          const advances = advJson.advances || [];
          const ui40 = advances.find(a => a.staff_party_id === partyId && Number(a.amount) === 40);
          let detail = null;
          if (ui40?.id) {
            const detRes = await fetch(`/api/staff-advances/${ui40.id}`, { headers });
            detail = await detRes.json();
          }
          const payRes = await fetch(`/api/salary-v2/payments?staff_id=${staffId}&month=2027-03&limit=200`, { headers });
          const payJson = await payRes.json();
          const pays = payJson.payments || [];
          const hasMobile100 = pays.some(p => Number(p.amount)===100 && (p.remarks||'').toLowerCase().includes('mobile'));
          const hasFinal22 = pays.some(p => Number(p.amount)===22);
          return {
            adv_status: advRes.status,
            pay_status: payRes.status,
            advance: ui40 || null,
            settlements: detail?.settlements || [],
            hasMobile100,
            hasFinal22,
            payments: pays,
            partyId, staffId, bankId
          };
        }''')
        print(f"Step A3 prestate: {state}")

        advance_id = state.get('advance', {}).get('id') if state.get('advance') else None

        if not advance_id:
            await page.click('[data-testid="new-advance-btn"]', force=True)
            await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=12000)

            await page.click('[data-testid="advance-staff-trigger"]', force=True)
            await page.wait_for_timeout(200)
            await page.wait_for_selector('[data-testid="advance-staff-search"]', timeout=7000)

            focused_testid = await page.evaluate("""() => document.activeElement?.getAttribute('data-testid') || ''""")
            print(f"Step A4 activeElement: {focused_testid}")

            await page.locator('[data-testid="advance-staff-search"]').press_sequentially('PHAUD117 UI Staff')
            await page.wait_for_timeout(800)
            await page.click('[data-testid="advance-staff-option-183306c7-abc7-4fa4-8d76-a3a11c8ffcec"]', force=True)
            before = len(party_calls)
            await page.wait_for_timeout(5000)
            after = len(party_calls)
            print(f"Step A5 party calls in 5s after selection: {after - before}")

            selected_label = await page.locator('[data-testid="advance-staff-trigger"] span').first.inner_text()
            print(f"Step A6 selected trigger label: {selected_label}")

            await page.select_option('[data-testid="advance-site"]', value='5a8493be-57c7-4e64-9fc6-1ac0ec06c942')
            await page.fill('[data-testid="advance-effective-date"]', '2027-03-01')
            await page.fill('[data-testid="advance-amount"]', '40')
            await page.select_option('[data-testid="advance-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
            await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI advance40 iter118')
            await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_desktop_retry/automation_output/20261026_083249_436e3bba292a/advance_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
            await page.click('[data-testid="advance-save"]', force=True)
            await page.wait_for_timeout(1800)
            print("Step A7 advance save clicked")

            post = await page.evaluate('''async () => {
              const token = localStorage.getItem('token');
              const headers = token ? { Authorization: `Bearer ${token}` } : {};
              const r = await fetch(`/api/staff-advances?limit=200&search=PHAUD117`, { headers });
              const j = await r.json();
              const adv = (j.advances || []).find(a => a.staff_party_id==='183306c7-abc7-4fa4-8d76-a3a11c8ffcec' && Number(a.amount)===40);
              return {status:r.status, advance:adv || null};
            }''')
            print(f"Step A8 post-create fetch: {post}")
            advance_id = post.get('advance', {}).get('id') if post.get('advance') else None

        if advance_id:
            detail = await page.evaluate(f'''async () => {{
              const token = localStorage.getItem('token');
              const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
              const d = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
              const j = await d.json();
              const settlements = j.settlements || [];
              return {{
                hasRecovery: settlements.some(s => s.settlement_type==='salary_recovery' && Number(s.amount)===20),
                hasRefund: settlements.some(s => s.settlement_type==='bank_refund' && Number(s.amount)===20),
                settlements
              }};
            }}''')
            print(f"Step A9 existing settlements: {detail}")

            if not detail.get('hasRecovery') and await page.locator(f'[data-testid="settle-{advance_id}"]').count() > 0:
                await page.click(f'[data-testid="settle-{advance_id}"]', force=True)
                await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                await page.select_option('[data-testid="advance-settlement-type"]', value='salary_recovery')
                await page.wait_for_timeout(300)
                await page.select_option('[data-testid="advance-salary-slip"]', value='add58642-089d-462c-8bab-6a69c8895359')
                await page.fill('[data-testid="advance-amount"]', '20')
                await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 recovery20 iter118')
                await page.click('[data-testid="advance-save"]', force=True)
                await page.wait_for_timeout(1800)
                print("Step A10 recovery save clicked")

        # final 22 in slips UI
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=20000)
        await page.fill('[data-testid="filter-month"]', '2027-03')
        await page.wait_for_timeout(1000)

        if await page.locator('[data-testid="pay-btn-add58642-089d-462c-8bab-6a69c8895359"]').count() > 0:
            await page.click('[data-testid="pay-btn-add58642-089d-462c-8bab-6a69c8895359"]', force=True)
            await page.wait_for_selector('[data-testid="salary-slip-payment-dialog"]', timeout=8000)
            await page.fill('[data-testid="pay-amount"]', '22')
            await page.fill('[data-testid="slip-payment-date"]', '2027-04-07')
            await page.select_option('[data-testid="slip-payment-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
            await page.fill('[data-testid="slip-payment-remarks"]', 'PHAUD117 final22 iter118')
            await page.click('[data-testid="confirm-pay-btn"]', force=True)
            await page.wait_for_timeout(1600)
            print("Step A11 final22 save clicked")
        else:
            print("Step A11 final22 skipped; pay button absent")

        # refund 20 if not present
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)
        if advance_id:
            detail2 = await page.evaluate(f'''async () => {{
              const token = localStorage.getItem('token');
              const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
              const d = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
              const j = await d.json();
              const settlements = j.settlements || [];
              return {{ hasRefund: settlements.some(s => s.settlement_type==='bank_refund' && Number(s.amount)===20), settlements }};
            }}''')
            if (not detail2.get('hasRefund')) and await page.locator(f'[data-testid="settle-{advance_id}"]').count() > 0:
                await page.click(f'[data-testid="settle-{advance_id}"]', force=True)
                await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                await page.select_option('[data-testid="advance-settlement-type"]', value='bank_refund')
                await page.fill('[data-testid="advance-effective-date"]', '2027-04-10')
                await page.fill('[data-testid="advance-amount"]', '20')
                await page.select_option('[data-testid="advance-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
                await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 refund20 iter118')
                await page.click('[data-testid="advance-save"]', force=True)
                await page.wait_for_timeout(1800)
                print("Step A12 refund20 save clicked")

        overflow = await page.evaluate('''() => ({
          htmlScrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          overflow: document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Step A13 overflow: {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_desktop_retry/automation_output/20261026_083249_436e3bba292a/advances_list_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        final_state = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const partyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const staffId = '19bd79a5-7e14-4b7f-ac1e-132296119eee';
          const bankId = 'e4a77608-359d-494e-afac-ce03be4f1618';
          const advRes = await fetch(`/api/staff-advances?limit=200&search=PHAUD117`, { headers });
          const advJson = await advRes.json();
          const adv = (advJson.advances || []).find(a => a.staff_party_id===partyId && Number(a.amount)===40) || null;
          let advDetail = null;
          if (adv?.id) {
            const det = await fetch(`/api/staff-advances/${adv.id}`, { headers });
            advDetail = await det.json();
          }
          const payRes = await fetch(`/api/salary-v2/payments?staff_id=${staffId}&month=2027-03&limit=200`, { headers });
          const payJson = await payRes.json();
          const bankRes = await fetch(`/api/reports/bank-book?bank_account_id=${bankId}&from_date=2027-03-01&to_date=2027-04-30`, { headers });
          const bankJson = await bankRes.json();
          return {
            status: {adv: advRes.status, pay: payRes.status, bank: bankRes.status},
            adv,
            settlements: advDetail?.settlements || [],
            payments: payJson.payments || [],
            bank: (bankJson.banks || [])[0] || null
          };
        }''')
        print(f"FINAL_STATE_A: {final_state}")
        print(f"CAPTURED_POSTS_A: {captured_posts}")

    except Exception as e:
        print(f"Desktop retry flow failed: {str(e)}")

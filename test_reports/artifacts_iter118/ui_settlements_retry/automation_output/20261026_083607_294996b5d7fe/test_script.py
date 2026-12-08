async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print('Step SR1 viewport set')

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)

        pre = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const partyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const r = await fetch('/api/staff-advances?limit=100', { headers });
          const j = await r.json();
          const rows = j.advances || [];
          const target = rows.find(a => a.staff_party_id===partyId && Number(a.amount)===40);
          const generic = rows.filter(a => a.staff_party_id===partyId && Number(a.amount)===10 && (a.remarks||'').toLowerCase().includes('generic cash advance10'));
          return {status:r.status, target, generic};
        }''')
        print(f"Step SR2 prestate: {pre}")

        advance_id = pre.get('target', {}).get('id') if pre.get('target') else None
        if advance_id:
            detail = await page.evaluate(f'''async () => {{
              const token = localStorage.getItem('token');
              const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
              const r = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
              const j = await r.json();
              const s = j.settlements || [];
              return {{
                status:r.status,
                hasRecovery:s.some(x=>x.settlement_type==='salary_recovery' && Number(x.amount)===20),
                hasRefund:s.some(x=>x.settlement_type==='bank_refund' && Number(x.amount)===20),
                settlements:s
              }};
            }}''')
            print(f"Step SR3 target detail: {detail}")

            if not detail.get('hasRecovery'):
                if await page.locator(f'[data-testid="settle-{advance_id}"]').count() > 0:
                    await page.click(f'[data-testid="settle-{advance_id}"]', force=True)
                    await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                    await page.select_option('[data-testid="advance-settlement-type"]', value='salary_recovery')
                    await page.select_option('[data-testid="advance-salary-slip"]', value='add58642-089d-462c-8bab-6a69c8895359')
                    await page.fill('[data-testid="advance-amount"]', '20')
                    await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 recovery20 iter118')
                    await page.click('[data-testid="advance-save"]', force=True)
                    await page.wait_for_timeout(1700)
                    print('Step SR4 recovery submitted')

            detail2 = await page.evaluate(f'''async () => {{
              const token = localStorage.getItem('token');
              const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
              const r = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
              const j = await r.json();
              const s = j.settlements || [];
              return {{hasRefund:s.some(x=>x.settlement_type==='bank_refund' && Number(x.amount)===20)}};
            }}''')

            if not detail2.get('hasRefund'):
                if await page.locator(f'[data-testid="settle-{advance_id}"]').count() > 0:
                    await page.click(f'[data-testid="settle-{advance_id}"]', force=True)
                    await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                    await page.select_option('[data-testid="advance-settlement-type"]', value='bank_refund')
                    await page.fill('[data-testid="advance-effective-date"]', '2027-04-10')
                    await page.fill('[data-testid="advance-amount"]', '20')
                    await page.select_option('[data-testid="advance-bank"]', value='e4a77608-359d-494e-afac-ce03be4f1618')
                    await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 refund20 iter118')
                    await page.click('[data-testid="advance-save"]', force=True)
                    await page.wait_for_timeout(1700)
                    print('Step SR5 refund submitted')

        # settle generic outstanding 10 via UI
        generic_rows = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const partyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const r = await fetch('/api/staff-advances?limit=100', { headers });
          const j = await r.json();
          return (j.advances || []).filter(a => a.staff_party_id===partyId && Number(a.amount)===10 && (a.remarks||'').toLowerCase().includes('generic cash advance10') && Number(a.remaining_amount)>0).map(a => a.id);
        }''')
        print(f"Step SR6 outstanding generic ids: {generic_rows}")

        for gid in generic_rows:
            if await page.locator(f'[data-testid="settle-{gid}"]').count() > 0:
                await page.click(f'[data-testid="settle-{gid}"]', force=True)
                await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                await page.select_option('[data-testid="advance-settlement-type"]', value='cash_refund')
                await page.fill('[data-testid="advance-effective-date"]', '2027-04-13')
                await page.fill('[data-testid="advance-amount"]', '10')
                await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-B generic cash refund10 iter118')
                await page.click('[data-testid="advance-save"]', force=True)
                await page.wait_for_timeout(1500)
                print(f"Step SR7 settled generic {gid}")

        await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_settlements_retry/automation_output/20261026_083607_294996b5d7fe/advances_after_settle_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        final = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const partyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const staffId = '19bd79a5-7e14-4b7f-ac1e-132296119eee';
          const bankId = 'e4a77608-359d-494e-afac-ce03be4f1618';
          const advR = await fetch('/api/staff-advances?limit=100', { headers });
          const advJ = await advR.json();
          const rows = advJ.advances || [];
          const target = rows.find(a => a.staff_party_id===partyId && Number(a.amount)===40) || null;
          let detail = null;
          if (target?.id) {
            const d = await fetch(`/api/staff-advances/${target.id}`, { headers });
            detail = await d.json();
          }
          const genericOpen = rows.filter(a => a.staff_party_id===partyId && Number(a.amount)===10 && (a.remarks||'').toLowerCase().includes('generic cash advance10') && Number(a.remaining_amount)>0);
          const payR = await fetch(`/api/salary-v2/payments?staff_id=${staffId}&month=2027-03&limit=100`, { headers });
          const payJ = await payR.json();
          const bankR = await fetch(`/api/reports/bank-book?bank_account_id=${bankId}&from_date=2027-03-01&to_date=2027-04-30`, { headers });
          const bankJ = await bankR.json();
          return {
            statuses:{adv:advR.status,pay:payR.status,bank:bankR.status},
            target,
            target_settlements: detail?.settlements || [],
            generic_open_count: genericOpen.length,
            payments: payJ.payments || [],
            bank: (bankJ.banks || [])[0] || null
          };
        }''')
        print(f"FINAL_STATE_SR: {final}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Settlement retry flow failed: {str(e)}")

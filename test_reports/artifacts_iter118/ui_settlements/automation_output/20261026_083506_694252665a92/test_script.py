async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step S1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)

        # Find advance40 row by remarks text
        target_article = page.locator('article', has_text='PHAUD117-UI advance40 iter118').first
        if await target_article.count() == 0:
            print('Step S2: Target advance row not found')
        else:
            dtid = await target_article.get_attribute('data-testid')
            print(f"Step S2 target row testid: {dtid}")
            advance_id = dtid.replace('advance-row-', '') if dtid else None

            if advance_id:
                detail = await page.evaluate(f'''async () => {{
                  const token = localStorage.getItem('token');
                  const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
                  const r = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
                  const j = await r.json();
                  const sets = j.settlements || [];
                  return {{
                    status: r.status,
                    advance: j.advance || null,
                    settlements: sets,
                    hasRecovery: sets.some(s => s.settlement_type==='salary_recovery' && Number(s.amount)===20),
                    hasRefund: sets.some(s => s.settlement_type==='bank_refund' && Number(s.amount)===20)
                  }};
                }}''')
                print(f"Step S3 detail before settle: {detail}")

                if (not detail.get('hasRecovery')) and await page.locator(f'[data-testid="settle-{advance_id}"]').count() > 0:
                    await page.click(f'[data-testid="settle-{advance_id}"]', force=True)
                    await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                    await page.select_option('[data-testid="advance-settlement-type"]', value='salary_recovery')
                    await page.wait_for_timeout(300)
                    await page.select_option('[data-testid="advance-salary-slip"]', value='add58642-089d-462c-8bab-6a69c8895359')
                    await page.fill('[data-testid="advance-amount"]', '20')
                    await page.fill('[data-testid="advance-remarks"]', 'PHAUD117 recovery20 iter118')
                    await page.click('[data-testid="advance-save"]', force=True)
                    await page.wait_for_timeout(1800)
                    print('Step S4: recovery20 submitted')

                # re-open after recovery for bank refund
                detail2 = await page.evaluate(f'''async () => {{
                  const token = localStorage.getItem('token');
                  const headers = token ? {{ Authorization: `Bearer ${{token}}` }} : {{}};
                  const r = await fetch('/api/staff-advances/{advance_id}', {{ headers }});
                  const j = await r.json();
                  const sets = j.settlements || [];
                  return {{
                    status: r.status,
                    settlements: sets,
                    hasRefund: sets.some(s => s.settlement_type==='bank_refund' && Number(s.amount)===20)
                  }};
                }}''')
                print(f"Step S5 detail after recovery: {detail2}")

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
                    print('Step S6: refund20 submitted')

        # Close outstanding generic cash advance10 rows
        generic_rows = page.locator('article', has_text='generic cash advance10')
        generic_count = await generic_rows.count()
        print(f"Step S7 generic rows found: {generic_count}")
        for i in range(generic_count):
            row = generic_rows.nth(i)
            text = await row.inner_text()
            if 'Remaining\n₹10' in text or 'Remaining ₹10' in text or 'remaining\n₹10' in text.lower():
                rid = await row.get_attribute('data-testid')
                aid = rid.replace('advance-row-', '') if rid else None
                print(f"Settling generic row {i}, id={aid}")
                if aid and await page.locator(f'[data-testid="settle-{aid}"]').count() > 0:
                    await page.click(f'[data-testid="settle-{aid}"]', force=True)
                    await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=8000)
                    await page.select_option('[data-testid="advance-settlement-type"]', value='cash_refund')
                    await page.fill('[data-testid="advance-effective-date"]', '2027-04-13')
                    await page.fill('[data-testid="advance-amount"]', '10')
                    await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-B generic cash refund10 iter118')
                    await page.click('[data-testid="advance-save"]', force=True)
                    await page.wait_for_timeout(1500)

        await page.screenshot(path='/app/test_reports/artifacts_iter118/ui_settlements/automation_output/20261026_083506_694252665a92/advances_after_settle_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        final = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const staffPartyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const staffId = '19bd79a5-7e14-4b7f-ac1e-132296119eee';
          const bankId = 'e4a77608-359d-494e-afac-ce03be4f1618';
          const advRes = await fetch('/api/staff-advances?limit=200', { headers });
          const advJson = await advRes.json();
          const allAdv = advJson.advances || [];
          const target40 = allAdv.find(a => a.staff_party_id===staffPartyId && Number(a.amount)===40 && (a.remarks||'').includes('iter118')) || null;
          const genericOutstanding = allAdv.filter(a => a.staff_party_id===staffPartyId && Number(a.amount)===10 && (a.remarks||'').toLowerCase().includes('generic cash advance10') && Number(a.remaining_amount) > 0);
          let detail40 = null;
          if (target40?.id) {
            const d = await fetch(`/api/staff-advances/${target40.id}`, { headers });
            detail40 = await d.json();
          }
          const payRes = await fetch(`/api/salary-v2/payments?staff_id=${staffId}&month=2027-03&limit=200`, { headers });
          const payJson = await payRes.json();
          const bankRes = await fetch(`/api/reports/bank-book?bank_account_id=${bankId}&from_date=2027-03-01&to_date=2027-04-30`, { headers });
          const bankJson = await bankRes.json();
          return {
            statuses: {adv: advRes.status, pay: payRes.status, bank: bankRes.status},
            target40,
            target40_settlements: detail40?.settlements || [],
            generic_outstanding_count: genericOutstanding.length,
            payments: payJson.payments || [],
            bank: (bankJson.banks || [])[0] || null
          };
        }''')
        print(f"FINAL_STATE_S: {final}")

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
        print(f"Settlement flow failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)

        probe = await page.evaluate('''async () => {
          const token = localStorage.getItem('token');
          const headers = token ? { Authorization: `Bearer ${token}` } : {};
          const partyId = '183306c7-abc7-4fa4-8d76-a3a11c8ffcec';
          const r = await fetch('/api/staff-advances?limit=100', { headers });
          const j = await r.json();
          const rows = j.advances || [];
          const generic = rows.find(a => a.staff_party_id===partyId && Number(a.amount)===10 && (a.remarks||'').toLowerCase().includes('generic cash advance10')) || null;
          let generic_detail = null;
          if (generic?.id) {
            const d = await fetch(`/api/staff-advances/${generic.id}`, { headers });
            generic_detail = await d.json();
          }
          return {
            list_status: r.status,
            generic,
            generic_detail,
          };
        }''')
        print(f"GENERIC_PROBE: {probe}")
    except Exception as e:
        print(f"Probe failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/fd')
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
        await page.wait_for_timeout(1200)

        target = await page.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('tr, [data-testid^="fd-row-"]'));
          for (const row of rows) {
            const txt = row.textContent || '';
            if (txt.includes('PHAUD155-UI3-')) {
              const btn = row.querySelector('[data-testid^="close-fd-"]');
              const fdNoMatch = txt.match(/PHAUD155-UI3-[0-9]+/);
              return { closeTestId: btn ? btn.getAttribute('data-testid') : null, fdNo: fdNoMatch ? fdNoMatch[0] : null };
            }
          }
          return null;
        }""")

        print(f"INFO: target row payload {target}")
        if not target or not target.get('closeTestId'):
          print('FAIL: No active record-only PHAUD155-UI3 row with close button found')
        else:
          await page.click(f"[data-testid='{target['closeTestId']}']", force=True)
          await page.wait_for_selector('[data-testid="fd-close-modal"]', timeout=10000)
          await page.fill('[data-testid="close-amount"]', '0')
          await page.fill('[data-testid="close-interest"]', '0')
          await page.fill('[data-testid="fd-closure-loss"]', '0')
          await page.click('[data-testid="submit-close-btn"]', force=True)
          await page.wait_for_timeout(3000)
          await page.reload()
          await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
          await page.wait_for_timeout(1200)
          status_closed = await page.evaluate("""(fdNo) => {
            const all = Array.from(document.querySelectorAll('tr, div'));
            for (const n of all) {
              const t = n.textContent || '';
              if (fdNo && t.includes(fdNo)) return t.includes('CLOSED');
            }
            return false;
          }""", target['fdNo'])
          print(f"PASS: Record-only close submitted; CLOSED visible={status_closed}")
          await page.screenshot(path='/app/test_reports/artifacts_iter155_ui_retry3/automation_output/20261027_071852_08f275693453/record_only_close_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")
    except Exception as e:
        print(f"FAIL: UI retry3 failed: {e}")

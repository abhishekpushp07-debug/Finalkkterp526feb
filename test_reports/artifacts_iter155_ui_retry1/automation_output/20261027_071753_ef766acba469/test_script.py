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

        await page.click('[data-testid="new-fd-btn"]', force=True)
        await page.wait_for_selector('[data-testid="fd-form-modal"]', timeout=10000)
        await page.select_option('[data-testid="fd-funding-basis"]', 'record_only')

        fd_number = f"PHAUD155-UI2-{int(__import__('time').time())}"

        await page.click('[data-testid="fd-site"]', force=True)
        await page.wait_for_timeout(300)
        await page.locator('[role="option"]').first.click(force=True)
        await page.click('[data-testid="fd-bank"]', force=True)
        await page.wait_for_timeout(300)
        await page.locator('[role="option"]').first.click(force=True)

        await page.fill('[data-testid="fd-number"]', fd_number)
        await page.fill('[data-testid="fd-principal"]', '100')
        await page.fill('[data-testid="fd-maturity"]', '2026-12-31')
        await page.click('[data-testid="create-fd-btn"]', force=True)
        await page.wait_for_timeout(3500)

        # probe for toast / errors
        toast_text = await page.evaluate("""() => {
          const t = Array.from(document.querySelectorAll('[data-sonner-toast], [role="status"], [role="alert"]'));
          return t.map(x => x.textContent || '').join(' | ');
        }""")
        print(f"INFO: Toast/alert text: {toast_text}")

        await page.reload()
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
        await page.wait_for_timeout(1200)

        found = await page.locator(f'text={fd_number}').count()
        print(f"INFO: Created FD visible count: {found}")

        if found > 0:
          target_close_testid = await page.evaluate(f"""(fdNo) => {{
            const nodes = Array.from(document.querySelectorAll('[data-testid^="close-fd-"]'));
            for (const btn of nodes) {{
              const row = btn.closest('tr') || btn.parentElement?.parentElement || btn.parentElement;
              const txt = row ? row.textContent : '';
              if ((txt || '').includes(fdNo)) return btn.getAttribute('data-testid');
            }}
            return null;
          }}""", fd_number)
          print(f"INFO: target_close_testid={target_close_testid}")
          if target_close_testid:
            await page.click(f'[data-testid="{target_close_testid}"]', force=True)
            await page.wait_for_selector('[data-testid="fd-close-modal"]', timeout=10000)
            await page.fill('[data-testid="close-amount"]', '0')
            await page.fill('[data-testid="close-interest"]', '0')
            await page.fill('[data-testid="fd-closure-loss"]', '0')
            await page.click('[data-testid="submit-close-btn"]', force=True)
            await page.wait_for_timeout(2500)
            print('PASS: record-only FD closure submitted')
          else:
            print('FAIL: close button not found for created FD row')
        else:
          print('FAIL: created FD not visible after reload')

        await page.screenshot(path='/app/test_reports/artifacts_iter155_ui_retry1/automation_output/20261027_071753_ef766acba469/fd_ui_retry1_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")
    except Exception as e:
        print(f"FAIL: UI retry flow failed: {e}")

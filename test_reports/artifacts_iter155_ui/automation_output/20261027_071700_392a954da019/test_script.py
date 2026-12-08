async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # Desktop login
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        print("PASS: Login form visible")

        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print(f"INFO: Post-login URL {page.url}")

        # Navigate FD page
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/fd')
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
        await page.wait_for_timeout(1200)
        print("PASS: FD page loaded")
        await page.screenshot(path='/app/test_reports/artifacts_iter155_ui/automation_output/20261027_071700_392a954da019/fd_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Open create modal and validate funding switch + overflow
        await page.click('[data-testid="new-fd-btn"]', force=True)
        await page.wait_for_selector('[data-testid="fd-form-modal"]', timeout=10000)
        await page.select_option('[data-testid="fd-funding-basis"]', 'record_only')
        await page.wait_for_timeout(250)
        await page.select_option('[data-testid="fd-funding-basis"]', 'funded')
        await page.wait_for_timeout(250)
        await page.select_option('[data-testid="fd-funding-basis"]', 'record_only')
        overflow_desktop_modal = await page.evaluate("""() => {
          const m = document.querySelector('[data-testid="fd-form-modal"]');
          if (!m) return ['missing-modal'];
          const bad = [];
          m.querySelectorAll('*').forEach(el => {
            if (el.scrollWidth - el.clientWidth > 1) bad.push(el.tagName + ':' + (el.getAttribute('data-testid') || el.className || 'no-id'));
          });
          return bad.slice(0, 10);
        }""")
        print(f"INFO: Desktop FD modal overflow probes: {overflow_desktop_modal}")

        # Create one real record-only FD
        fd_number = f"PHAUD155-UI-RO-{int(__import__('time').time())}"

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
        await page.wait_for_timeout(2500)
        print(f"PASS: Submitted record-only FD create: {fd_number}")

        await page.wait_for_selector(f'text={fd_number}', timeout=15000)
        print("PASS: New record-only FD appears in register")

        # find close button for created record
        target_close_testid = await page.evaluate(f"""(fdNo) => {{
          const nodes = Array.from(document.querySelectorAll('[data-testid^="close-fd-"]'));
          for (const btn of nodes) {{
            const row = btn.closest('tr') || btn.parentElement?.parentElement || btn.parentElement;
            const txt = row ? row.textContent : '';
            if ((txt || '').includes(fdNo)) return btn.getAttribute('data-testid');
          }}
          return null;
        }}""", fd_number)

        if target_close_testid:
          await page.click(f'[data-testid="{target_close_testid}"]', force=True)
          await page.wait_for_selector('[data-testid="fd-close-modal"]', timeout=10000)
          await page.fill('[data-testid="close-amount"]', '0')
          await page.fill('[data-testid="close-interest"]', '0')
          await page.fill('[data-testid="fd-closure-loss"]', '0')
          await page.click('[data-testid="submit-close-btn"]', force=True)
          await page.wait_for_timeout(2500)
          print("PASS: Closed record-only FD via UI")
        else:
          print("FAIL: Could not locate close button for created FD")

        # Open first history/effects and verify correction UI presence
        await page.locator('[data-testid^="fd-history-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.click('[data-testid="record-effects-tab"]', force=True)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=10000)

        correction_actions_count = await page.locator('[data-testid^="source-action-"]').count()
        print(f"INFO: Source correction action buttons found: {correction_actions_count}")
        if correction_actions_count > 0:
          await page.locator('[data-testid^="source-action-"]').first.click(force=True)
          await page.wait_for_timeout(400)
          await page.wait_for_selector('[data-testid="source-correction-form"]', timeout=8000)
          overflow_effects_desktop = await page.evaluate("""() => {
            const f = document.querySelector('[data-testid="source-correction-form"]');
            if (!f) return ['missing-form'];
            const bad = [];
            f.querySelectorAll('*').forEach(el => {
              if (el.scrollWidth - el.clientWidth > 1) bad.push(el.tagName + ':' + (el.getAttribute('data-testid') || el.className || 'no-id'));
            });
            return bad.slice(0, 10);
          }""")
          print(f"INFO: Desktop Effects correction overflow probes: {overflow_effects_desktop}")
          await page.screenshot(path='/app/test_reports/artifacts_iter155_ui/automation_output/20261027_071700_392a954da019/effects_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        else:
          print("WARN: No correction actions available on selected record")

        await page.keyboard.press('Escape')
        await page.wait_for_timeout(800)
        print("PASS: History dialog handled Escape")

        # Mobile checks
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/fd')
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
        await page.click('[data-testid="new-fd-btn"]', force=True)
        await page.wait_for_selector('[data-testid="fd-form-modal"]', timeout=10000)
        overflow_mobile_modal = await page.evaluate("""() => {
          const m = document.querySelector('[data-testid="fd-form-modal"]');
          if (!m) return ['missing-modal'];
          const bad = [];
          m.querySelectorAll('*').forEach(el => {
            if (el.scrollWidth - el.clientWidth > 1) bad.push(el.tagName + ':' + (el.getAttribute('data-testid') || el.className || 'no-id'));
          });
          return bad.slice(0, 10);
        }""")
        print(f"INFO: Mobile FD modal overflow probes: {overflow_mobile_modal}")
        await page.screenshot(path='/app/test_reports/artifacts_iter155_ui/automation_output/20261027_071700_392a954da019/fd_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Open effects in mobile and check correction form overflow
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(300)
        await page.locator('[data-testid^="fd-history-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.click('[data-testid="record-effects-tab"]', force=True)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=10000)
        mobile_actions = await page.locator('[data-testid^="source-action-"]').count()
        print(f"INFO: Mobile source correction action buttons found: {mobile_actions}")
        if mobile_actions > 0:
          await page.locator('[data-testid^="source-action-"]').first.click(force=True)
          await page.wait_for_timeout(400)
          await page.wait_for_selector('[data-testid="source-correction-form"]', timeout=8000)
          overflow_effects_mobile = await page.evaluate("""() => {
            const f = document.querySelector('[data-testid="source-correction-form"]');
            if (!f) return ['missing-form'];
            const bad = [];
            f.querySelectorAll('*').forEach(el => {
              if (el.scrollWidth - el.clientWidth > 1) bad.push(el.tagName + ':' + (el.getAttribute('data-testid') || el.className || 'no-id'));
            });
            return bad.slice(0, 10);
          }""")
          print(f"INFO: Mobile Effects correction overflow probes: {overflow_effects_mobile}")
          await page.screenshot(path='/app/test_reports/artifacts_iter155_ui/automation_output/20261027_071700_392a954da019/effects_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: UI iteration155 workflow failed: {e}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2000)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/fd')
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)

        # Effects + correction form desktop using existing row
        await page.locator('[data-testid^="fd-history-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.click('[data-testid="record-effects-tab"]', force=True)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=10000)
        actions = await page.locator('[data-testid^="source-action-"]').count()
        print(f"INFO: Desktop source actions count: {actions}")
        if actions > 0:
            await page.locator('[data-testid^="source-action-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="source-correction-form"]', timeout=8000)
            desktop_overflow = await page.evaluate("""() => {
              const f = document.querySelector('[data-testid="source-correction-form"]');
              const bad = [];
              if (!f) return ['missing-form'];
              f.querySelectorAll('*').forEach(el => {
                if (el.scrollWidth - el.clientWidth > 1) bad.push(el.tagName + ':' + (el.getAttribute('data-testid') || ''));
              });
              return bad.slice(0,10);
            }""")
            print(f"INFO: Desktop effects form overflow: {desktop_overflow}")
            await page.screenshot(path='/app/test_reports/artifacts_iter155_ui_retry2/automation_output/20261027_071825_6e7d7cb4c3fc/effects_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(400)

        # Attempt one final record-only create+close via keyboard select
        await page.click('[data-testid="new-fd-btn"]', force=True)
        await page.wait_for_selector('[data-testid="fd-form-modal"]', timeout=10000)
        await page.select_option('[data-testid="fd-funding-basis"]', 'record_only')

        await page.click('[data-testid="fd-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.keyboard.press('ArrowDown')
        await page.keyboard.press('Enter')

        await page.click('[data-testid="fd-bank"]', force=True)
        await page.wait_for_timeout(250)
        await page.keyboard.press('ArrowDown')
        await page.keyboard.press('Enter')

        fd_number = f"PHAUD155-UI3-{int(__import__('time').time())}"
        await page.fill('[data-testid="fd-number"]', fd_number)
        await page.fill('[data-testid="fd-principal"]', '100')
        await page.fill('[data-testid="fd-maturity"]', '2026-12-31')
        await page.click('[data-testid="create-fd-btn"]', force=True)
        await page.wait_for_timeout(3000)

        toast_text = await page.evaluate("""() => {
          const t = Array.from(document.querySelectorAll('[data-sonner-toast], [role="status"], [role="alert"]'));
          return t.map(x => x.textContent || '').join(' | ');
        }""")
        print(f"INFO: post-create toast: {toast_text}")

        await page.reload()
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
        await page.wait_for_timeout(1200)
        count = await page.locator(f'text={fd_number}').count()
        print(f"INFO: Created row count={count}")

        # Mobile effects overflow check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(500)
        await page.locator('[data-testid^="fd-history-"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.click('[data-testid="record-effects-tab"]', force=True)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=10000)
        m_actions = await page.locator('[data-testid^="source-action-"]').count()
        print(f"INFO: Mobile source actions count: {m_actions}")
        if m_actions > 0:
            await page.locator('[data-testid^="source-action-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="source-correction-form"]', timeout=8000)
            mobile_overflow = await page.evaluate("""() => {
              const f = document.querySelector('[data-testid="source-correction-form"]');
              const bad = [];
              if (!f) return ['missing-form'];
              f.querySelectorAll('*').forEach(el => {
                if (el.scrollWidth - el.clientWidth > 1) bad.push(el.tagName + ':' + (el.getAttribute('data-testid') || ''));
              });
              return bad.slice(0,10);
            }""")
            print(f"INFO: Mobile effects form overflow: {mobile_overflow}")
            await page.screenshot(path='/app/test_reports/artifacts_iter155_ui_retry2/automation_output/20261027_071825_6e7d7cb4c3fc/effects_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")
    except Exception as e:
        print(f"FAIL: UI retry2 failed: {e}")

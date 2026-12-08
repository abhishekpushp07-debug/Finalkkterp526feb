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
        await page.click('[data-testid="new-fd-btn"]', force=True)
        await page.wait_for_selector('[data-testid="fd-form-modal"]', timeout=10000)
        await page.select_option('[data-testid="fd-funding-basis"]', 'record_only')
        await page.wait_for_timeout(200)
        await page.select_option('[data-testid="fd-funding-basis"]', 'funded')

        desktop_overflow = await page.evaluate("""() => {
          const m = document.querySelector('[data-testid="fd-form-modal"]');
          if (!m) return ['missing-modal'];
          const bad = [];
          m.querySelectorAll('*').forEach(el => {
            const id = el.getAttribute('data-testid') || '';
            if (el.scrollWidth - el.clientWidth > 1 && id !== '') bad.push(el.tagName + ':' + id);
          });
          return bad.slice(0, 10);
        }""")
        print(f"INFO: Desktop FD modal overflow filtered: {desktop_overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter155_ui_overflow/automation_output/20261027_071915_a5da1281f44d/fd_modal_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(400)
        mobile_overflow = await page.evaluate("""() => {
          const m = document.querySelector('[data-testid="fd-form-modal"]');
          if (!m) return ['missing-modal'];
          const bad = [];
          m.querySelectorAll('*').forEach(el => {
            const id = el.getAttribute('data-testid') || '';
            if (el.scrollWidth - el.clientWidth > 1 && id !== '') bad.push(el.tagName + ':' + id);
          });
          return bad.slice(0, 10);
        }""")
        print(f"INFO: Mobile FD modal overflow filtered: {mobile_overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter155_ui_overflow/automation_output/20261027_071915_a5da1281f44d/fd_modal_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")
    except Exception as e:
        print(f"FAIL: overflow probe failed: {e}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_load_state('networkidle', timeout=30000)
        print(f"Logged in, current URL: {page.url}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='networkidle')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=15000)
        print("Salary slips page opened")

        history_selector = '[data-testid="salary-history-b8a0619d-3b44-4209-b621-e161c28e44f6"]'
        if await page.locator(history_selector).count() == 0:
            history_selector = '[data-testid="mobile-salary-history-b8a0619d-3b44-4209-b621-e161c28e44f6"]'

        await page.locator(history_selector).first.click(force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=15000)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=15000)
        print("Effects dialog opened")

        await page.wait_for_selector('[data-testid="linked-posting-reconciliation"]', timeout=10000)
        warning_count = await page.locator('[data-testid^="posting-warning-"]').count()
        print(f"Warning cards visible: {warning_count}")

        await page.click('[data-testid="record-history-tab"]', force=True)
        await page.wait_for_timeout(500)
        await page.click('[data-testid="record-effects-tab"]', force=True)
        await page.wait_for_timeout(500)
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(400)

        overflow = await page.evaluate("""() => {
          const offenders = [];
          const docWidth = document.documentElement.clientWidth;
          document.querySelectorAll('*').forEach(el => {
            const r = el.getBoundingClientRect();
            if (r.width > 0 && r.right - docWidth > 1) offenders.push(el.tagName + '.' + (el.className || ''));
          });
          return offenders.slice(0, 20);
        }""")
        print('OVERFLOW', overflow)

        await page.screenshot(path='/app/test_reports/artifacts_iter151_ui_desktop/automation_output/20261026_222256_fbb398b80fe0/effects_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Desktop effects flow test passed")
    except Exception as e:
        print(f"Desktop effects flow test failed: {str(e)}")

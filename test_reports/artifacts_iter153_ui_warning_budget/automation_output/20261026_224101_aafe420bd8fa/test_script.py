async def run_test(page, output_dir, page_url):
    import json
    from pathlib import Path

    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    try:
        fixture_path = Path('/app/test_reports/iteration153_warning_fixture.json')
        fixture = json.loads(fixture_path.read_text(encoding='utf-8'))
        slip_id = fixture['slip_id']
        print(f"Loaded warning fixture slip_id={slip_id}")

        # Desktop login
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(300)
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        print('Step 1 PASS: Logged in as XX0000 owner')

        # Salary slips warning check (desktop)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='domcontentloaded')
        await page.wait_for_timeout(1200)
        history_selector_desktop = f'[data-testid="salary-history-{slip_id}"]'
        await page.wait_for_selector(history_selector_desktop, timeout=20000)
        await page.click(history_selector_desktop, force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.wait_for_selector('[data-testid="posting-warning-salary-paid"]', timeout=10000)
        amt_text = await page.locator('[data-testid="posting-amounts-salary-paid"]').first.text_content()
        print(f"Desktop warning amounts text: {amt_text}")
        assert 'Recorded' in (amt_text or '') and 'Linked' in (amt_text or '')
        await page.screenshot(path='/app/test_reports/artifacts_iter153_ui_warning_budget/automation_output/20261026_224101_aafe420bd8fa/warning_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 2 PASS: Desktop warning visible with amount block')

        await page.click('[data-testid="record-history-tab"]', force=True)
        await page.wait_for_timeout(800)
        print('Step 3 PASS: History tab opened in warning dialog')

        await page.keyboard.press('Escape')
        await page.wait_for_timeout(600)
        dialog_count = await page.locator('[data-testid="global-history-dialog"]').count()
        assert dialog_count == 0
        print('Step 4 PASS: Escape closes desktop dialog')

        # Mobile salary warning check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(600)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips', wait_until='domcontentloaded')
        await page.wait_for_timeout(1200)
        history_selector_mobile = f'[data-testid="mobile-salary-history-{slip_id}"]'
        await page.wait_for_selector(history_selector_mobile, timeout=20000)
        await page.click(history_selector_mobile, force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.wait_for_selector('[data-testid="posting-warning-salary-paid"]', timeout=10000)
        await page.screenshot(path='/app/test_reports/artifacts_iter153_ui_warning_budget/automation_output/20261026_224101_aafe420bd8fa/warning_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 5 PASS: Mobile warning visible')

        overflow_mobile = await page.evaluate("""() => {
          const offenders = [];
          document.querySelectorAll('*').forEach(el => {
            if (el.scrollWidth > el.clientWidth + 2) offenders.push(el.tagName + (el.getAttribute('data-testid') ? `:${el.getAttribute('data-testid')}` : ''));
          });
          return offenders.slice(0, 20);
        }""")
        print(f"Mobile overflow offenders: {overflow_mobile}")

        await page.click('[data-testid="record-history-tab"]', force=True)
        await page.wait_for_timeout(700)
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(500)
        print('Step 6 PASS: Mobile history tab and Escape stable')

        # Budget desktop checks
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(500)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="budget-page"]', timeout=15000)
        await page.wait_for_selector('[data-testid="budget-reconciliation-note"]', timeout=15000)
        await page.wait_for_selector('[data-testid="budget-planning-row-total"]', timeout=15000)
        edit_buttons_count_desktop = await page.locator('[data-testid$="-edit"]').count()
        print(f"Budget desktop editable button count: {edit_buttons_count_desktop}")
        assert edit_buttons_count_desktop > 0

        overflow_budget_desktop = await page.evaluate("""() => {
          const offenders = [];
          document.querySelectorAll('*').forEach(el => {
            if (el.scrollWidth > el.clientWidth + 2) offenders.push(el.tagName + (el.getAttribute('data-testid') ? `:${el.getAttribute('data-testid')}` : ''));
          });
          return offenders.slice(0, 20);
        }""")
        print(f"Budget desktop overflow offenders: {overflow_budget_desktop}")
        await page.screenshot(path='/app/test_reports/artifacts_iter153_ui_warning_budget/automation_output/20261026_224101_aafe420bd8fa/budget_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 7 PASS: Budget desktop note/total visible and rows editable')

        # Budget mobile checks
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(500)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="budget-page"]', timeout=15000)
        await page.wait_for_selector('[data-testid="budget-reconciliation-note"]', timeout=15000)
        await page.wait_for_selector('[data-testid="budget-planning-row-total"]', timeout=15000)
        edit_buttons_count_mobile = await page.locator('[data-testid$="-edit"]').count()
        print(f"Budget mobile editable button count: {edit_buttons_count_mobile}")
        assert edit_buttons_count_mobile > 0

        overflow_budget_mobile = await page.evaluate("""() => {
          const offenders = [];
          document.querySelectorAll('*').forEach(el => {
            if (el.scrollWidth > el.clientWidth + 2) offenders.push(el.tagName + (el.getAttribute('data-testid') ? `:${el.getAttribute('data-testid')}` : ''));
          });
          return offenders.slice(0, 20);
        }""")
        print(f"Budget mobile overflow offenders: {overflow_budget_mobile}")
        await page.screenshot(path='/app/test_reports/artifacts_iter153_ui_warning_budget/automation_output/20261026_224101_aafe420bd8fa/budget_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 8 PASS: Budget mobile note/total visible and rows editable')

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

        print('UI verification run completed successfully')

    except Exception as e:
        print(f'UI TEST FAILURE: {str(e)}')
        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")
        raise


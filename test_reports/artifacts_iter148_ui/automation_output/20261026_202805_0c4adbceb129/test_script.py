async def run_test(page, output_dir, page_url):
    import asyncio

    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_CODE = "XX0000"
    EMP_PHONE = "9000000126"
    TARGET_BG_ID = "44d1ccd6-6e37-4b06-9fd7-6912c4e93016"
    CLOSED_LOAN_ID = "64d9bedb-c850-49b0-82eb-62e608c06a57"

    async def run_step(name, fn):
        try:
            print(f"STEP START: {name}")
            await fn()
            print(f"STEP PASS: {name}")
            return True
        except Exception as e:
            print(f"STEP FAIL: {name} -> {e}")
            return False

    async def check_errors(label):
        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"[{label}] Found error message: {error_text}")
        else:
            print(f"[{label}] No error messages found on the page")

    async def login(code, phone):
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', code)
        await page.fill('[data-testid="login-phone"]', phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url("**/dashboard", timeout=30000)

    async def pick_status_filter(target_text):
        triggers = page.locator('button[role="combobox"]')
        count = await triggers.count()
        picked = False
        for i in range(count):
            await triggers.nth(i).click(force=True)
            await page.wait_for_timeout(200)
            option = page.get_by_role("option", name=target_text, exact=True)
            if await option.count() > 0:
                await option.first.click(force=True)
                picked = True
                break
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(150)
        if not picked:
            raise Exception(f"Could not pick status option: {target_text}")

    async def get_overflow_offenders():
        return await page.evaluate("""() => {
          const doc = document.documentElement;
          const vw = window.innerWidth;
          const vh = window.innerHeight;
          const offenders = [];
          const all = Array.from(document.querySelectorAll('body *'));
          for (const el of all) {
            const r = el.getBoundingClientRect();
            if ((r.right - vw) > 1 || r.left < -1 || (r.bottom - vh) > 1) {
              offenders.push({
                tag: el.tagName,
                testid: el.getAttribute('data-testid') || '',
                cls: el.className || '',
                left: Math.round(r.left),
                right: Math.round(r.right),
                bottom: Math.round(r.bottom),
                vw,
                vh
              });
            }
          }
          return offenders.slice(0, 20);
        }""")

    async def verify_modal_bounds(modal_testid):
        box = await page.locator(f'[data-testid="{modal_testid}"]').bounding_box()
        if not box:
            raise Exception(f"No bounding box for {modal_testid}")
        vp = page.viewport_size
        right = box['x'] + box['width']
        bottom = box['y'] + box['height']
        print(f"Modal bounds {modal_testid}: left={box['x']:.1f}, right={right:.1f}, top={box['y']:.1f}, bottom={bottom:.1f}, viewport={vp}")
        assert box['x'] >= -1, "Modal overflows left"
        assert right <= vp['width'] + 1, "Modal overflows right"
        assert bottom <= vp['height'] + 1, "Modal overflows bottom"

    async def owner_desktop_checks():
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await login(OWNER_CODE, OWNER_PHONE)

        script_ok = await page.evaluate("""() => Array.from(document.scripts).some(s => (s.src || '').includes('/static/js/main.3a4b4015.js'))""")
        print(f"Loaded expected static bundle main.3a4b4015.js: {script_ok}")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bg", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="bg-page"]', timeout=20000)
        await page.wait_for_timeout(1200)

        target_view = page.locator(f'[data-testid="bg-view-{TARGET_BG_ID}"]')
        target_count = await target_view.count()
        print(f"Desktop target view button count: {target_count}")
        assert target_count == 1

        await target_view.first.click(force=True)
        await page.wait_for_selector('[data-testid="bg-detail-modal"]', timeout=15000)
        await verify_modal_bounds("bg-detail-modal")
        overflow = await get_overflow_offenders()
        print(f"Desktop BG detail OVERFLOW[] => {overflow}")
        await page.screenshot(path="/app/test_reports/artifacts_iter148_ui/automation_output/20261026_202805_0c4adbceb129/bg_detail_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        inside_modal = await page.evaluate("""() => {
          const modal = document.querySelector('[data-testid="bg-detail-modal"]');
          if (!modal) return false;
          let ok = true;
          for (let i=0;i<5;i++) {
            document.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab'}));
          }
          const ae = document.activeElement;
          return modal.contains(ae) || ae === document.body;
        }""")
        print(f"Focus remained within modal context: {inside_modal}")

        await page.keyboard.press("Escape")
        await page.wait_for_timeout(500)
        assert await page.locator('[data-testid="bg-detail-modal"]').count() == 0

        await page.click('[data-testid="new-bg-btn"]', force=True)
        await page.wait_for_selector('[data-testid="bg-form-modal"]', timeout=10000)
        await verify_modal_bounds("bg-form-modal")
        await page.locator('[data-testid="bg-form-modal-body"]').evaluate("el => { el.scrollTop = el.scrollHeight; }")
        await page.wait_for_timeout(200)
        assert await page.locator('[data-testid="create-bg-btn"]').is_visible()
        await page.click('[data-testid="bg-cancel-btn"]', force=True)
        await page.wait_for_timeout(400)

        await pick_status_filter("Active")
        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(1000)
        active_empty = await page.locator('[data-testid="bg-empty"]').count()
        print(f"ACTIVE filter empty count: {active_empty}")

        await pick_status_filter("Closed")
        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(1000)
        closed_rows = await page.locator('[data-testid^="bg-view-"]').count()
        print(f"CLOSED filter row action count: {closed_rows}")
        assert closed_rows >= 1

        await check_errors("owner_desktop_bg")

    async def owner_mobile_checks_and_history():
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bg", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="bg-page"]', timeout=20000)
        await page.wait_for_timeout(1500)

        target_view = page.locator(f'[data-testid="bg-view-{TARGET_BG_ID}"]')
        target_count = await target_view.count()
        print(f"Mobile target view button count: {target_count}")
        assert target_count == 1

        await target_view.first.click(force=True)
        await page.wait_for_selector('[data-testid="bg-detail-modal"]', timeout=15000)
        await verify_modal_bounds("bg-detail-modal")

        top_el = await page.evaluate("""() => {
          const e = document.elementFromPoint(window.innerWidth/2, 8);
          return {
            testid: e?.getAttribute?.('data-testid') || '',
            tag: e?.tagName || ''
          };
        }""")
        print(f"Top element while modal open: {top_el}")

        overflow = await get_overflow_offenders()
        print(f"Mobile BG detail OVERFLOW[] => {overflow}")
        await page.screenshot(path="/app/test_reports/artifacts_iter148_ui/automation_output/20261026_202805_0c4adbceb129/bg_detail_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="bg-detail-modal-close"]', force=True)
        await page.wait_for_timeout(500)

        await page.click('[data-testid="new-bg-btn"]', force=True)
        await page.wait_for_selector('[data-testid="bg-form-modal"]', timeout=10000)
        await page.locator('[data-testid="bg-form-modal-body"]').evaluate("el => { el.scrollTop = el.scrollHeight; }")
        await page.wait_for_timeout(250)
        assert await page.locator('[data-testid="create-bg-btn"]').is_visible()
        await page.screenshot(path="/app/test_reports/artifacts_iter148_ui/automation_output/20261026_202805_0c4adbceb129/bg_new_mobile.jpeg", type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="bg-cancel-btn"]', force=True)

        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bg", wait_until="domcontentloaded")
        await page.wait_for_selector(f'[data-testid="bg-history-{TARGET_BG_ID}"]', timeout=15000)
        await page.click(f'[data-testid="bg-history-{TARGET_BG_ID}"]', force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=15000)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=15000)

        empty_charges = await page.locator('[data-testid="effects-empty-bg_charges"]').count()
        print(f"BG effects empty charges marker count: {empty_charges}")

        await page.click('[data-testid="record-history-tab"]', force=True)
        await page.wait_for_timeout(1000)
        events = await page.locator('[data-testid^="audit-event-"]').count()
        print(f"BG history event count: {events}")

        await page.keyboard.press("Escape")
        await page.wait_for_timeout(400)
        await check_errors("owner_history")

    async def responsive_regression_bills_fd_loans():
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="bills-page"]', timeout=20000)
        await page.wait_for_selector('[data-testid="bills-container"]', timeout=20000)

        await page.click('[data-testid="toggle-advanced-filters"]', force=True)
        await page.fill('[data-testid="filter-from-date"]', '2099-01-01')
        await page.fill('[data-testid="filter-to-date"]', '2099-01-31')
        await page.click('[data-testid="apply-filters-btn"]', force=True)
        await page.wait_for_timeout(1200)
        empty_bills = await page.locator('[data-testid="bills-empty"]').count()
        print(f"Bills empty state after future filter: {empty_bills}")

        if await page.locator('[data-testid="reset-filters-btn"]').count() > 0:
          await page.click('[data-testid="reset-filters-btn"]', force=True)
          await page.click('[data-testid="apply-filters-btn"]', force=True)
          await page.wait_for_timeout(1200)
        restored = await page.locator('[data-testid^="view-bill-"]').count()
        print(f"Bills rows after reset: {restored}")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/fd", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=20000)
        await page.wait_for_timeout(1200)
        await pick_status_filter("Broken")
        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(900)
        fd_empty = await page.locator('[data-testid="fd-empty"]').count()
        print(f"FD empty in Broken status: {fd_empty}")

        await pick_status_filter("All")
        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(900)
        fd_rows = await page.locator('[data-testid^="fd-history-"]').count()
        print(f"FD rows after reset status: {fd_rows}")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        await page.wait_for_selector(f'[data-testid="loan-card-{CLOSED_LOAN_ID}"]', timeout=15000)
        await page.click(f'[data-testid="loan-card-{CLOSED_LOAN_ID}"]', force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
        actions_visible = await page.locator('[data-testid^="loan-open-"]').count()
        print(f"Closed loan action buttons visible count: {actions_visible}")
        assert actions_visible == 0

        await check_errors("responsive_regression")

    async def budget_owner_and_employee():
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="budget-page"]', timeout=20000)
        await page.wait_for_selector('[data-testid="budget-ledger-table"]', timeout=20000)

        edit_buttons = page.locator('[data-testid^="budget-value-"][data-testid$="-edit"]')
        edit_count = await edit_buttons.count()
        print(f"Owner budget edit buttons count: {edit_count}")
        if edit_count > 0:
            await edit_buttons.first.click(force=True)
            await page.wait_for_timeout(300)
            active_input = await page.locator('[data-testid^="budget-value-"][data-testid$="-input"]').count()
            print(f"Owner inline edit input count after open: {active_input}")
            await page.keyboard.press('Escape')
            await page.wait_for_timeout(300)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="budget-page"]', timeout=20000)
        overflow_mobile_budget = await get_overflow_offenders()
        print(f"Mobile Budget OVERFLOW[] => {overflow_mobile_budget}")
        await page.screenshot(path="/app/test_reports/artifacts_iter148_ui/automation_output/20261026_202805_0c4adbceb129/budget_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        await page.evaluate("""() => { localStorage.clear(); sessionStorage.clear(); }""")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await login(EMP_CODE, EMP_PHONE)
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/budget", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="budget-page"]', timeout=20000)

        add_cat = await page.locator('[data-testid="budget-add-category"]').count()
        emp_edit = await page.locator('[data-testid^="budget-value-"][data-testid$="-edit"]').count()
        print(f"Employee budget add-category count: {add_cat}, edit buttons count: {emp_edit}")

        await check_errors("employee_budget")

    # Enable console logs
    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await run_step("Owner desktop BG checks", owner_desktop_checks)
        await run_step("Owner mobile BG + source history checks", owner_mobile_checks_and_history)
        await run_step("ResponsiveTable regressions (Bills/FD/Loans)", responsive_regression_bills_fd_loans)
        await run_step("Budget owner + employee checks", budget_owner_and_employee)
        print("UI verification script completed")
    except Exception as e:
        print(f"Fatal script error: {e}")

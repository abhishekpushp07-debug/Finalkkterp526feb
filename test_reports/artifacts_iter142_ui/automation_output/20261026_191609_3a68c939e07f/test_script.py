async def run_test(page, output_dir, page_url):
    try:
        bill_id = "e47b46be-ebb8-4d10-9e3e-4723b0473d76"

        async def login(company_code, phone):
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
            await page.wait_for_timeout(400)
            await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
            await page.fill('[data-testid="login-company-code"]', company_code)
            await page.fill('[data-testid="login-phone"]', phone)
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1200)

        print("STEP: owner desktop flow start")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await login("XX0000", "1")
        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills/{bill_id}", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="bill-detail-page"]', timeout=15000)
        print("STEP: owner bill detail loaded")

        await page.wait_for_selector('[data-testid="global-record-history"]', timeout=10000)
        await page.click('[data-testid="global-record-history"]', force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=10000)
        await page.wait_for_selector('[data-testid="record-effects-tab"]', timeout=10000)
        await page.wait_for_selector('[data-testid="record-history-tab"]', timeout=10000)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=10000)
        print("STEP: effects dialog/tabs visible")

        effect_expand = page.locator('[data-testid^="effect-expand-"]').first
        if await effect_expand.count() > 0:
            await effect_expand.click(force=True)
            await page.wait_for_timeout(300)
            print("STEP: expanded first effect row")
        else:
            print("STEP: no expandable effect row available")

        panel_has_save = await page.locator('[data-testid="record-effects-panel"] button:has-text("Save")').count()
        panel_has_input = await page.locator('[data-testid="record-effects-panel"] input, [data-testid="record-effects-panel"] textarea, [data-testid="record-effects-panel"] select').count()
        print(f"CHECK: panel_save_buttons={panel_has_save}, panel_inputs={panel_has_input}")

        await page.screenshot(path="/app/test_reports/artifacts_iter142_ui/automation_output/20261026_191609_3a68c939e07f/owner_bill_effects_desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)

        print("STEP: owner mobile viewport check")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(600)
        await page.click('[data-testid="record-history-tab"]', force=True)
        await page.wait_for_timeout(500)
        await page.click('[data-testid="record-effects-tab"]', force=True)
        await page.wait_for_selector('[data-testid="record-effects-panel"]', timeout=10000)
        await page.screenshot(path="/app/test_reports/artifacts_iter142_ui/automation_output/20261026_191609_3a68c939e07f/owner_bill_effects_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("STEP: employee restricted flow start")
        await page.context.clear_cookies()
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.evaluate("""() => { localStorage.clear(); sessionStorage.clear(); }""")
        await login("XX0000", "9000000126")
        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills/{bill_id}", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)

        denied = await page.locator('[data-testid="page-access-denied"]').count()
        if denied > 0:
            print("RESULT: employee denied at page boundary (expected with zero/default grants)")
        else:
            history_btn = await page.locator('[data-testid="global-record-history"]').count()
            if history_btn > 0:
                await page.click('[data-testid="global-record-history"]', force=True)
                await page.wait_for_timeout(700)
                restricted_count = await page.locator('[data-testid^="effects-restricted-"]').count()
                print(f"RESULT: employee dialog opened, restricted_groups={restricted_count}")
            else:
                print("RESULT: employee reached page but history button unavailable")

        await page.screenshot(path="/app/test_reports/artifacts_iter142_ui/automation_output/20261026_191609_3a68c939e07f/employee_restricted_state_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        print("SUCCESS: targeted iteration142 UI checks complete")

    except Exception as e:
        print(f"FAIL: iteration142 UI check failed - {str(e)}")

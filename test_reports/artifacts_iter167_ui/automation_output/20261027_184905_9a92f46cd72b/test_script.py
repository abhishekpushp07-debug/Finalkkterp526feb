async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("Step 1: Desktop login and opening balances navigation")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_timeout(600)

        if await page.locator('[data-testid="login-form"]').count() > 0:
            await page.fill('[data-testid="login-company-code"]', 'XX0000')
            await page.fill('[data-testid="login-phone"]', '1')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1200)
            await page.wait_for_load_state('networkidle')
            print(f"Post-login URL: {page.url}")
        else:
            print("Login form not visible; assuming active session")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances', wait_until='networkidle')
        await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=15000)
        print("Opening balances page loaded")

        await page.screenshot(path='/app/test_reports/artifacts_iter167_ui/automation_output/20261027_184905_9a92f46cd72b/opening_desktop.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 2: Existing openings panel, as-of filter, and export")
        await page.fill('[data-testid="opening-as-of"]', '2031-01-31')
        await page.click('[data-testid="opening-refresh-button"]', force=True)
        await page.wait_for_timeout(500)
        await page.click('[data-testid="opening-existing-toggle"]', force=True)
        await page.wait_for_timeout(400)
        existing_heading = await page.locator('[data-testid="opening-existing-heading"]').count()
        print(f"Existing panel visible: {existing_heading > 0}")
        await page.click('[data-testid="opening-export-excel"]', force=True)
        await page.wait_for_timeout(600)

        print("Step 3: Create -> post/verify/cancel/error smoke")
        await page.click('[data-testid="opening-new-button"]', force=True)
        await page.wait_for_timeout(300)
        await page.wait_for_selector('[data-testid="opening-create-content"]', timeout=8000)

        await page.select_option('[data-testid="opening-kind"]', 'government')
        await page.wait_for_timeout(300)
        await page.fill('[data-testid="opening-source-search"]', 'IT167-')
        await page.wait_for_timeout(700)

        source_options = await page.locator('[data-testid="opening-source-select"] option').count()
        print(f"Source options count: {source_options}")
        if source_options > 1:
            source_val = await page.locator('[data-testid="opening-source-select"] option').nth(1).get_attribute('value')
            if source_val:
                await page.select_option('[data-testid="opening-source-select"]', value=source_val)
                await page.wait_for_timeout(250)

        await page.fill('[data-testid="opening-effective-date"]', '2031-03-15')
        await page.fill('[data-testid="opening-amount"]', '11')
        await page.fill('[data-testid="opening-reference"]', 'UI-IT167-GOVT')
        await page.fill('[data-testid="opening-notes"]', 'UI smoke opening')
        await page.click('[data-testid="opening-save-draft"]', force=True)
        await page.wait_for_timeout(1200)

        # If draft save failed, capture error text; else continue with review actions
        save_err_count = await page.locator('[data-testid="opening-save-error"]').count()
        if save_err_count > 0:
            save_err = await page.locator('[data-testid="opening-save-error"]').first.text_content()
            print(f"Create error captured: {save_err}")
        else:
            print("Draft save likely succeeded; checking review dialog actions")
            if await page.locator('[data-testid="opening-confirm-post"]').count() > 0:
                await page.click('[data-testid="opening-confirm-post"]', force=True)
                await page.wait_for_timeout(1200)
            if await page.locator('[data-testid="opening-verify"]').count() > 0:
                await page.click('[data-testid="opening-verify"]', force=True)
                await page.wait_for_timeout(1200)
            if await page.locator('[data-testid="opening-cancel-draft"]').count() > 0:
                await page.click('[data-testid="opening-cancel-draft"]', force=True)
                await page.wait_for_timeout(1000)

        print("Step 4: Company report reference drilldown")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report', wait_until='networkidle')
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)

        if await page.locator('[data-testid="company-grand-p2_receivables"]').count() > 0:
            await page.click('[data-testid="company-grand-p2_receivables"]', force=True)
            await page.wait_for_timeout(900)
            drill_rows = await page.locator('[data-testid^="reference-source-p2_receivables-"]').count()
            print(f"P2 drilldown source rows visible: {drill_rows}")
        else:
            print("P2 receivables tile not found")

        print("Step 5: Mobile overflow smoke")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances', wait_until='networkidle')
        await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=15000)
        await page.wait_for_timeout(500)
        overflow = await page.evaluate('''() => ({
            doc_w: document.documentElement.scrollWidth,
            win_w: window.innerWidth,
            body_w: document.body.scrollWidth,
            has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Mobile overflow check: {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter167_ui/automation_output/20261027_184905_9a92f46cd72b/opening_mobile.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 6: Detecting page error messages")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI smoke completed")
    except Exception as e:
        print(f"UI smoke failed: {str(e)}")

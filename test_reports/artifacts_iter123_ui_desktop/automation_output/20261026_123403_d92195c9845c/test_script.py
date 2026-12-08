async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Viewport set to 1920x800")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)

        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        print("Step 2: Submitted login")
        await page.wait_for_timeout(1800)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        print("Step 3: Dashboard loaded")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
        print("Step 4: Loans page opened")

        await page.click('[data-testid="new-loan-btn"]', force=True)
        await page.wait_for_selector('[data-testid="create-loan-modal"]', timeout=10000)
        print("Step 5: Create loan modal opened")

        await page.click('[data-testid="loan-create-party-lender"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="loan-create-lender-4ae9836b-6dcd-4da9-aa06-af12eb44437d"]', force=True)
        print("Step 6: Exact lender selected")

        await page.click('[data-testid="loan-create-next"]', force=True)
        await page.wait_for_selector('[data-testid="loan-create-name"]', timeout=8000)

        await page.fill('[data-testid="loan-create-name"]', 'PHAUD123 UI round-trip')
        await page.select_option('[data-testid="loan-create-basis"]', 'drawdowns')
        await page.select_option('[data-testid="loan-create-site"]', '5a8493be-57c7-4e64-9fc6-1ac0ec06c942')
        await page.fill('[data-testid="loan-create-start"]', '2029-03-01')
        await page.fill('[data-testid="loan-create-principal"]', '100')
        await page.fill('[data-testid="loan-create-rate"]', '0')
        await page.fill('[data-testid="loan-create-tenure"]', '1')
        await page.click('[data-testid="loan-create-save"]', force=True)
        print("Step 7: Loan create submitted")
        await page.wait_for_timeout(2000)

        # Search and open created loan
        await page.fill('[data-testid="loan-search"]', 'PHAUD123 UI round-trip')
        await page.wait_for_timeout(900)
        loan_card = page.locator('[data-testid^="loan-card-"]').first
        await loan_card.wait_for(timeout=10000)
        card_testid = await loan_card.get_attribute('data-testid')
        print(f"Step 8: Found loan card {card_testid}")
        await loan_card.click(force=True)
        await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
        print("Step 9: Loan detail opened")

        async def assert_save_in_viewport(context_name: str):
            btn = page.locator('[data-testid="loan-action-save"]')
            await btn.wait_for(timeout=8000)
            box = await btn.bounding_box()
            vp = page.viewport_size
            assert box is not None, f"{context_name}: save button box missing"
            inside = box['x'] >= 0 and box['y'] >= 0 and (box['x'] + box['width']) <= vp['width'] and (box['y'] + box['height']) <= vp['height']
            assert inside, f"{context_name}: save button not fully in viewport: {box} vs {vp}"
            print(f"{context_name}: save button in viewport {box}")
            overflow = await page.evaluate("""() => {
                const nodes = Array.from(document.querySelectorAll('*'));
                const bad = [];
                for (const el of nodes) {
                    const s = getComputedStyle(el);
                    if (['auto','scroll'].includes(s.overflow) || ['auto','scroll'].includes(s.overflowY) || ['auto','scroll'].includes(s.overflowX)) {
                        const r = el.getBoundingClientRect();
                        if (r.width > window.innerWidth + 1 || r.height > window.innerHeight + 1) {
                            bad.push((el.getAttribute('data-testid') || el.tagName.toLowerCase()) + `:${Math.round(r.width)}x${Math.round(r.height)}`);
                        }
                    }
                }
                return bad;
            }""")
            if overflow:
                print(f"{context_name}: overflow elements => {overflow}")
            else:
                print(f"{context_name}: overflow elements list is empty")

        # Drawdown 100 to exact bank
        await page.click('[data-testid="loan-open-drawdown"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=8000)
        await assert_save_in_viewport('Drawdown dialog')
        await page.fill('[data-testid="loan-action-date"]', '2029-03-01')
        await page.fill('[data-testid="loan-action-amount"]', '100')
        await page.select_option('[data-testid="loan-action-bank"]', '3654f536-c0eb-4ec6-8ef6-90a3233bee10')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD123 drawdown')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1200)
        print("Step 10: Drawdown saved")

        # Prepay interest 10
        await page.click('[data-testid="loan-open-payment"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=8000)
        await assert_save_in_viewport('Payment(prepay) dialog')
        await page.fill('[data-testid="loan-action-date"]', '2029-03-02')
        await page.fill('[data-testid="loan-action-principal"]', '0')
        await page.fill('[data-testid="loan-action-interest"]', '10')
        await page.select_option('[data-testid="loan-action-bank"]', '3654f536-c0eb-4ec6-8ef6-90a3233bee10')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD123 prepay interest')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1200)
        print("Step 11: Interest prepay saved")

        # Repay principal 100
        await page.click('[data-testid="loan-open-payment"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=8000)
        await assert_save_in_viewport('Payment(principal) dialog')
        await page.fill('[data-testid="loan-action-date"]', '2029-03-03')
        await page.fill('[data-testid="loan-action-principal"]', '100')
        await page.fill('[data-testid="loan-action-interest"]', '0')
        await page.select_option('[data-testid="loan-action-bank"]', '3654f536-c0eb-4ec6-8ef6-90a3233bee10')
        await page.fill('[data-testid="loan-action-reason"]', 'PHAUD123 principal repay')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1200)
        print("Step 12: Principal repay saved")

        # Refund error state first (excess), then valid refund
        await page.click('[data-testid="loan-open-refund"]', force=True)
        await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=8000)
        await assert_save_in_viewport('Refund dialog')
        await page.fill('[data-testid="loan-action-date"]', '2029-03-04')
        await page.fill('[data-testid="loan-action-amount"]', '11')
        await page.select_option('[data-testid="loan-action-bank"]', '3654f536-c0eb-4ec6-8ef6-90a3233bee10')
        await page.fill('[data-testid="loan-action-reason"]', 'intentional overflow test')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1200)
        if await page.locator('[data-testid="loan-action-error"]').count() > 0:
            err_txt = await page.locator('[data-testid="loan-action-error"]').first.text_content()
            print(f"Step 13: Refund error state shown: {err_txt}")
        else:
            print("Step 13: Refund error state not shown")

        await page.fill('[data-testid="loan-action-amount"]', '10')
        await page.click('[data-testid="loan-action-save"]', force=True)
        await page.wait_for_timeout(1500)
        print("Step 14: Valid refund saved")

        await page.click('[data-testid="loan-reload"]', force=True)
        await page.wait_for_timeout(1200)
        principal_txt = (await page.locator('[data-testid="loan-principal-outstanding"]').text_content() or '').strip()
        prepaid_txt = (await page.locator('[data-testid="loan-prepaid"]').text_content() or '').strip()
        accrued_txt = (await page.locator('[data-testid="loan-earned"]').text_content() or '').strip()
        print(f"Step 15: Metrics -> principal={principal_txt}, prepaid={prepaid_txt}, earned={accrued_txt}")

        await page.screenshot(path='/app/test_reports/artifacts_iter123_ui_desktop/automation_output/20261026_123403_d92195c9845c/desktop_after_refund_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Desktop flow failed: {str(e)}")

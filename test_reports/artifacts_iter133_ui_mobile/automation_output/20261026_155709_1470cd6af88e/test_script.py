async def run_test(page, output_dir, page_url):
    loan_id = "64d9bedb-c850-49b0-82eb-62e608c06a57"
    bank_id = "9d866707-c163-4030-9a3b-cb78f03bbcc1"
    site_id = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"

    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 1: Mobile viewport set")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print("Step 2: Logged in on mobile")

        # Loan interest mobile
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/loan-interest')
        await page.wait_for_selector('[data-testid="source-report-selection-trigger"]', timeout=10000)
        await page.click('[data-testid="source-report-selection-trigger"]', force=True)
        await page.wait_for_timeout(200)
        await page.fill('[data-testid="source-report-selection-search"]', 'PHAUD122')
        await page.wait_for_timeout(500)
        await page.click(f'[data-testid="source-report-selection-option-{loan_id}"]', force=True)
        await page.fill('[data-testid="source-report-from"]', '2029-01-01')
        await page.fill('[data-testid="source-report-to"]', '2029-01-31')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_selector('[data-testid="source-report-period_interest_cost"]', timeout=15000)
        loan_cost = await page.locator('[data-testid="source-report-period_interest_cost"]').text_content()
        loan_principal = await page.locator('[data-testid="source-report-closing_principal"]').text_content()
        print(f"Step 3: Mobile loan metrics cost={loan_cost}, principal={loan_principal}")
        overflow_loan = await page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        print(f"Step 3b: Mobile loan overflow sw={overflow_loan['sw']} cw={overflow_loan['cw']}")
        await page.screenshot(path='/app/test_reports/artifacts_iter133_ui_mobile/automation_output/20261026_155709_1470cd6af88e/mobile_loan_interest_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Bank book mobile
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/bank-book')
        await page.wait_for_selector('[data-testid="source-report-selection-trigger"]', timeout=10000)
        await page.click('[data-testid="source-report-selection-trigger"]', force=True)
        await page.wait_for_timeout(200)
        await page.fill('[data-testid="source-report-selection-search"]', 'PHAUD124')
        await page.wait_for_timeout(500)
        await page.click(f'[data-testid="source-report-selection-option-{bank_id}"]', force=True)
        selected_bank_label = await page.locator('[data-testid="source-report-selection-trigger"]').text_content()
        print(f"Step 4: Mobile selected bank label={selected_bank_label}")
        await page.fill('[data-testid="source-report-from"]', '2029-04-01')
        await page.fill('[data-testid="source-report-to"]', '2029-06-30')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_selector('[data-testid="source-report-closing_balance"]', timeout=15000)
        bank_close = await page.locator('[data-testid="source-report-closing_balance"]').text_content()
        print(f"Step 4b: Mobile bank closing={bank_close}")
        overflow_bank = await page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        print(f"Step 4c: Mobile bank overflow sw={overflow_bank['sw']} cw={overflow_bank['cw']}")

        # Site cost mobile
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/site-cost')
        await page.wait_for_selector('[data-testid="source-report-selection-trigger"]', timeout=10000)
        await page.click('[data-testid="source-report-selection-trigger"]', force=True)
        await page.wait_for_timeout(200)
        await page.fill('[data-testid="source-report-selection-search"]', 'PHAUD124')
        await page.wait_for_timeout(500)
        await page.click(f'[data-testid="source-report-selection-option-{site_id}"]', force=True)
        selected_site_label = await page.locator('[data-testid="source-report-selection-trigger"]').text_content()
        print(f"Step 5: Mobile selected site label={selected_site_label}")
        await page.fill('[data-testid="source-report-from"]', '2029-04-01')
        await page.fill('[data-testid="source-report-to"]', '2029-06-30')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_selector('[data-testid="source-report-purchase_cost"]', timeout=15000)
        purchase = await page.locator('[data-testid="source-report-purchase_cost"]').text_content()
        stock = await page.locator('[data-testid="source-report-closing_stock_value"]').text_content()
        fuel = await page.locator('[data-testid="source-report-fuel_allocation"]').text_content()
        print(f"Step 5b: Mobile site metrics purchase={purchase}, stock={stock}, fuel={fuel}")
        overflow_site = await page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        print(f"Step 5c: Mobile site overflow sw={overflow_site['sw']} cw={overflow_site['cw']}")
        await page.screenshot(path='/app/test_reports/artifacts_iter133_ui_mobile/automation_output/20261026_155709_1470cd6af88e/mobile_site_cost_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Mobile source reports flow completed")
    except Exception as e:
        print(f"Mobile source reports flow failed: {str(e)}")

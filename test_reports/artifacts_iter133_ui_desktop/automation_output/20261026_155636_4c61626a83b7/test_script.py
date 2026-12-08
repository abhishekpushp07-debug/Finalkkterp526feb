async def run_test(page, output_dir, page_url):
    import os

    loan_id = "64d9bedb-c850-49b0-82eb-62e608c06a57"
    bank_id = "9d866707-c163-4030-9a3b-cb78f03bbcc1"
    site_id = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print("Step 2: Logged in as XX0000 owner")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports')
        await page.wait_for_timeout(1500)
        for tid in [
            'open-source-report-loan-interest',
            'open-source-report-bank-book',
            'open-source-report-site-cost'
        ]:
            vis = await page.locator(f'[data-testid="{tid}"]').is_visible()
            print(f"Step 3: Link {tid} visible={vis}")

        # Loan interest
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
        loan_cash = await page.locator('[data-testid="source-report-period_interest_cash"]').text_content()
        loan_principal = await page.locator('[data-testid="source-report-closing_principal"]').text_content()
        row_text = await page.locator(f'[data-testid="interest-report-row-{loan_id}"]').first.text_content()
        print(f"Step 4: Loan metrics cost={loan_cost}, cash={loan_cash}, principal={loan_principal}")
        print(f"Step 4b: Loan row text={row_text}")

        overflow_loan = await page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        print(f"Step 4c: Loan overflow check sw={overflow_loan['sw']} cw={overflow_loan['cw']}")

        await page.screenshot(path='/app/test_reports/artifacts_iter133_ui_desktop/automation_output/20261026_155636_4c61626a83b7/desktop_loan_interest_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)

        loan_download_path = '/app/test_reports/artifacts_iter133_ui_desktop/loan_interest_current_page.csv'
        async with page.expect_download(timeout=20000) as d1:
            await page.click('[data-testid="source-report-export"]', force=True)
        dl1 = await d1.value
        await dl1.save_as(loan_download_path)
        print(f"Step 5: Loan export suggested={dl1.suggested_filename}")
        with open(loan_download_path, 'r', encoding='utf-8') as f:
            loan_csv = f.read()
        print(f"Step 5b: Loan CSV has period_interest_cost={('period_interest_cost' in loan_csv)} and 31 marker={('31' in loan_csv)}")

        # Bank book with race-search behavior
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/bank-book')
        await page.wait_for_selector('[data-testid="source-report-selection-trigger"]', timeout=10000)
        await page.click('[data-testid="source-report-selection-trigger"]', force=True)
        await page.wait_for_timeout(200)
        await page.fill('[data-testid="source-report-selection-search"]', 'ZZZZ')
        await page.wait_for_timeout(50)
        await page.fill('[data-testid="source-report-selection-search"]', 'PHAUD124')
        await page.wait_for_timeout(600)
        await page.click(f'[data-testid="source-report-selection-option-{bank_id}"]', force=True)
        selected_bank_label = await page.locator('[data-testid="source-report-selection-trigger"]').text_content()
        print(f"Step 6: Selected bank label={selected_bank_label}")

        await page.fill('[data-testid="source-report-from"]', '2029-04-01')
        await page.fill('[data-testid="source-report-to"]', '2029-06-30')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_selector('[data-testid="source-report-closing_balance"]', timeout=15000)
        bank_close = await page.locator('[data-testid="source-report-closing_balance"]').text_content()
        print(f"Step 7: Bank closing metric={bank_close}")

        overflow_bank = await page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        print(f"Step 7b: Bank overflow check sw={overflow_bank['sw']} cw={overflow_bank['cw']}")

        await page.screenshot(path='/app/test_reports/artifacts_iter133_ui_desktop/automation_output/20261026_155636_4c61626a83b7/desktop_bank_book_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)

        bank_download_path = '/app/test_reports/artifacts_iter133_ui_desktop/bank_book.csv'
        async with page.expect_download(timeout=20000) as d2:
            await page.click('[data-testid="source-report-export"]', force=True)
        dl2 = await d2.value
        await dl2.save_as(bank_download_path)
        print(f"Step 8: Bank export suggested={dl2.suggested_filename}")
        with open(bank_download_path, 'r', encoding='utf-8') as f:
            bank_csv = f.read()
        print(f"Step 8b: Bank CSV has closing_balance={('closing_balance' in bank_csv)} and 9990 marker={('9990' in bank_csv)}")

        # Site cost
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/site-cost')
        await page.wait_for_selector('[data-testid="source-report-selection-trigger"]', timeout=10000)
        await page.click('[data-testid="source-report-selection-trigger"]', force=True)
        await page.wait_for_timeout(200)
        await page.fill('[data-testid="source-report-selection-search"]', 'PHAUD124')
        await page.wait_for_timeout(500)
        await page.click(f'[data-testid="source-report-selection-option-{site_id}"]', force=True)
        selected_site_label = await page.locator('[data-testid="source-report-selection-trigger"]').text_content()
        print(f"Step 9: Selected site label={selected_site_label}")

        await page.fill('[data-testid="source-report-from"]', '2029-04-01')
        await page.fill('[data-testid="source-report-to"]', '2029-06-30')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_selector('[data-testid="source-report-purchase_cost"]', timeout=15000)
        purchase = await page.locator('[data-testid="source-report-purchase_cost"]').text_content()
        stock = await page.locator('[data-testid="source-report-closing_stock_value"]').text_content()
        fuel = await page.locator('[data-testid="source-report-fuel_allocation"]').text_content()
        litres = await page.locator('[data-testid="source-report-fuel_net_litres"]').text_content()
        print(f"Step 10: Site metrics purchase={purchase}, stock={stock}, fuel={fuel}, litres={litres}")

        overflow_site = await page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        print(f"Step 10b: Site overflow check sw={overflow_site['sw']} cw={overflow_site['cw']}")

        await page.screenshot(path='/app/test_reports/artifacts_iter133_ui_desktop/automation_output/20261026_155636_4c61626a83b7/desktop_site_cost_1920x1080.jpeg', type="jpeg", quality=40, full_page=False)

        site_download_path = '/app/test_reports/artifacts_iter133_ui_desktop/site_purchase_usage.csv'
        async with page.expect_download(timeout=20000) as d3:
            await page.click('[data-testid="source-report-export"]', force=True)
        dl3 = await d3.value
        await dl3.save_as(site_download_path)
        print(f"Step 11: Site export suggested={dl3.suggested_filename}")
        with open(site_download_path, 'r', encoding='utf-8') as f:
            site_csv = f.read()
        print(f"Step 11b: Site CSV has purchase_cost={('purchase_cost' in site_csv)} and 1000 marker={('1000' in site_csv)} and fuel marker={('500' in site_csv)}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Desktop source reports flow completed")
    except Exception as e:
        print(f"Desktop source reports flow failed: {str(e)}")

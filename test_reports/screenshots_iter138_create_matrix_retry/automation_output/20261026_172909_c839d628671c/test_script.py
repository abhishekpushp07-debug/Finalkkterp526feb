async def run_test(page, output_dir, page_url):
    try:
        loan_name = "PHAUD138 Permission Loan Limit"

        async def login_as_employee():
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
            await page.fill('[data-testid="login-company-code"]', "XX0000")
            await page.fill('[data-testid="login-phone"]', "9000000126")
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1400)

        async def check_matrix(label):
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
            await page.get_by_text(loan_name, exact=True).first.click(force=True)
            await page.wait_for_timeout(800)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)

            for btn in ["Drawdown", "Payment", "Refund"]:
                count = await page.get_by_role("button", name=btn, exact=True).count()
                assert count > 0, f"{btn} missing on {label}"

            for hidden in ["Rate change", "Interest correction", "Close loan"]:
                count = await page.get_by_role("button", name=hidden, exact=True).count()
                assert count == 0, f"{hidden} should be hidden on {label}"

            for btn in ["Drawdown", "Payment", "Refund"]:
                await page.get_by_role("button", name=btn, exact=True).click(force=True)
                await page.wait_for_timeout(250)
                await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
                save_count = await page.locator('[data-testid="loan-action-save"]').count()
                assert save_count > 0, f"Save missing in {btn} dialog on {label}"
                await page.click('[data-testid="loan-action-cancel"]', force=True)
                await page.wait_for_timeout(250)

            print(f"Create-only matrix passed on {label}")

        await page.set_viewport_size({"width": 1920, "height": 800})
        await login_as_employee()
        await check_matrix("desktop")
        await page.screenshot(path="/app/test_reports/screenshots_iter138_create_matrix_retry/automation_output/20261026_172909_c839d628671c/create_matrix_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(700)
        await check_matrix("mobile")
        await page.screenshot(path="/app/test_reports/screenshots_iter138_create_matrix_retry/automation_output/20261026_172909_c839d628671c/create_matrix_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Create matrix UI verification success")
    except Exception as e:
        print(f"Create matrix UI verification failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        loan_name = "PHAUD138 Permission Loan Limit"

        async def login_as_employee():
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
            await page.fill('[data-testid="login-company-code"]', "XX0000")
            await page.fill('[data-testid="login-phone"]', "9000000126")
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1200)
            print("Logged in as RBAC126 employee")

        async def check_create_matrix(label):
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
            await page.wait_for_timeout(900)

            name_locator = page.get_by_text(loan_name, exact=True)
            await name_locator.first.click(force=True)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
            print(f"Opened loan detail on {label}")

            for visible_id in ["loan-open-drawdown", "loan-open-payment", "loan-open-refund"]:
                vis = await page.locator(f'[data-testid="{visible_id}"]').count()
                assert vis > 0, f"{visible_id} missing on {label}"

            for hidden_id in ["loan-open-rate", "loan-open-override", "loan-open-close"]:
                vis = await page.locator(f'[data-testid="{hidden_id}"]').count()
                assert vis == 0, f"{hidden_id} should be hidden on {label}"

            for open_id in ["loan-open-drawdown", "loan-open-payment", "loan-open-refund"]:
                await page.click(f'[data-testid="{open_id}"]', force=True)
                await page.wait_for_timeout(250)
                await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
                save_count = await page.locator('[data-testid="loan-action-save"]').count()
                assert save_count > 0, f"Save button missing for {open_id} on {label}"
                await page.click('[data-testid="loan-action-cancel"]', force=True)
                await page.wait_for_timeout(250)

            print(f"Create matrix verified on {label}")

        await page.set_viewport_size({"width": 1920, "height": 800})
        await login_as_employee()
        await check_create_matrix("desktop 1920x800")
        await page.screenshot(path="/app/test_reports/screenshots_iter138_create_matrix/automation_output/20261026_172850_3eb421a0c21f/create_matrix_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(700)
        await check_create_matrix("mobile 390x844")
        await page.screenshot(path="/app/test_reports/screenshots_iter138_create_matrix/automation_output/20261026_172850_3eb421a0c21f/create_matrix_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Create-grant UI matrix success")
    except Exception as e:
        print(f"Create-grant UI matrix failed: {str(e)}")

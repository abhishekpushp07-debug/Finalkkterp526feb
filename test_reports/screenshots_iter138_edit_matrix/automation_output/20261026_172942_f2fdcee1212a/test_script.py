async def run_test(page, output_dir, page_url):
    try:
        loan_name = "PHAUD138 Permission Loan Limit"
        close_reason = "Permission verification complete; unused limit closed"

        async def login_employee():
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
            await page.fill('[data-testid="login-company-code"]', "XX0000")
            await page.fill('[data-testid="login-phone"]', "9000000126")
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1400)

        async def open_target_loan():
            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/loans", wait_until="domcontentloaded")
            await page.wait_for_selector('[data-testid="loans-page"]', timeout=20000)
            await page.get_by_text(loan_name, exact=True).first.click(force=True)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
            await page.wait_for_timeout(700)

        async def verify_edit_only(label, perform_close):
            await open_target_loan()

            for btn in ["Rate change", "Interest correction", "Close loan"]:
                count = await page.get_by_role("button", name=btn, exact=True).count()
                assert count > 0, f"{btn} missing on {label}"

            for hidden in ["Drawdown", "Payment", "Refund"]:
                count = await page.get_by_role("button", name=hidden, exact=True).count()
                assert count == 0, f"{hidden} should be hidden on {label}"

            for btn in ["Rate change", "Interest correction"]:
                await page.get_by_role("button", name=btn, exact=True).click(force=True)
                await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
                save_count = await page.locator('[data-testid="loan-action-save"]').count()
                assert save_count > 0, f"Save missing in {btn} dialog on {label}"
                await page.click('[data-testid="loan-action-cancel"]', force=True)
                await page.wait_for_timeout(250)

            if perform_close:
                await page.get_by_role("button", name="Close loan", exact=True).click(force=True)
                await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
                await page.fill('[data-testid="loan-action-date"]', "2029-04-01")
                await page.fill('[data-testid="loan-action-reason"]', close_reason)
                save_btn = page.locator('[data-testid="loan-action-save"]')
                assert await save_btn.count() > 0, "Save missing in close dialog"
                await save_btn.click(force=True)
                await page.wait_for_timeout(1200)
                terms = await page.locator('[data-testid="loan-detail-terms"]').first.text_content()
                assert terms and "closed 2029-04-01" in terms.lower(), f"Close did not persist on {label}: {terms}"
                print(f"Closed loan through UI on {label}")
            else:
                await page.get_by_role("button", name="Close loan", exact=True).click(force=True)
                await page.wait_for_selector('[data-testid="loan-action-dialog"]', timeout=10000)
                save_count = await page.locator('[data-testid="loan-action-save"]').count()
                assert save_count > 0, f"Save missing in close dialog on {label}"
                await page.click('[data-testid="loan-action-cancel"]', force=True)

            print(f"Edit-only matrix passed on {label}")

        await page.set_viewport_size({"width": 390, "height": 844})
        await login_employee()
        await verify_edit_only("mobile 390x844", perform_close=False)
        await page.screenshot(path="/app/test_reports/screenshots_iter138_edit_matrix/automation_output/20261026_172942_f2fdcee1212a/edit_matrix_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(700)
        await verify_edit_only("desktop 1920x800", perform_close=True)
        await page.screenshot(path="/app/test_reports/screenshots_iter138_edit_matrix/automation_output/20261026_172942_f2fdcee1212a/edit_matrix_desktop_closed.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Edit matrix + close flow success")
    except Exception as e:
        print(f"Edit matrix + close flow failed: {str(e)}")

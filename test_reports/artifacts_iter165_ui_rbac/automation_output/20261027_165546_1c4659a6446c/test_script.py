async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '9000000126')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_timeout(2500)

        has_home = await page.locator('[data-testid="simple-reports-home"]').count()
        denied_text = await page.locator('text=Access denied').count()
        print(f"No-grant /reports: simple_home={has_home}, access_denied_text={denied_text}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/advanced', wait_until='domcontentloaded')
        await page.wait_for_timeout(2000)
        adv_home = await page.locator('[data-testid="reports-center-home"]').count()
        denied_text2 = await page.locator('text=Access denied').count()
        print(f"No-grant /reports/advanced: reports_home={adv_home}, access_denied_text={denied_text2}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"RBAC UI run failed: {str(e)}")

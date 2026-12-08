async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report', wait_until='domcontentloaded')
        await page.wait_for_timeout(3000)

        count = await page.locator('[data-testid="company-salary-basis"]').count()
        print(f'company-salary-basis count: {count}')

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.screenshot(path='/app/test_reports/artifacts_iter162_company_report/automation_output/20261027_142339_23b5a3022e27/company_report_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

    except Exception as e:
        print(f'Company report probe failure: {str(e)}')


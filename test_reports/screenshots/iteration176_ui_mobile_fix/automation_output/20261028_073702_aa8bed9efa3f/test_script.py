async def run_test(page, output_dir, page_url):
    try:
        base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
        await page.set_viewport_size({"width": 390, "height": 844})

        async def login_if_needed():
            if await page.locator('[data-testid="login-company-code"]').count() > 0:
                await page.fill('[data-testid="login-company-code"]', 'IT5105')
                await page.fill('[data-testid="login-phone"]', '9348751676')
                await page.click('[data-testid="login-submit"]', force=True)
                await page.wait_for_url('**/dashboard**', timeout=20000)
                print('Logged in again')

        async def capture(path, prefix, tag):
            await page.goto(f"{base_url}{path}")
            await page.wait_for_timeout(1500)
            await login_if_needed()
            if await page.locator('[data-testid="report-content"]').count() == 0:
                if await page.locator(f'[data-testid="{prefix}-home-grid"]').count() > 0:
                    await page.locator(f'[data-testid^="{prefix}-card-"]').first.click(force=True)
                    await page.wait_for_selector('[data-testid="report-content"]', timeout=20000)
            await page.wait_for_timeout(1200)
            await page.screenshot(path=f"/app/test_reports/screenshots/iteration176_ui_mobile_fix/automation_output/20261028_073702_aa8bed9efa3f/{tag}_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
            print(f"Captured mobile: {tag}")

        await capture('/reports/site-transfers', 'st-report', 'site_transfers')
        await capture('/reports/roznamcha', 'rz-report', 'roznamcha')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Mobile fix run failed: {str(e)}")

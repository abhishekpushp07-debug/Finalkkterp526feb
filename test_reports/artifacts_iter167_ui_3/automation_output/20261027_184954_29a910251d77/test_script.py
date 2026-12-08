async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances', wait_until='networkidle')
        await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=15000)
        dims = await page.evaluate('''() => ({
            doc_w: document.documentElement.scrollWidth,
            win_w: window.innerWidth,
            has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Desktop 1920x800 overflow check: {dims}")
        await page.screenshot(path='/app/test_reports/artifacts_iter167_ui_3/automation_output/20261027_184954_29a910251d77/opening_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Desktop overflow check failed: {str(e)}")

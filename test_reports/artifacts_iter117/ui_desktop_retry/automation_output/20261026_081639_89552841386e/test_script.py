async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=15000)
        await page.wait_for_timeout(1500)

        await page.fill('[data-testid="advance-search"]', 'PHAUD117')
        await page.wait_for_timeout(1200)

        rows = await page.locator('[data-testid^="advance-row-"]').count()
        settles = await page.locator('[data-testid^="settle-"]').count()
        print(f"Probe rows={rows} settle_buttons={settles}")

        texts = await page.evaluate("""() => {
          return Array.from(document.querySelectorAll('[data-testid^="advance-reference-"]')).map(el => el.textContent || '');
        }""")
        print(f"Probe references={texts}")

        if settles > 0:
          await page.locator('[data-testid^="settle-"]').first.click(force=True)
          await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
          await page.screenshot(path='/app/test_reports/artifacts_iter117/ui_desktop_retry/automation_output/20261026_081639_89552841386e/settle_dialog_probe.jpeg', type="jpeg", quality=40, full_page=False)
          print('Probe opened settle dialog')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Probe failed: {str(e)}")

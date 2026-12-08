async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_timeout(400)

        if await page.get_by_test_id("login-page").count() > 0:
            await page.get_by_test_id("login-company-code").first.fill("XX0000")
            await page.get_by_test_id("login-phone").first.fill("1")
            await page.get_by_test_id("login-submit").first.click(force=True)
            await page.wait_for_timeout(2500)

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)

        if await page.get_by_test_id("company-modal-close").count() > 0:
            await page.get_by_test_id("company-modal-close").first.click(force=True)
            await page.wait_for_timeout(350)

        await page.locator('[data-testid="company-report-page"]').first.scroll_into_view_if_needed()
        await page.wait_for_timeout(700)
        await page.screenshot(path="/app/test_reports/screenshots/iteration175/automation_output/20261027_191736_9ea357096b51/company_report_desktop_heading_row.jpeg", type="jpeg", quality=40, full_page=False)
        print("Retake screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Retake screenshot failure: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

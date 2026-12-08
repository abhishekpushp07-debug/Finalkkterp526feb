async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")

        await page.wait_for_timeout(500)
        if await page.get_by_test_id("login-page").count() > 0:
            await page.get_by_test_id("login-company-code").first.fill("XX0000")
            await page.wait_for_timeout(200)
            await page.get_by_test_id("login-phone").first.fill("1")
            await page.wait_for_timeout(200)
            await page.get_by_test_id("login-submit").first.click(force=True)
            print("Step 2: Login submitted")
            await page.wait_for_timeout(2500)
        else:
            print("Step 2: Already logged in session")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        await page.wait_for_selector('[data-testid="opening-balances-heading"]', timeout=20000)
        print("Step 3: Opening balances page loaded")

        row_count = await page.locator('[data-testid^="opening-row-"]').count()
        if row_count > 0:
            await page.locator('[data-testid^="opening-row-"]').first.scroll_into_view_if_needed()
            print(f"Step 4: Found opening rows: {row_count}")
        else:
            print("Step 4: No opening rows found")

        await page.screenshot(path="/app/test_reports/screenshots/iteration175/automation_output/20261027_191700_256e33f1b4e8/opening_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 5: Desktop opening screenshot captured")

        if await page.get_by_test_id("opening-existing-toggle").count() > 0:
            await page.get_by_test_id("opening-existing-toggle").first.click(force=True)
            await page.wait_for_timeout(800)
            print("Step 6: Existing openings toggle clicked")

        review_buttons = page.locator('[data-testid^="opening-review-"]')
        if await review_buttons.count() > 0:
            await review_buttons.first.click(force=True)
            await page.wait_for_timeout(500)
            if await page.get_by_test_id("opening-review-content").count() > 0:
                print("Step 7: Opening review dialog visible")
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(350)

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)
        print("Step 8: Company report page loaded")

        if await page.get_by_test_id("company-apply-filters").count() > 0:
            await page.get_by_test_id("company-apply-filters").first.click(force=True)
            await page.wait_for_timeout(1800)
            print("Step 9: Company report apply clicked")

        await page.screenshot(path="/app/test_reports/screenshots/iteration175/automation_output/20261027_191700_256e33f1b4e8/company_report_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 10: Desktop company report screenshot captured")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(800)
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)

        mobile_reviews = page.locator('[data-testid^="opening-review-"]')
        if await mobile_reviews.count() > 0:
            await mobile_reviews.first.click(force=True)
            await page.wait_for_timeout(350)
            print("Step 11: Mobile opening dialog opened")

        await page.screenshot(path="/app/test_reports/screenshots/iteration175/automation_output/20261027_191700_256e33f1b4e8/opening_mobile.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 12: Mobile screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI testing completed successfully")
    except Exception as e:
        print(f"UI testing failure: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

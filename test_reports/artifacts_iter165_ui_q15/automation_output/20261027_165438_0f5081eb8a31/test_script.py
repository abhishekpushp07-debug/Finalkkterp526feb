async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print("Login completed")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=15000)
        await page.click('[data-testid="section-people"]', force=True)
        await page.wait_for_selector('[data-testid="simple-section-detail"]', timeout=10000)
        await page.locator('[data-testid^="report-"]', has_text='Lender Interest').first.click(force=True)
        await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)

        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.fill('[data-testid="report-filter-from-date"]', '2026-01-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2026-12-31')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2600)

        source_report = await page.locator('[data-testid="source-position-report"]').count()
        print(f"Source report visible count: {source_report}")

        details_openers = page.locator('[data-testid$="-open"]')
        details_count = await details_openers.count()
        print(f"Details rows count: {details_count}")
        if details_count > 0:
            await details_openers.first.click(force=True)
            await page.wait_for_timeout(500)

        source_links = page.locator('[data-testid$="-source-link"]')
        link_count = await source_links.count()
        print(f"Original source link count: {link_count}")
        if link_count > 0:
            href = await source_links.first.get_attribute('href')
            print(f"First source link href: {href}")

        # Export behavior check
        await page.click('[data-testid="export-excel-btn"]', force=True)
        await page.wait_for_timeout(1200)
        await page.click('[data-testid="export-pdf-btn"]', force=True)
        await page.wait_for_timeout(1200)
        print("Clicked Excel/PDF export buttons")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Q15 focused UI test completed")
    except Exception as e:
        print(f"Q15 focused UI test failed: {str(e)}")

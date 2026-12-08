async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=15000)
        await page.click('[data-testid="section-people"]', force=True)
        await page.wait_for_selector('[data-testid="simple-section-detail"]', timeout=10000)

        card = page.locator('div[data-testid^="report-"]', has_text='Lender & Interest').first
        await card.click(force=True)
        await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2500)

        source_count = await page.locator('[data-testid="source-position-report"]').count()
        details_count = await page.locator('[data-testid$="-open"]').count()
        print(f"Q15 source_count={source_count}, details_count={details_count}")

        if details_count > 0:
            await page.locator('[data-testid$="-open"]').first.click(force=True)
            await page.wait_for_timeout(500)

        link_count = await page.locator('[data-testid$="-source-link"]').count()
        print(f"Q15 source-link count={link_count}")

        await page.click('[data-testid="export-excel-btn"]', force=True)
        await page.wait_for_timeout(1200)
        await page.click('[data-testid="export-pdf-btn"]', force=True)
        await page.wait_for_timeout(1200)
        print("Q15 export buttons clicked")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Q15 corrected run failed: {str(e)}")

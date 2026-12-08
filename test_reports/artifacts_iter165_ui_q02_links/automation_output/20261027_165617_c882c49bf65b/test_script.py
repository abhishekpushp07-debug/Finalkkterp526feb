async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.click('[data-testid="section-suppliers"]', force=True)
        await page.locator('[data-testid^="report-"]', has_text='Supplier Transactions').first.click(force=True)
        await page.wait_for_selector('[data-testid="simple-report-detail"]', timeout=12000)
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2000)
        openers = await page.locator('[data-testid$="-open"]').count()
        if openers > 0:
            await page.locator('[data-testid$="-open"]').first.click(force=True)
            await page.wait_for_timeout(400)
        links = await page.locator('[data-testid$="-source-link"]').count()
        related_links = await page.locator('[data-testid$="-related-payment-link"]').count()
        print(f"Q02 openers={openers}, source_links={links}, related_payment_links={related_links}")
    except Exception as e:
        print(f"Q02 link check failed: {str(e)}")

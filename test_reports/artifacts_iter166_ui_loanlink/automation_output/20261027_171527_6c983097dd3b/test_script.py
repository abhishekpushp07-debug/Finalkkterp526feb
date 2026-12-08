async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '1')
        await page.get_by_role('button', name='Sign In', exact=True).click(force=True)
        await page.wait_for_timeout(4500)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old')
        await page.wait_for_timeout(4500)
        if await page.get_by_text('People', exact=True).count() > 0:
            await page.get_by_text('People', exact=True).first.click(force=True)
            await page.wait_for_timeout(700)
        if await page.get_by_text('Lender & Interest', exact=True).count() > 0:
            await page.get_by_text('Lender & Interest', exact=True).first.click(force=True)
            await page.wait_for_timeout(1000)
        if await page.get_by_role('button', name='Apply').count() > 0:
            await page.get_by_role('button', name='Apply').first.click(force=True)
        await page.wait_for_timeout(4500)

        opens = page.locator('[data-testid$="-open"]')
        for i in range(min(await opens.count(), 6)):
            await opens.nth(i).click(force=True)
            await page.wait_for_timeout(180)

        links = await page.evaluate("""() => Array.from(document.querySelectorAll('a[href*="/loans?source="]')).map(a => ({href:a.getAttribute('href'), target:a.getAttribute('target'), text:a.textContent}))""")
        print(f"loan_links={links}")

        link = page.locator('a[href*="/loans?source="]').first
        if await link.count() > 0:
            before = page.url
            await link.click(force=True)
            await page.wait_for_timeout(2500)
            after = page.url
            print(f"loan link click URL before={before} after={after}")
            await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_loanlink/automation_output/20261027_171527_6c983097dd3b/loan_link_click_result_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        else:
            print('No loan source link found after apply')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Loan behavior script failed: {str(e)}")

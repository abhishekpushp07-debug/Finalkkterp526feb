async def run_test(page, output_dir, page_url):
    try:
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
        for i in range(min(await opens.count(), 8)):
            await opens.nth(i).click(force=True)
            await page.wait_for_timeout(220)

        link = page.locator('a[href*="/loans?source="]').first
        if await link.count() == 0:
            print('No loan source link found')
        else:
            await link.scroll_into_view_if_needed()
            await page.wait_for_timeout(300)
            async with page.expect_popup() as popup_info:
                await link.click()
            popup = await popup_info.value
            await popup.set_viewport_size({"width": 1920, "height": 800})
            await popup.wait_for_timeout(3000)
            print(f"Loan popup final URL: {popup.url}")
            await popup.screenshot(path='/app/test_reports/artifacts_iter166_ui_loanpopup_final/loan_popup_1920x800.jpeg', quality=40, full_page=False)
            await popup.close()

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Loan popup final attempt failed: {str(e)}")

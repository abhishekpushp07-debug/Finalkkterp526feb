async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

        async def popup_click(selector, name, shot):
            try:
                async with page.expect_popup() as pi:
                    await page.locator(selector).first.click(force=True)
                p = await pi.value
                await p.set_viewport_size({"width": 1920, "height": 800})
                await p.wait_for_timeout(2500)
                print(f"{name} popup opened: {p.url}")
                await p.screenshot(path=shot, quality=40, full_page=False)
                await p.close()
                return True
            except Exception as e:
                print(f"{name} popup failed: {str(e)}")
                return False

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '1')
        await page.get_by_role('button', name='Sign In', exact=True).click(force=True)
        await page.wait_for_timeout(4000)

        # FD popup from report row
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(2500)
        await page.get_by_text('FD Summary', exact=True).first.click(force=True)
        await page.wait_for_timeout(1200)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        await page.wait_for_timeout(3500)
        if await page.get_by_test_id('source-positions-0-open').count() > 0:
            await page.get_by_test_id('source-positions-0-open').first.click(force=True)
            await page.wait_for_timeout(400)
        await popup_click('[data-testid="source-positions-0-source-link"]', 'FD source', '/app/test_reports/artifacts_iter166_ui_popup_focus/fd_popup_1920x800.jpeg')

        # BG popup from BG summary
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(2200)
        await page.get_by_text('BG Summary', exact=True).first.click(force=True)
        await page.wait_for_timeout(1300)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        await page.wait_for_timeout(3500)
        if await page.get_by_test_id('source-positions-0-open').count() > 0:
            await page.get_by_test_id('source-positions-0-open').first.click(force=True)
            await page.wait_for_timeout(400)
        await popup_click('[data-testid="source-positions-0-source-link"]', 'BG source', '/app/test_reports/artifacts_iter166_ui_popup_focus/bg_popup_1920x800.jpeg')

        # Loan popup from reports old q15 links
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old')
        await page.wait_for_timeout(4500)
        if await page.get_by_text('People', exact=True).count() > 0:
            await page.get_by_text('People', exact=True).first.click(force=True)
            await page.wait_for_timeout(600)
        if await page.get_by_text('Lender & Interest', exact=True).count() > 0:
            await page.get_by_text('Lender & Interest', exact=True).first.click(force=True)
            await page.wait_for_timeout(800)
        if await page.get_by_role('button', name='Apply').count() > 0:
            await page.get_by_role('button', name='Apply').first.click(force=True)
        await page.wait_for_timeout(4000)
        # expand rows first
        opens = page.locator('[data-testid$="-open"]')
        for i in range(min(await opens.count(), 5)):
            await opens.nth(i).click(force=True)
            await page.wait_for_timeout(180)
        await popup_click('a[href*="/loans?source="]', 'Loan source', '/app/test_reports/artifacts_iter166_ui_popup_focus/loan_popup_1920x800.jpeg')

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(2200)
        await page.get_by_text('FD Summary', exact=True).first.click(force=True)
        await page.wait_for_timeout(1200)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        await page.wait_for_timeout(3000)
        if await page.get_by_test_id('source-positions-0-open').count() > 0:
            await page.get_by_test_id('source-positions-0-open').first.click(force=True)
            await page.wait_for_timeout(300)
        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_popup_focus/automation_output/20261027_171358_bf7a4a1f1743/fd_expanded_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Focused popup script failed: {str(e)}")

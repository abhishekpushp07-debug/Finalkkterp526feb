async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
        loan_id = "e657362c-d696-4fae-966d-c5d728c1f107"
        fd_id = "1d664984-a1b7-4156-8017-63d922dca165"
        bg_id = "dff242de-908a-43c1-bccc-286578db8a34"

        print("Step 1: Login as XX0000 owner")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(1000)
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '1')
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(4000)
        print(f"Logged in URL: {page.url}")

        print("Step 2: Open /reports/fd-bg")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(5000)

        open_buttons = page.locator('[data-testid$="-open"]')
        count = await open_buttons.count()
        print(f"Found expandable rows: {count}")
        for i in range(min(count, 8)):
            await open_buttons.nth(i).click(force=True)
            await page.wait_for_timeout(250)

        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_owner/automation_output/20261027_171102_00424686f727/reports_fd_bg_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 3: Try popup for FD source link")
        fd_link = page.locator(f'a[href*="/fd?source={fd_id}"]')
        if await fd_link.count() > 0:
            async with page.expect_popup() as fd_popup_info:
                await fd_link.first.click(force=True)
            fd_popup = await fd_popup_info.value
            await fd_popup.set_viewport_size({"width": 1920, "height": 800})
            await fd_popup.wait_for_timeout(3000)
            if await fd_popup.locator('[data-testid="fd-original-source"]').count() > 0:
                print("FD popup opened with original source panel")
            await fd_popup.screenshot(path='/app/test_reports/artifacts_iter166_ui_owner/fd_popup_desktop_1920x800.jpeg', quality=40, full_page=False)
            await fd_popup.close()
        else:
            print("FD link not found on /reports/fd-bg")

        print("Step 4: Try popup for BG source link")
        bg_link = page.locator(f'a[href*="/bg?source={bg_id}"]')
        if await bg_link.count() > 0:
            async with page.expect_popup() as bg_popup_info:
                await bg_link.first.click(force=True)
            bg_popup = await bg_popup_info.value
            await bg_popup.set_viewport_size({"width": 1920, "height": 800})
            await bg_popup.wait_for_timeout(3000)
            if await bg_popup.locator('[data-testid="bg-page"]').count() > 0:
                print("BG popup opened with BG page content")
            await bg_popup.screenshot(path='/app/test_reports/artifacts_iter166_ui_owner/bg_popup_desktop_1920x800.jpeg', quality=40, full_page=False)
            await bg_popup.close()
        else:
            print("BG link not found on /reports/fd-bg")

        print("Step 5: Open /reports/old and check loan source popup")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old')
        await page.wait_for_timeout(5000)
        if await page.get_by_text('People', exact=True).count() > 0:
            await page.get_by_text('People', exact=True).first.click(force=True)
            await page.wait_for_timeout(800)
        if await page.get_by_text('Lender & Interest', exact=True).count() > 0:
            await page.get_by_text('Lender & Interest', exact=True).first.click(force=True)
            await page.wait_for_timeout(1000)
        if await page.get_by_role('button', name='Apply').count() > 0:
            await page.get_by_role('button', name='Apply').first.click(force=True)
            await page.wait_for_timeout(4000)

        loan_expand = page.locator('[data-testid$="-open"]')
        lcount = await loan_expand.count()
        for i in range(min(lcount, 8)):
            await loan_expand.nth(i).click(force=True)
            await page.wait_for_timeout(200)

        loan_link = page.locator(f'a[href*="/loans?source={loan_id}"]')
        if await loan_link.count() > 0:
            async with page.expect_popup() as loan_popup_info:
                await loan_link.first.click(force=True)
            loan_popup = await loan_popup_info.value
            await loan_popup.set_viewport_size({"width": 1920, "height": 800})
            await loan_popup.wait_for_timeout(3000)
            if await loan_popup.locator('[data-testid="loans-page"]').count() > 0 or await loan_popup.get_by_text('Disbursement', exact=True).count() > 0:
                print("Loan popup opened with loan details content")
            await loan_popup.screenshot(path='/app/test_reports/artifacts_iter166_ui_owner/loan_popup_desktop_1920x800.jpeg', quality=40, full_page=False)
            await loan_popup.close()
        else:
            print("Loan source link not found in Q15 report")

        print("Step 6: Mobile viewport check and source rows")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(5000)
        mobile_open = page.locator('[data-testid$="-open"]')
        if await mobile_open.count() > 0:
            await mobile_open.first.click(force=True)
            await page.wait_for_timeout(400)
        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_owner/automation_output/20261027_171102_00424686f727/reports_fd_bg_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 7: Open /reports/detailed and capture source list state")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/detailed')
        await page.wait_for_timeout(5000)
        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_owner/automation_output/20261027_171102_00424686f727/reports_detailed_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI owner flow failed: {str(e)}")

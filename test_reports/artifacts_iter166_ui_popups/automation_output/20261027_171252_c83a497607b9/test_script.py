async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
        loan_id = "e657362c-d696-4fae-966d-c5d728c1f107"
        fd_id = "1d664984-a1b7-4156-8017-63d922dca165"
        bg_id = "dff242de-908a-43c1-bccc-286578db8a34"

        async def open_popup_and_capture(link_locator, name, expect_selector=None, expect_text=None, shot=None):
            if await link_locator.count() == 0:
                print(f"{name}: link not found")
                return False
            async with page.expect_popup() as popup_info:
                await link_locator.first.click(force=True)
            popup = await popup_info.value
            await popup.set_viewport_size({"width": 1920, "height": 800})
            await popup.wait_for_timeout(3500)
            ok = True
            if expect_selector:
                ok = await popup.locator(expect_selector).count() > 0
            if expect_text:
                ok = ok and (await popup.get_by_text(expect_text).count() > 0)
            print(f"{name}: popup_url={popup.url} visible_ok={ok}")
            if shot:
                await popup.screenshot(path=shot, quality=40, full_page=False)
            await popup.close()
            return ok

        print("Step 1: Login owner")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '1')
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(4000)

        print("Step 2: FD popup from /reports/fd-bg")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(2500)
        await page.get_by_text('FD Summary', exact=True).first.click(force=True)
        await page.wait_for_timeout(1500)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        await page.wait_for_timeout(3500)
        await open_popup_and_capture(
            page.locator(f'a[href*="/fd?source={fd_id}"]'),
            'FD source',
            expect_selector='[data-testid="fd-page"]',
            shot='/app/test_reports/artifacts_iter166_ui_popups/fd_popup_1920x800.jpeg'
        )

        print("Step 3: BG popup from /reports/fd-bg")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(2000)
        await page.get_by_text('BG Summary', exact=True).first.click(force=True)
        await page.wait_for_timeout(1500)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        await page.wait_for_timeout(3500)
        await open_popup_and_capture(
            page.locator(f'a[href*="/bg?source={bg_id}"]'),
            'BG source',
            expect_selector='[data-testid="bg-page"]',
            shot='/app/test_reports/artifacts_iter166_ui_popups/bg_popup_1920x800.jpeg'
        )

        print("Step 4: Loan popup from /reports/detailed")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/detailed')
        await page.wait_for_timeout(2500)
        if await page.get_by_text('Loans', exact=True).count() > 0:
            await page.get_by_text('Loans', exact=True).first.click(force=True)
            await page.wait_for_timeout(1500)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        elif await page.get_by_role('button', name='Apply').count() > 0:
            await page.get_by_role('button', name='Apply').first.click(force=True)
        await page.wait_for_timeout(4000)
        open_rows = page.locator('[data-testid$="-open"]')
        for i in range(min(await open_rows.count(), 6)):
            await open_rows.nth(i).click(force=True)
            await page.wait_for_timeout(180)
        loan_link = page.locator(f'a[href*="/loans?source={loan_id}"]')
        if await loan_link.count() == 0:
            loan_link = page.locator('a[href*="/loans?source="]')
        await open_popup_and_capture(
            loan_link,
            'Loan source',
            expect_selector='[data-testid="loans-page"]',
            shot='/app/test_reports/artifacts_iter166_ui_popups/loan_popup_1920x800.jpeg'
        )

        print("Step 5: Verify bill/payment/receipt source links still open")
        for report_name, path, keyword, selector, shot in [
            ('Bills', 'bills', '/bills?source=', '[data-testid="bills-page"]', '/app/test_reports/artifacts_iter166_ui_popups/bill_popup_1920x800.jpeg'),
            ('Payments', 'payments', '/payments?source=', '[data-testid="payments-page"]', '/app/test_reports/artifacts_iter166_ui_popups/payment_popup_1920x800.jpeg'),
            ('Receipts', 'govt-receipts', '/govt-receipts?source=', '[data-testid="govt-receipts-page"]', '/app/test_reports/artifacts_iter166_ui_popups/receipt_popup_1920x800.jpeg'),
        ]:
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/detailed')
            await page.wait_for_timeout(2200)
            if await page.get_by_text(report_name, exact=True).count() > 0:
                await page.get_by_text(report_name, exact=True).first.click(force=True)
                await page.wait_for_timeout(1200)
            if await page.get_by_test_id('report-filter-apply').count() > 0:
                await page.get_by_test_id('report-filter-apply').first.click(force=True)
            elif await page.get_by_role('button', name='Apply').count() > 0:
                await page.get_by_role('button', name='Apply').first.click(force=True)
            await page.wait_for_timeout(3500)
            rows = page.locator('[data-testid$="-open"]')
            for i in range(min(await rows.count(), 4)):
                await rows.nth(i).click(force=True)
                await page.wait_for_timeout(150)
            await open_popup_and_capture(page.locator(f'a[href*="{keyword}"]'), f'{report_name} source', expect_selector=selector, shot=shot)

        print("Step 6: Mobile screenshot with expanded source records")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(2500)
        await page.get_by_text('FD Summary', exact=True).first.click(force=True)
        await page.wait_for_timeout(1200)
        if await page.get_by_test_id('report-filter-apply').count() > 0:
            await page.get_by_test_id('report-filter-apply').first.click(force=True)
        await page.wait_for_timeout(3000)
        mob_rows = page.locator('[data-testid$="-open"]')
        if await mob_rows.count() > 0:
            await mob_rows.first.click(force=True)
            await page.wait_for_timeout(350)
        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_popups/automation_output/20261027_171252_c83a497607b9/fd_summary_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Popup validation failed: {str(e)}")

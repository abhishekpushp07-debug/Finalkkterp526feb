async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '1')
        await page.get_by_role('button', name='Sign In', exact=True).click(force=True)
        await page.wait_for_timeout(4500)

        async def check_link(report_name, href_piece, screenshot):
            try:
                await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/detailed')
                await page.wait_for_timeout(2600)
                if await page.get_by_text(report_name, exact=True).count() > 0:
                    await page.get_by_text(report_name, exact=True).first.click(force=True)
                    await page.wait_for_timeout(1200)
                if await page.get_by_test_id('report-filter-apply').count() > 0:
                    await page.get_by_test_id('report-filter-apply').first.click(force=True)
                elif await page.get_by_role('button', name='Apply').count() > 0:
                    await page.get_by_role('button', name='Apply').first.click(force=True)
                await page.wait_for_timeout(4200)
                opens = page.locator('[data-testid$="-open"]')
                for i in range(min(await opens.count(), 6)):
                    await opens.nth(i).click(force=True)
                    await page.wait_for_timeout(180)

                link = page.locator(f'a[href*="{href_piece}"]').first
                if await link.count() == 0:
                    print(f"{report_name}: no source link for {href_piece}")
                    return
                await link.scroll_into_view_if_needed()
                await page.wait_for_timeout(250)
                async with page.expect_popup() as pi:
                    await link.click()
                popup = await pi.value
                await popup.set_viewport_size({"width": 1920, "height": 800})
                await popup.wait_for_timeout(2500)
                print(f"{report_name}: popup opened {popup.url}")
                await popup.screenshot(path=screenshot, quality=40, full_page=False)
                await popup.close()
            except Exception as e:
                print(f"{report_name}: popup check failed {str(e)}")

        await check_link('Bills', '/bills?source=', '/app/test_reports/artifacts_iter166_ui_corelinks/bill_popup_1920x800.jpeg')
        await check_link('Payments', '/payments?source=', '/app/test_reports/artifacts_iter166_ui_corelinks/payment_popup_1920x800.jpeg')
        await check_link('Govt Receipts', '/govt-receipts?source=', '/app/test_reports/artifacts_iter166_ui_corelinks/receipt_popup_1920x800.jpeg')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Core source link script failed: {str(e)}")

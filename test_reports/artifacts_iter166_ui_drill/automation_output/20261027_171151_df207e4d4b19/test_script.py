async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '1')
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(4000)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(3000)

        print('Click FD Summary card')
        if await page.get_by_text('FD Summary', exact=True).count() > 0:
            await page.get_by_text('FD Summary', exact=True).first.click(force=True)
            await page.wait_for_timeout(3000)

        testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(e=>e.getAttribute('data-testid')).slice(0,120)""")
        print(f"testids_after_fd_summary={testids}")

        if await page.get_by_role('button', name='Apply').count() > 0:
            await page.get_by_role('button', name='Apply').first.click(force=True)
            await page.wait_for_timeout(5000)

        links = await page.evaluate("""() => Array.from(document.querySelectorAll('a[href]')).map(a=>a.getAttribute('href')).filter(Boolean)""")
        source_links = [l for l in links if 'source=' in l or '/loans?' in l or '/fd?' in l or '/bg?' in l]
        print(f"source_links_after_apply={source_links}")

        open_buttons = await page.locator('[data-testid$="-open"]').count()
        print(f"open_buttons_after_apply={open_buttons}")

        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_drill/automation_output/20261027_171151_df207e4d4b19/fd_summary_after_apply_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        print('Navigate to reports/old and click Lender & Interest')
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old')
        await page.wait_for_timeout(4000)
        if await page.get_by_text('People', exact=True).count() > 0:
            await page.get_by_text('People', exact=True).first.click(force=True)
            await page.wait_for_timeout(800)
        if await page.get_by_text('Lender & Interest', exact=True).count() > 0:
            await page.get_by_text('Lender & Interest', exact=True).first.click(force=True)
            await page.wait_for_timeout(1200)
        if await page.get_by_role('button', name='Apply').count() > 0:
            await page.get_by_role('button', name='Apply').first.click(force=True)
            await page.wait_for_timeout(5000)

        links2 = await page.evaluate("""() => Array.from(document.querySelectorAll('a[href]')).map(a=>a.getAttribute('href')).filter(Boolean)""")
        source_links2 = [l for l in links2 if 'source=' in l or '/loans?' in l or '/fd?' in l or '/bg?' in l]
        print(f"source_links_q15={source_links2}")
        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_drill/automation_output/20261027_171151_df207e4d4b19/q15_after_apply_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Drill script failed: {str(e)}")

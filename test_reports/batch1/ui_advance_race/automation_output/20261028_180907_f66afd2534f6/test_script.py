async def run_test(page, output_dir, page_url):
    import asyncio
    await page.set_viewport_size({"width":1920,"height":800})
    try:
        if await page.get_by_test_id('login-company-code').is_visible():
            await page.get_by_test_id('login-company-code').fill('FU1750')
            await page.get_by_test_id('login-phone').fill('9017532522')
            await page.get_by_test_id('login-submit').click(force=True)
            await page.wait_for_timeout(1000)
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/ledgers')
        await page.get_by_test_id('ledgers-page').wait_for(state='visible',timeout=15000)
        await page.get_by_test_id('ledger-date-btn').click(force=True)
        await page.get_by_role('button',name='Custom Range',exact=True).focus()
        await page.get_by_role('button',name='Custom Range',exact=True).press('Enter')
        await page.get_by_test_id('ledger-date-from').fill('2026-01-01')
        await page.get_by_test_id('ledger-date-to').fill('2026-02-02')
        await page.get_by_test_id('ledgers-title').click(force=True)
        await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
        await page.get_by_role('button',name='Full175 Site A',exact=True).click(force=True)
        await page.get_by_role('button',name='Done',exact=True).click(force=True)
        await page.get_by_test_id('ledger-party-select-trigger').click(force=True)
        await page.get_by_test_id('ledger-party-select-search').fill('B1LedgerSupplier')
        await page.wait_for_timeout(500)
        await page.get_by_test_id('ledger-party-select-option-9d91e929-84a1-429c-928f-65b8086719d4').click(force=True)
        await page.get_by_test_id('ref-btn-PAY00022/2026-27').wait_for(state='visible',timeout=15000)
        print('ADVANCE UI BADGE:',await page.get_by_test_id('ledger-settlement-badge').inner_text())
        print('ADVANCE ROW CELLS:',await page.get_by_test_id('ref-btn-PAY00022/2026-27').locator('xpath=ancestor::tr').locator('td').all_text_contents())
        print('ADVANCE CLOSING CARD:',await page.get_by_test_id('closing-balance').inner_text())
        await page.get_by_test_id('ledger-date-btn').click(force=True)
        await page.get_by_test_id('ledger-date-to').fill('2026-01-29')
        await page.get_by_test_id('ledgers-title').click(force=True)
        # Delay an ACTUAL existing API response, no mocked financial payload.
        # The latest SiteB request must win even when older SiteA response arrives last.
        first_started=asyncio.Event()
        async def delay_actual_response(route):
            response=await route.fetch()
            first_started.set()
            await asyncio.sleep(2.5)
            try:
                await route.fulfill(response=response)
            except Exception as e:
                print('Older actual response cancelled:',str(e)[:120])
        await page.route('**/api/ledgers/9d91e929-84a1-429c-928f-65b8086719d4?*site_ids=elite-ledger-ui--2ko1bq9m*',delay_actual_response)
        await page.get_by_test_id('ledger-apply-btn').click(force=True)
        await asyncio.wait_for(first_started.wait(),timeout=15)
        await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
        await page.get_by_role('button',name='All Sites',exact=True).click(force=True)
        await page.get_by_role('button',name='Full175 Site B',exact=True).click(force=True)
        await page.get_by_role('button',name='Done',exact=True).click(force=True)
        async with page.expect_response(lambda r:'/api/ledgers/9d91e929' in r.url and 'site_ids=773bec4c' in r.url) as latest:
            await page.get_by_test_id('ledger-apply-btn').click(force=True)
        latest_response=await latest.value
        print('LATEST real B response:',(await latest_response.json())['summary']['closing_balance'])
        await page.wait_for_timeout(3500)
        print('AFTER older response UI amount:',await page.get_by_test_id('ledger-due-advance-amount').inner_text())
        print('AFTER older response FILTER:',await page.get_by_test_id('ledger-sites').inner_text())
        print('AFTER older response TABLE:',await page.locator('table').first.inner_text())
        await page.unroute_all(behavior='ignoreErrors')
    except Exception as e:
        print('FAIL advance/race verification:',str(e))
    error_text = await page.evaluate('''() => {const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));return errorElements.map(el => el.textContent).join(", ");}''')
    print(f'Found error message: {error_text}' if error_text else 'No error messages found on the page')

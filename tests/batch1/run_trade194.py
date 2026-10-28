"""Read-only UI and focused pytest runner. Preserve all 193 defect artifacts."""
import asyncio
import os
import sys
import pytest
import trade194_harness as h

os.environ['SUPPLIER_VERIFY_ROOT'] = str(h.OUT/'supplier_readonly')
os.environ['TRADE_VERIFY_ROOT'] = str(h.OUT/'oldtrade_readonly')

if sys.argv[1] == 'ui':
    import trade_ui193_final_ui as ui
    ui.OUT = h.OUT
    original_opening = ui.opening_link
    async def readonly_panel(page, kind, actor):
        await original_opening(page, kind, actor)
        pid = h.resume.op(kind,'partial-payment-UI')['response']['payment']['id']
        await page.goto(h.t.BASE_URL+'/payments/'+pid)
        await page.get_by_test_id('settlement-read-rows').wait_for()
        ui.verify(actor+' '+kind+' three rows', await page.locator('[data-testid^="settlement-bill-"]:not([data-testid^="settlement-bill-link-"])').count(), 3)
        ui.verify(actor+' '+kind+' form presence', await page.get_by_test_id('settlement-form').count(), 1 if actor=='owner' else 0)
        ui.verify(actor+' '+kind+' allocation inputs', await page.locator('[data-testid^="settlement-allocate-"]').count(), 3 if actor=='owner' else 0)
        if actor=='owner':
            ui.verify(kind+' detached allocation inputs correctly associated',await page.locator('[data-testid^="settlement-allocate-"]').evaluate_all('(els)=>els.every(e=>e.form && e.form.id===e.getAttribute("form"))'))
        for suffix, route, waitid in [('supplier_retention','/settings/opening-balances?source_id=','opening-review-amount'), ('service-bill-UI-retry192','/bills/','bill-total')]:
            op=h.resume.op(kind,suffix)['response']
            source=(op.get('entry') or op.get('bill'))['id']
            link=page.get_by_test_id('settlement-bill-link-'+source)
            ui.verify(actor+' '+kind+' '+suffix+' href', await link.get_attribute('href'),route+source)
            await link.click(force=True)
            await page.get_by_test_id(waitid).wait_for()
            ui.verify(actor+' '+kind+' '+suffix+' navigated',page.url,h.t.BASE_URL+route+source)
            await page.goto(h.t.BASE_URL+'/payments/'+pid)
            await page.get_by_test_id('settlement-read-rows').wait_for()
    ui.opening_link = readonly_panel
    asyncio.run(ui.main())
    (h.OUT/'ui_checks.json').write_text(__import__('json').dumps(h.CHECKS,indent=2))
    h.immutable()
elif sys.argv[1] == 'panel-ui':
    from playwright.async_api import async_playwright
    async def panels():
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True)
            for actor,phone in [('owner',None),('site_a_viewer','9017532602'),('read_only','9017532604')]:
                c=await h.t.context(browser,h.t.session(phone));page=await c.new_page()
                for kind in h.t.KINDS:
                    pid=h.resume.op(kind,'partial-payment-UI')['response']['payment']['id']
                    await page.goto(h.t.BASE_URL+'/payments/'+pid)
                    await page.get_by_test_id('settlement-read-rows').wait_for()
                    for w,height,label in [(1920,800,'desktop'),(390,844,'mobile')]:
                        await page.set_viewport_size({'width':w,'height':height})
                        await page.get_by_test_id('supplier-settlement-panel').scroll_into_view_if_needed()
                        await h.t.layout(page,'194_scrolled_'+actor+'_'+kind+'_'+label)
                await c.close()
            await browser.close()
    asyncio.run(panels())
    (h.OUT/'scrolled_panel_checks.json').write_text(__import__('json').dumps(h.CHECKS,indent=2))
    h.immutable()
elif sys.argv[1] == 'b-ui':
    from playwright.async_api import async_playwright
    async def b_scope():
        actor=h.t.session('9017532603')
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True)
            c=await h.t.context(browser,actor)
            page=await c.new_page()
            for kind in h.t.KINDS:
                for w,height in [(1920,800),(390,844)]:
                    await page.set_viewport_size({'width':w,'height':height})
                    pid=h.resume.op(kind,'partial-payment-UI')['response']['payment']['id']
                    async with page.expect_response(lambda r:'/api/payments/'+pid in r.url and r.request.method=='GET') as response:
                        await page.goto(h.t.BASE_URL+'/payments/'+pid)
                    r=await response.value
                    assert h.check('B '+kind+' opposing source denied',r.status,403)
                    assert h.check('B '+kind+' allocation form absent',await page.get_by_test_id('settlement-form').count(),0)
                    assert h.check('B '+kind+' source links absent',await page.locator('[data-testid^="settlement-bill-link-"]').count(),0)
            await c.close();await browser.close()
    asyncio.run(b_scope())
    (h.OUT/'b_ui_checks.json').write_text(__import__('json').dumps(h.CHECKS,indent=2))
    h.immutable()
else:
    import test_trade_final193 as native
    native.OUT = h.OUT
    if any('test_trade_ledger_readonly' in arg for arg in sys.argv[2:]):
        import trade_ledger_journey as old
        old.save = lambda: None
        orig = old.request
        def old_get(s, method, *args, **kwargs):
            assert method == 'GET', 'No old replay tests permitted'
            return orig(s,method,*args,**kwargs)
        old.request = old_get
        import test_trade_ledger_readonly as oldtest
        oldtest.ROOT = h.OUT/'oldtrade_readonly'
        oldtest.ROOT.mkdir(exist_ok=True)
        oldtest.EFILE = oldtest.ROOT/'trade_primary_sources.json'
        oldtest.save = lambda: None
        # Read immutable journal at original location; redirect only evidence outputs.
        oldtest.ROOT.joinpath('supplier_ledger_journey.json').symlink_to(h.t.ROOT/'supplier_ledger_journey.json') if not oldtest.ROOT.joinpath('supplier_ledger_journey.json').exists() else None
    result = pytest.main(sys.argv[2:])
    h.immutable()
    sys.exit(result)
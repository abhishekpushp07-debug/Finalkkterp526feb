"""Real GET-only final supplier/trade desktop/mobile, source links, permissions and exports."""
import asyncio
import json
from playwright.async_api import async_playwright
from trade_ui193_resume import t,OUT,op,verify,layouts,R,save

async def source(page,kind,amount):
    bid=op(kind,'service-bill-UI-retry192')['response']['bill']['id']
    await page.goto(t.BASE_URL+'/bills/'+bid);await page.get_by_test_id('bill-total').wait_for()
    verify(kind+' settled original total',await page.get_by_test_id('bill-total').inner_text(),f'₹{amount:.2f}')
    await page.get_by_test_id('bill-settlement-closed').wait_for()
    verify(kind+' settled payable paise',await page.get_by_test_id('bill-position-payable-now').inner_text(),'₹0.00')
    verify(kind+' settled gross paise',await page.get_by_test_id('bill-position-invoice-amount').inner_text(),f'₹{amount:.2f}')
    verify(kind+' settled cash paise',await page.get_by_test_id('bill-position-allocated-amount').inner_text(),f'₹{amount:.2f}')
    verify(kind+' no second Pay control',await page.get_by_test_id('bill-pay-released').count(),0)
    for width,height,variant in [(1920,800,'desktop'),(390,844,'mobile')]:
        await page.set_viewport_size({'width':width,'height':height})
        if width==390:verify(kind+' mobile exact line rate',await page.get_by_test_id('bill-line-0-rate-mobile').inner_text(),f'₹{amount:.2f}')
        else:verify(kind+' desktop exact line rate',f'₹{amount:.2f}' in await page.get_by_test_id('bill-line-desktop-0').inner_text())
        await t.layout(page,'193_'+kind+'_settled_bill_'+variant)
    await page.set_viewport_size({'width':1920,'height':800})
    # Stable SmartPartySelector controls exercised on edit load, never submitted.
    await page.get_by_test_id('edit-bill-btn').click(force=True);await page.get_by_test_id('bill-form-page').wait_for()
    verify(kind+' service edit preserved',await page.get_by_test_id('line-kind-0').inner_text(),'Service / work')
    verify(kind+' service name preserved',await page.get_by_test_id('line-service-0').input_value(),'TEST B1TradeUi '+kind+' service work')
    await page.get_by_test_id('bill-party-clear').click(force=True)
    await page.get_by_test_id('bill-party').click(force=True);await page.wait_for_timeout(200)
    await page.get_by_test_id('bill-party-search').fill('B1TradeUi '+kind)
    await page.get_by_test_id('bill-party-option-'+t.J['parties'][kind]).click(force=True)
    verify(kind+' SmartParty selected IDs','B1TradeUi '+kind in await page.get_by_test_id('bill-party').inner_text())
    await page.get_by_test_id('cancel-bill-button').click(force=True)

async def opening_link(page,kind,actor):
    pid=op(kind,'partial-payment-UI')['response']['payment']['id']
    oid=op(kind,'supplier_retention')['response']['entry']['id']
    await page.goto(t.BASE_URL+'/payments/'+pid);await page.get_by_test_id('settlement-net-due').wait_for()
    # Preserve known cosmetic failures while continuing independent source gates.
    t.check('193 '+actor+' '+kind+' net due exact zero',await page.get_by_test_id('settlement-net-due').inner_text(),'₹0.00')
    verify(actor+' '+kind+' unallocated exact zero',await page.get_by_test_id('settlement-unallocated').inner_text(),'₹0.00')
    verify(actor+' '+kind+' opening separate gross',await page.get_by_test_id('settlement-opening').inner_text(),'₹47.00')
    if actor!='owner':
        control=page.get_by_test_id('settlement-save-button')
        verify(actor+' '+kind+' allocation write forbidden',await control.count()==0 or not await control.is_enabled())
        t.check('193 '+actor+' '+kind+' read rows exposed',await page.get_by_test_id('settlement-bill-'+oid).count(),1)
        await layouts(page,actor+'_'+kind+'_final_panel')
        return
    verify(actor+' '+kind+' opening native route',await page.get_by_test_id('settlement-bill-link-'+oid).get_attribute('href'),'/settings/opening-balances?source_id='+oid)
    await layouts(page,actor+'_'+kind+'_final_panel')
    await page.get_by_test_id('settlement-bill-link-'+oid).click(force=True)
    await page.get_by_test_id('opening-review-date').wait_for()
    verify(actor+' '+kind+' native opening selected','Effective 2026-04-02 · supplier_retention · posted' in await page.get_by_test_id('opening-review-date').inner_text())
    verify(actor+' '+kind+' native opening identity',await page.get_by_test_id('opening-review-name').inner_text(),'B1TradeUi '+kind)
    verify(actor+' '+kind+' native opening amount',await page.get_by_test_id('opening-review-amount').inner_text(),'₹40.00')
    await layouts(page,actor+'_'+kind+'_native_opening')

async def ledger(page,kind,actor):
    pid=t.J['parties'][kind];bid=op(kind,'service-bill-UI-retry192')['response']['bill']['id']
    for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
        await page.set_viewport_size({'width':w,'height':h});await t.ledger_select(page,pid,'B1TradeUi '+kind)
        row='bill:'+bid+':bill';await page.get_by_test_id(('ledger-ref-' if w==1920 else 'ledger-mobile-ref-')+row).wait_for()
        t.check('193 '+actor+' '+kind+' '+v+' ledger exact zero',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),'₹0.00')
        await t.layout(page,'193_'+actor+'_'+kind+'_final_ledger_'+v)
        await page.get_by_test_id(('ledger-ref-' if w==1920 else 'ledger-mobile-ref-')+row).click(force=True)
        await page.get_by_test_id('ledger-detail-open-'+row).wait_for()
        async with page.expect_popup() as pop:await page.get_by_test_id('ledger-detail-open-'+row).click(force=True)
        src=await pop.value;await src.get_by_test_id('bill-total').wait_for()
        verify(actor+' '+kind+' '+v+' source original',src.url,t.BASE_URL+'/bills/'+bid)
        await src.get_by_test_id('bill-settlement-closed').wait_for();await src.close()
        verify(actor+' '+kind+' '+v+' return ledger intact',await page.get_by_test_id('ledger-detail-open-'+row).is_visible())
        await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)
        opening=op(kind,'supplier_retention')['response']['entry']['id']
        openingrow='opening:'+opening+':opening_supplier'
        await page.get_by_test_id(('ledger-ref-' if w==1920 else 'ledger-mobile-ref-')+openingrow).click(force=True)
        async with page.expect_popup() as pop:await page.get_by_test_id('ledger-detail-open-'+openingrow).click(force=True)
        src=await pop.value;await src.get_by_test_id('opening-review-date').wait_for()
        verify(actor+' '+kind+' '+v+' ledger opening permission native','source_id='+opening in src.url)
        verify(actor+' '+kind+' '+v+' ledger opening original date','2026-04-02' in await src.get_by_test_id('opening-review-date').inner_text())
        await src.close();await page.get_by_test_id('ledger-detail-close-'+openingrow).click(force=True)
    await page.set_viewport_size({'width':1920,'height':800})
    for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
        button=page.get_by_test_id('export-'+fmt+'-btn')
        if actor=='owner':
            async with page.expect_download() as download:await button.click(force=True)
            dl=await download.value;await dl.save_as(str(OUT/(actor+'_'+kind+'_actual_UI_export.'+ext)))
            verify(kind+' final actual '+fmt+' download',await dl.failure(),None)
        else:verify(actor+' '+kind+' '+fmt+' export grant respected',await button.count()==0 or not await button.is_enabled())

async def supplier(page,actor):
    j=json.loads((t.ROOT/'supplier_ledger_journey.json').read_text())
    for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
        await page.set_viewport_size({'width':w,'height':h})
        await t.ledger_select(page,j['supplier_id'],'B1LedgerSupplier')
        row='opening:'+j['generic_opening_id']+':opening_0'
        await page.get_by_test_id(('ledger-ref-' if w==1920 else 'ledger-mobile-ref-')+row).wait_for()
        await t.layout(page,'193_'+actor+'_supplier_final_'+v)
        await page.get_by_test_id(('ledger-ref-' if w==1920 else 'ledger-mobile-ref-')+row).click(force=True)
        verify(actor+' supplier '+v+' original opening',await page.get_by_test_id('ledger-detail-'+row+'-original-amount').inner_text(),'₹100.00')
        async with page.expect_popup() as pop:await page.get_by_test_id('ledger-detail-open-'+row).click(force=True)
        src=await pop.value;await src.get_by_test_id('opening-review-amount').wait_for()
        verify(actor+' supplier '+v+' native source identity','source_id='+j['generic_opening_id'] in src.url)
        verify(actor+' supplier '+v+' original source amount',await src.get_by_test_id('opening-review-amount').inner_text(),'₹100.00')
        await src.close();await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)

async def main():
    s=t.session();before=t.bank(s)
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        for actor,phone in [('owner',None),('site_a_viewer','9017532602'),('read_only','9017532604')]:
            c=await t.context(browser,t.session(phone));page=await c.new_page()
            page.on('pageerror',lambda error:R['failed'].append({'pageerror':str(error)}))
            for kind,amount in [('labour_contractor',41.23),('subcontractor',53.47)]:
                try:
                    if actor=='owner':await source(page,kind,amount)
                    await opening_link(page,kind,actor)
                    await ledger(page,kind,actor)
                except Exception as e:R['failed'].append({'branch':'final UI','actor':actor,'kind':kind,'error':str(e)});save();print('FAIL',actor,kind,str(e),flush=True)
            if actor in ['owner','read_only']:
                try:await supplier(page,actor)
                except Exception as e:R['failed'].append({'branch':'supplier UI','actor':actor,'error':str(e)});save();print('FAIL supplier',actor,str(e),flush=True)
            error_text=await page.evaluate("""() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(', '); }""")
            print('Found error message: '+error_text if error_text else 'No error messages found on the page',flush=True)
            await c.close()
        await browser.close()
    verify('final readonly UI no cash',t.bank(s),before);save()
if __name__=='__main__':asyncio.run(main())
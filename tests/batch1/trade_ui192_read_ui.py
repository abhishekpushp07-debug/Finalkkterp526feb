"""Read-only browser ledger/source/export/scope checks after actual192 receipts."""
import asyncio
import json
from playwright.async_api import async_playwright
from trade_ui192_resume import t,OUT,layouts

async def source(page,kind,bid,amount):
    await page.goto(t.BASE_URL+'/bills/'+bid);await page.get_by_test_id('bill-total').wait_for()
    t.check('192 '+kind+' original bill paise',await page.get_by_test_id('bill-total').inner_text(),f'₹{amount:.2f}')
    await page.get_by_test_id('bill-position-payable-now').wait_for()
    t.check('192 '+kind+' source payable paise',await page.get_by_test_id('bill-position-payable-now').inner_text(),f'₹{amount:.2f}')
    await layouts(page,kind+'_bill_original_detail')
    # Edit load is read-only: do not submit or overwrite the newly recorded liability.
    await page.get_by_test_id('edit-bill-btn').click(force=True);await page.get_by_test_id('bill-form-page').wait_for()
    t.check('192 '+kind+' edit preserves service flag',await page.get_by_test_id('line-kind-0').inner_text(),'Service / work')
    t.check('192 '+kind+' edit preserves rate',await page.get_by_test_id('line-rate-0').input_value(),str(amount))
    t.check('192 '+kind+' edit preserves free text',await page.get_by_test_id('line-service-0').input_value(),'TEST B1TradeUi '+kind+' service work')
    await page.get_by_test_id('cancel-bill-button').click(force=True)

async def ledger(page,kind,actor='owner'):
    pid=t.J['parties'][kind]
    bid=t.J['operations'][kind+'-service-bill-UI-retry192']['response']['bill']['id']
    pp=t.J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
    name='B1TradeUi '+kind
    for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
        await page.set_viewport_size({'width':w,'height':h});await t.ledger_select(page,pid,name)
        await page.get_by_test_id('ledger-ref-bill:'+bid+':bill' if w==1920 else 'ledger-mobile-ref-bill:'+bid+':bill').wait_for()
        amount=t.J['operations'][kind+'-service-bill-UI-retry192']['request']['grand_total']
        t.check('192 '+actor+' '+kind+' '+v+' ledger input net',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),f'₹{amount:.2f}')
        await t.layout(page,'192_'+actor+'_'+kind+'_ledger_'+v)
        for typ,sid,waitid in [('bill',bid,'bill-total'),('payment',pp,'payment-amount')]:
            row=f'{typ}:{sid}:{typ}'
            await page.get_by_test_id(('ledger-ref-' if w==1920 else 'ledger-mobile-ref-')+row).click(force=True)
            await page.get_by_test_id('ledger-detail-open-'+row).wait_for()
            async with page.expect_popup() as popup:await page.get_by_test_id('ledger-detail-open-'+row).click(force=True)
            src=await popup.value;await src.set_viewport_size({'width':w,'height':h});await src.get_by_test_id(waitid).wait_for()
            t.check('192 '+actor+' '+kind+' '+v+' '+typ+' exact original',src.url.split('?')[0],t.BASE_URL+'/'+typ+'s/'+sid)
            if typ=='payment':
                t.check('192 '+actor+' '+kind+' '+v+' payment paise',await src.get_by_test_id('payment-amount').inner_text(),'₹20.01')
                t.check('192 '+actor+' '+kind+' '+v+' original bank',await src.get_by_test_id('payment-bank-name').inner_text(),'B1TradeUi Bank')
                await src.get_by_test_id('supplier-settlement-panel').wait_for()
                t.check('192 '+actor+' '+kind+' '+v+' opening allocation exposed',await src.get_by_test_id('settlement-bill-'+t.J['operations'][kind+'-supplier_retention']['response']['entry']['id']).count(),1)
                t.J.setdefault('postfix192',{})[actor+'-'+kind+'-panel']={'unallocated_label':await src.get_by_test_id('settlement-unallocated').inner_text(),'net_due_label':await src.get_by_test_id('settlement-net-due').inner_text(),'invoice_ids':await src.locator('[data-testid^="settlement-bill-"]').evaluate_all('(els)=>els.map(e=>e.dataset.testid)')};t.save()
            else:t.check('192 '+actor+' '+kind+' '+v+' bill source paise',await src.get_by_test_id('bill-total').inner_text(),f'₹{amount:.2f}')
            await t.layout(src,'192_'+actor+'_'+kind+'_'+typ+'_source_'+v);await src.close()
            t.check('192 '+actor+' '+kind+' '+v+' return ledger intact',await page.get_by_test_id('ledger-detail-open-'+row).is_visible())
            await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)
    await page.set_viewport_size({'width':1920,'height':800})
    for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
        button=page.get_by_test_id('export-'+fmt+'-btn')
        if await button.count() and await button.is_enabled():
            async with page.expect_download() as download:await button.click(force=True)
            dl=await download.value;await dl.save_as(str(OUT/(actor+'_'+kind+'_actual_UI_export.'+ext)))
            t.check('192 '+actor+' '+kind+' '+fmt+' actual export',await dl.failure(),None)

async def main():
    s=t.session();before=t.bank(s)
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        for actor,phone in [('owner',None),('site_a_viewer','9017532602'),('read_only','9017532604')]:
            c=await t.context(browser,t.session(phone));page=await c.new_page()
            for kind,amount in [('labour_contractor',41.23),('subcontractor',53.47)]:
                try:
                    if actor=='owner':await source(page,kind,t.J['operations'][kind+'-service-bill-UI-retry192']['response']['bill']['id'],amount)
                    await ledger(page,kind,actor)
                    if actor!='owner':
                        bb=t.OLD['bills'][kind]['B']
                        async with page.expect_response(lambda r:r.url==t.BASE_URL+'/api/bills/'+bb) as resp:await page.goto(t.BASE_URL+'/bills/'+bb)
                        r=await resp.value;t.check('192 '+actor+' '+kind+' B source denied',r.status,403)
                        await page.get_by_test_id('bills-page').wait_for()
                        t.check('192 '+actor+' '+kind+' denied original not displayed',await page.get_by_test_id('bill-total').count(),0)
                except Exception as e:
                    t.J['blockers'].append({'iteration':192,'branch':'readonly UI','actor':actor,'kind':kind,'error':str(e)});t.save();print('FAIL/BLOCKED',actor,kind,e,flush=True)
            error_text=await page.evaluate("""() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(', '); }""")
            print('Found error message: '+error_text if error_text else 'No error messages found on the page',flush=True)
            await c.close()
        await browser.close()
    t.check('192 all read-only UI no cash',t.bank(s),before);t.save()

if __name__=='__main__':asyncio.run(main())
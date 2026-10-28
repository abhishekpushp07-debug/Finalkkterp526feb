"""Resume191 through real browser controls only; append receipts, never replay successes."""
import asyncio
import json
import sys
from pathlib import Path
import trade_ui_journey as t
from dotenv import dotenv_values
from pymongo import MongoClient
from playwright.async_api import async_playwright

OUT=t.ROOT/'trade_ui192';OUT.mkdir(exist_ok=True)
frozen=t.ROOT/'trade_ui191'/'frozen_journey.json'
if not frozen.exists(): frozen.write_bytes(t.FILE.read_bytes())
t.OUT=OUT
env=dotenv_values('/app/backend/.env');DB=MongoClient(env['MONGO_URL'])[env['DB_NAME']]
CID=t.FIX['company']['company_id']

def verify(label, actual, expected=True):
    assert t.check('192 '+label,actual,expected),(label,actual,expected)

async def layouts(page,label):
    for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
        await page.set_viewport_size({'width':w,'height':h});await t.layout(page,'192_'+label+'_'+v)
    await page.set_viewport_size({'width':1920,'height':800})

async def bill(page,s,kind,amount,label):
    key=kind+'-service-bill-UI-retry192'
    if key in t.J['operations']:
        verify(key+' saved receipt',t.J['operations'][key]['status'],200)
        return t.J['operations'][key]['response']['bill']['id']
    verify(kind+' previously rejected bills not persisted',DB.bills.count_documents({'company_id':CID,'party_id':t.J['parties'][kind]}),0)
    before=t.bank(s)
    await page.goto(t.BASE_URL+'/bills/new');await page.get_by_test_id('bill-form-page').wait_for()
    await t.select(page,'bill-type',label)
    await page.get_by_test_id('bill-date').fill('2026-04-10')
    await t.select(page,'bill-site',t.FIX['masters']['F175A']['name'])
    t.check('192 '+kind+' stable bill-party testId present',await page.get_by_test_id('bill-party').count(),1)
    await page.get_by_text('Search '+kind.replace('_',' ')+'...',exact=True).click(force=True)
    await page.get_by_placeholder('Type to search...',exact=True).fill('B1TradeUi '+kind)
    await page.get_by_text('B1TradeUi '+kind,exact=True).click(force=True)
    verify(kind+' defaults service',await page.get_by_test_id('line-kind-0').inner_text(),'Service / work')
    await page.get_by_test_id('line-service-0').fill('TEST B1TradeUi '+kind+' service work')
    await page.get_by_test_id('line-unit-0').fill('job')
    await page.get_by_test_id('line-rate-0').fill(str(amount))
    await page.get_by_test_id('bill-remarks').fill('TEST B1TradeUi '+kind+' service liability only, no material receipt')
    verify(kind+' payable paise',await page.get_by_test_id('bill-initial-payable').inner_text(),f'Initial payable: ₹{amount:.2f}')
    await layouts(page,kind+'_bill_form')
    data=await t.post_ui(page,key,'/api/bills','submit-bill-btn');bid=data['bill']['id']
    verify(kind+' create no cash',t.bank(s),before)
    saved=t.read(s,'/api/bills/'+bid)['bill']
    verify(kind+' service amount',saved['grand_total'],amount)
    verify(kind+' service physical false',saved['line_items'][0]['track_inventory'],False)
    verify(kind+' stock none',DB.stock_transactions.count_documents({'company_id':CID,'source_bill_id':bid}),0)
    await page.goto(t.BASE_URL+'/bills/'+bid);await page.get_by_test_id('bill-total').wait_for()
    verify(kind+' original bill source paise',await page.get_by_test_id('bill-total').inner_text(),f'₹{amount:.2f}')
    await layouts(page,kind+'_bill_source')
    return bid

async def allocate(page,s,kind,pid,bid,amount,key):
    if key in t.J['operations']:
        verify(key+' saved receipt',t.J['operations'][key]['status'],200);return
    await page.goto(t.BASE_URL+'/payments/'+pid);await page.get_by_test_id('payment-bank-name').wait_for()
    verify(kind+' payment original bank',await page.get_by_test_id('payment-bank-name').inner_text(),'B1TradeUi Bank')
    await page.get_by_test_id('settlement-allocate-'+bid).wait_for()
    await page.get_by_test_id('settlement-allocate-'+bid).fill(str(amount))
    await page.get_by_test_id('allocation-reason').fill('TEST192 apply existing payment to native liability')
    await layouts(page,kind+'_allocation_form_'+str(amount))
    path=f'/api/supplier-settlements/payments/{pid}/allocations'
    t.J['operations'][key]={'path':path,'method':'PUT','origin':'actual_UI_form'};t.save()
    before=t.bank(s)
    async with page.expect_response(lambda r:r.request.method=='PUT' and r.url==t.BASE_URL+path) as resp:
        await page.get_by_test_id('settlement-save-button').click(force=True)
    r=await resp.value;data=await r.json()
    t.J['operations'][key].update(request=r.request.post_data_json,status=r.status,response=data);t.save()
    verify(key+' HTTP',r.status,200)
    verify(key+' no extra cash',t.bank(s),before)
    saved=t.read(s,'/api/payments/'+pid)['payment']
    verify(key+' exact allocation',[(a['bill_id'],a['amount']) for a in saved['allocations']],[(bid,amount)])
    await page.reload();await page.get_by_test_id('payment-allocation-remainder').wait_for()
    verify(key+' remaining zero','Remaining: ₹0.00' in await page.get_by_test_id('payment-allocation-remainder').inner_text())
    await layouts(page,kind+'_payment_source_'+str(amount))

async def retention(page,s,kind):
    key=kind+'-supplier_retention-pay-UI-retry192'
    if key in t.J['operations']:
        verify(key+' receipt',t.J['operations'][key]['status'],200);return
    old=t.J['operations'][kind+'-supplier_retention-pay-UI'];verify(kind+' old rejected receipt',old['status'],400)
    verify(kind+' rejects no native payment',DB.payments.count_documents({'company_id':CID,'reference_no':old['request']['reference']}),0)
    oid=t.J['operations'][kind+'-supplier_retention']['response']['entry']['id']
    await page.goto(t.BASE_URL+'/settings/opening-balances?source_id='+oid)
    await page.get_by_test_id('opening-settlement-action').select_option('pay',force=True)
    for field,text in [('date','2026-04-13'),('amount','19.99'),('reference',old['request']['reference']),('reason','TEST192 complete released retention')]:
        await page.get_by_test_id('opening-settlement-'+field).fill(text)
    await page.get_by_test_id('opening-settlement-bank-search').fill('B1TradeUi Bank')
    await page.get_by_test_id('opening-settlement-bank-option-'+t.J['bank_id']).wait_for(state='attached')
    await page.get_by_test_id('opening-settlement-bank-select').select_option(t.J['bank_id'],force=True)
    await layouts(page,kind+'_opening_pay')
    before=t.bank(s)
    await t.post_ui(page,key,f'/api/opening-balances/{oid}/settlements','opening-settlement-submit')
    verify(kind+' retention cash once',round(before-t.bank(s),2),19.99)
    pos=t.read(s,'/api/opening-balances/'+oid+'/position',{'as_of':'2026-04-13'})
    verify(kind+' retention outstanding zero',pos['outstanding_amount'],0)

async def service_pay(page,s,kind,bid,amount):
    key=kind+'-service-payment-UI192'
    if key in t.J['operations']:
        verify(key+' saved receipt',t.J['operations'][key]['status'],200);return
    await page.goto(t.BASE_URL+'/bills/'+bid);await page.get_by_test_id('bill-pay-released').wait_for()
    await page.get_by_test_id('bill-pay-released').click(force=True)
    await page.get_by_test_id('payment-form-page').wait_for()
    await page.get_by_test_id('payment-bank').wait_for()
    codes=[p['code'] for p in t.read(s,'/api/payment-types')['payment_types'] if p['is_active']]
    # Native source Pay autofill must not be replaced by a manually selected valid type.
    await page.get_by_test_id('payment-type').click(force=True);await page.wait_for_timeout(200)
    options=await page.locator('[data-testid^="payment-type-option-"][data-state="checked"]').evaluate_all('(els)=>els.map(e=>e.dataset.testid)')
    await page.keyboard.press('Escape')
    expected='subcontractor_payment' if kind=='subcontractor' else 'labour_payment'
    t.J.setdefault('postfix192',{})[kind+'-pay-autofill']={'legacy_code':expected,'active_codes':codes,'checked_options':options,'date':await page.get_by_test_id('payment-date').input_value()};t.save()
    await t.select(page,'payment-bank',option='payment-bank-option-'+t.J['bank_id'])
    await page.get_by_test_id('payment-reference').fill('TEST B1TradeUi192 '+kind+' service payment')
    await page.get_by_test_id('payment-remarks').fill('TEST192 pay recorded service liability')
    # Date user action obeys source minimum; do not alter source dates or legacy autofill.
    await page.get_by_test_id('payment-date').fill('2026-04-13')
    await layouts(page,kind+'_source_pay_form')
    before=t.bank(s)
    data=await t.post_ui(page,key,'/api/payments','submit-payment-btn',200 if expected in codes else 400)
    if expected not in codes:
        verify(kind+' invalid Pay no cash',t.bank(s),before)
        t.J['blockers'].append({'iteration':192,'branch':'source Pay service bill','kind':kind,'receipt':key,'issue':data,'no_bypass':True});t.save();return
    await allocate(page,s,kind,data['payment']['id'],bid,amount,kind+'-service-allocation-UI192')

async def main(mode):
    s=t.session()
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True);c=await t.context(browser,s);page=await c.new_page()
        try:
            for kind,amount,label in [('labour_contractor',41.23,'Labour Bill'),('subcontractor',53.47,'Subcontractor Bill')]:
                try:
                    if mode=='bills':await bill(page,s,kind,amount,label)
                    elif mode=='retention':
                        pid=t.J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
                        oid=t.J['operations'][kind+'-supplier_retention']['response']['entry']['id']
                        await allocate(page,s,kind,pid,oid,20.01,kind+'-partial-allocation-UI192')
                        await retention(page,s,kind)
                    elif mode=='openingpay':await retention(page,s,kind)
                    elif mode=='pay':
                        bid=t.J['operations'][kind+'-service-bill-UI-retry192']['response']['bill']['id']
                        await service_pay(page,s,kind,bid,amount)
                except Exception as e:
                    t.J['blockers'].append({'iteration':192,'branch':mode,'kind':kind,'error':str(e)});t.save();print('FAIL/BLOCKED',kind,str(e),flush=True)
            print('BANK',t.bank(s),flush=True)
            error_text=await page.evaluate("""() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(', '); }""")
            print('Found error message: '+error_text if error_text else 'No error messages found on the page',flush=True)
        finally:await c.close();await browser.close();t.save()

if __name__=='__main__':asyncio.run(main(sys.argv[1]))
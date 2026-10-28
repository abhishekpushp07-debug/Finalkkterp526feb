"""Final limited real-UI continuation. Never replay recorded or uncertain writes."""
import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import trade_ui_journey as t
from playwright.async_api import async_playwright

OUT=t.ROOT/'trade_ui193'; OUT.mkdir(exist_ok=True); t.OUT=OUT
BASELINE=OUT/'baseline192.json'
if not BASELINE.exists(): BASELINE.write_bytes(t.FILE.read_bytes())
RESULT=OUT/'ui_results.json'
R=json.loads(RESULT.read_text()) if RESULT.exists() else {'passed':[], 'failed':[], 'autofill':{}}
def save(): RESULT.write_text(json.dumps(R,indent=2)); t.save()
def verify(label,actual,expected=True):
    assert t.check('193 '+label,actual,expected),(label,actual,expected)
    R['passed'].append(label);save()
def op(kind,suffix):return t.J['operations'][kind+'-'+suffix]
async def layouts(page,label):
    for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
        await page.set_viewport_size({'width':w,'height':h});await t.layout(page,'193_'+label+'_'+v)
    await page.set_viewport_size({'width':1920,'height':800})

async def allocate(page,s,kind):
    key=kind+'-partial-allocation-UI193'
    pid=op(kind,'partial-payment-UI')['response']['payment']['id']
    oid=op(kind,'supplier_retention')['response']['entry']['id']
    if key in t.J['operations']:
        verify(key+' recorded',t.J['operations'][key].get('status'),200);return
    original=t.read(s,'/api/payments/'+pid)['payment']
    verify(kind+' original allocation empty',original['allocations'],[])
    verify(kind+' original cash date',original['payment_date'],'2026-04-12')
    before=t.bank(s)
    await page.goto(t.BASE_URL+'/payments/'+pid)
    await page.get_by_test_id('payment-bank-name').wait_for()
    verify(kind+' original bank',await page.get_by_test_id('payment-bank-name').inner_text(),'B1TradeUi Bank')
    await page.get_by_test_id('settlement-allocate-'+oid).wait_for()
    verify(kind+' native opening href',await page.get_by_test_id('settlement-bill-link-'+oid).get_attribute('href'),'/settings/opening-balances?source_id='+oid)
    await page.get_by_test_id('settlement-allocate-'+oid).fill('20.01')
    await page.get_by_test_id('allocation-reason').fill('TEST193 apply existing Apr12 cash to released native opening; no new cash')
    await layouts(page,kind+'_existing_allocation_form')
    path=f'/api/supplier-settlements/payments/{pid}/allocations'
    t.J['operations'][key]={'method':'PUT','path':path,'origin':'actual_UI_form','started_at':datetime.now(timezone.utc).isoformat()};t.save()
    async with page.expect_response(lambda r:r.request.method=='PUT' and r.url==t.BASE_URL+path,timeout=20000) as response:
        await page.get_by_test_id('settlement-save-button').click(force=True)
    resp=await response.value;data=await resp.json()
    t.J['operations'][key].update(request=resp.request.post_data_json,status=resp.status,response=data);t.save()
    verify(key+' HTTP',resp.status,200)
    verify(key+' no cash',t.bank(s),before)
    saved=t.read(s,'/api/payments/'+pid)['payment']
    verify(key+' persisted allocation',[(a['bill_id'],a['amount'],a['allocation_date']) for a in saved['allocations']],[(oid,20.01,'2026-04-12')])
    await page.reload();await page.get_by_test_id('payment-allocation-remainder').wait_for()
    verify(key+' zero remainder','Remaining: ₹0.00' in await page.get_by_test_id('payment-allocation-remainder').inner_text())
    await layouts(page,kind+'_allocated_source')

async def pay(page,s,kind,amount):
    key=kind+'-service-payment-UI193'
    bid=op(kind,'service-bill-UI-retry192')['response']['bill']['id']
    verify(kind+' prior attempt confirmed400',op(kind,'service-payment-UI192')['status'],400)
    if key in t.J['operations']:
        verify(key+' recorded',t.J['operations'][key].get('status'),200);return
    before=t.bank(s)
    await page.goto(t.BASE_URL+'/bills/'+bid);await page.get_by_test_id('bill-total').wait_for()
    verify(kind+' source exact paise',await page.get_by_test_id('bill-total').inner_text(),f'₹{amount:.2f}')
    await page.get_by_test_id('bill-pay-released').click(force=True)
    await page.get_by_test_id('payment-form-page').wait_for()
    await page.get_by_test_id('payment-type').wait_for()
    await page.wait_for_timeout(600)
    codes=[x['code'] for x in t.read(s,'/api/payment-types')['payment_types'] if x.get('is_active') is True]
    await page.get_by_test_id('payment-type').click(force=True);await page.wait_for_timeout(200)
    selected=await page.locator('[data-testid^="payment-type-option-"][data-state="checked"]').evaluate_all('(els)=>els.map(e=>e.dataset.testid.replace("payment-type-option-",""))')
    await page.keyboard.press('Escape')
    R['autofill'][kind]={'active_codes':codes,'selected':selected,'bill_id':bid};save()
    verify(kind+' automatic active default',selected,['supplier'])
    verify(kind+' selected active',selected[0] in codes)
    verify(kind+' automatic exact amount',await page.get_by_test_id('payment-amount').input_value(),str(amount))
    await t.select(page,'payment-bank',option='payment-bank-option-'+t.J['bank_id'])
    await page.get_by_test_id('payment-date').fill('2026-04-15')
    await page.get_by_test_id('payment-reference').fill('TEST B1TradeUi193 '+kind+' service payment')
    await page.get_by_test_id('payment-remarks').fill('TEST193 settle existing Apr10 service source; native active autofill')
    await layouts(page,kind+'_native_service_pay_form')
    data=await t.post_ui(page,key,'/api/payments','submit-payment-btn')
    pid=data['payment']['id']
    verify(kind+' cash exactly once',round(before-t.bank(s),2),amount)
    saved=t.read(s,'/api/payments/'+pid)['payment']
    verify(kind+' source allocation persisted',[(a['bill_id'],a['amount'],a['allocation_date']) for a in saved['allocations']],[(bid,amount,'2026-04-15')])
    verify(kind+' source fields',(saved['party_id'],saved['site_id'],saved['bank_account_id'],saved['payment_type']),(t.J['parties'][kind],t.A,t.J['bank_id'],'supplier'))
    await page.goto(t.BASE_URL+'/payments/'+pid);await page.get_by_test_id('payment-bank-name').wait_for()
    await layouts(page,kind+'_final_service_payment')

async def main(mode):
    s=t.session()
    health=t.read(s,'/api/health');verify('health response',isinstance(health,dict))
    baseline=json.loads(BASELINE.read_text())
    for key,value in baseline['operations'].items():verify('preserved operation '+key,t.J['operations'][key],value)
    verify('old bank1140',t.bank(s,t.OLD['bank_id']),1140)
    verify('supplier journal SHA',hashlib.sha256((t.ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest(),t.J['preserved_supplier_sha'])
    if mode=='preflight':verify('starting bank406',t.bank(s),406)
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True);context=await t.context(browser,s);page=await context.new_page()
        try:
            for kind,amount in [('labour_contractor',41.23),('subcontractor',53.47)]:
                try:
                    if mode=='allocate':await allocate(page,s,kind)
                    elif mode=='pay':await pay(page,s,kind,amount)
                    else:
                        await page.goto(t.BASE_URL+'/payments/'+op(kind,'partial-payment-UI')['response']['payment']['id'])
                        await page.get_by_test_id('payment-bank-name').wait_for();await layouts(page,kind+'_preflight')
                except Exception as e:
                    R['failed'].append({'mode':mode,'kind':kind,'error':str(e)});save();print('FAIL',kind,str(e),flush=True)
            error_text=await page.evaluate("""() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(', '); }""")
            print('Found error message: '+error_text if error_text else 'No error messages found on the page',flush=True)
            print('CURRENT BANK',t.bank(s),flush=True)
        finally:await context.close();await browser.close();save()
if __name__=='__main__':asyncio.run(main(sys.argv[1]))
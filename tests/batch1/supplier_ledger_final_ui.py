"""Supplement existing supplier UI checks: real GET receipts, navigation, mobile details.
The malformed-HTML transport probe is explicitly SIMULATED; no business APIs mocked.
"""
import asyncio
import json
import re
from decimal import Decimal
from pathlib import Path
from playwright.async_api import async_playwright
from supplier_ledger_fix_ui import BASE_URL, ROOT, J, PID, RP, M, preset, select, check, RESULTS, login_session

RECEIPTS = []
TASKS = []

async def receipt(response):
    if '/api/' not in response.url or not any(x in response.url for x in ('/ledgers/','/bills/','/payments/','/opening-balances')):
        return
    item = {'url':response.url,'method':response.request.method,'status':response.status,'transport':'REAL'}
    try:
        item['response'] = await response.json()
    except Exception:
        item['content_type'] = response.headers.get('content-type')
        if 'SIMULATED invalid source response' in await response.text():
            item['transport'] = 'SIMULATED malformed HTML; not a native response'
    RECEIPTS.append(item)

async def detail(page,row,amount,mobile=False,navigate=False):
    control=page.get_by_test_id('ledger-'+('mobile-' if mobile else '')+'ref-'+row)
    await control.scroll_into_view_if_needed()
    # Normal click verifies no overlay obstruction (do not force past the old bug).
    await control.click()
    await page.get_by_test_id('ledger-detail-'+row+'-original-amount').wait_for(timeout=10000)
    check(('mobile ' if mobile else 'desktop ')+'source '+row,await page.get_by_test_id('ledger-detail-'+row+'-original-amount').inner_text(),amount)
    check('no unconditional viewers '+row,await page.get_by_test_id('close-viewer').count(),0)
    check('single eligible detail '+row,await page.locator('[data-testid^="ledger-detail-source-"]').count(),1)
    link=page.get_by_test_id('ledger-detail-open-'+row)
    check('native original source link '+row,await link.count(),1)
    if navigate:
        async with page.expect_popup() as popup:
            await link.click()
        source=await popup.value
        await source.wait_for_load_state('domcontentloaded')
        kind=row.split(':')[0]; sourceid=row.split(':')[1]
        check('source route preserves ID '+row,sourceid in source.url)
        target={'bill':'bill-total','payment':'payment-amount','opening':'opening-review-amount'}[kind]
        await source.get_by_test_id(target).wait_for(timeout=15000)
        actual=await source.get_by_test_id(target).inner_text()
        numeric=lambda value: Decimal(re.sub(r'[^0-9.\-]','',value))
        check('native page amount '+row,str(numeric(actual).quantize(Decimal('.01'))),str(numeric(amount).quantize(Decimal('.01'))))
        if kind in ('bill','payment'):
            await source.get_by_test_id('back-btn').click()
            await source.wait_for_url('**/'+('bills' if kind=='bill' else 'payments'))
            check('source back navigation '+kind,source.url.endswith('/'+('bills' if kind=='bill' else 'payments')))
        await source.close()
    await page.get_by_test_id('ledger-detail-close-'+row).click()

async def run(browser,readonly=False):
    phone='9017532604' if readonly else '9017532522'
    s=login_session('FU1750',phone)
    context=await browser.new_context(viewport={'width':390,'height':844} if readonly else {'width':1920,'height':800})
    await context.add_init_script('localStorage.setItem("token",'+json.dumps(s.headers['Authorization'].removeprefix('Bearer '))+')')
    context.on('response',lambda r:TASKS.append(asyncio.create_task(receipt(r))))
    page=await context.new_page()
    page.on('pageerror',lambda e:check('pageerror',str(e),None))
    try:
        await page.goto(BASE_URL+'/ledgers'); await page.get_by_test_id('ledgers-page').wait_for()
        await preset(page,'all'); await select(page)
        check('initial no attachment overlay',await page.get_by_test_id('close-viewer').count(),0)
        if readonly:
            me=s.get(BASE_URL+'/api/auth/me',timeout=120).json()['user']
            check('actual readonly bill and ledger grants',all(p in me['permission_keys'] for p in ('finance.bill.view','operations.ledgers.view')))
            # Controls may be present but disabled; enforce contract without assuming hidden DOM.
            export=page.get_by_test_id('export-excel-btn')
            check('readonly export forbidden control',await export.count()==0 or not await export.is_enabled())
            await detail(page,'bill:'+J['bill_a']+':bill','₹200.00',mobile=True,navigate=True)
        else:
            await detail(page,'opening:'+J['generic_opening_id']+':opening_0','₹100.00',navigate=True)
            await detail(page,'bill:'+J['bill_a']+':bill','₹200.00',navigate=True)
            pay=J['operations']['billA-pay100-native-type']['response']['payment']['id']
            await detail(page,'payment:'+pay+':payment','₹100.00',navigate=True)
            await select(page,RP,'B1LedgerSupplierRetention')
            await detail(page,'opening:'+J['retention_opening_id']+':opening_supplier','₹100.00',navigate=True)
            await select(page)
            row='bill:'+J['bill_a']+':bill'
            async def invalid(route):
                await route.fulfill(status=200,content_type='text/html',body='<html>SIMULATED invalid source response</html>')
            await page.route('**/api/bills/'+J['bill_a'],invalid)
            await page.get_by_test_id('ledger-ref-'+row).click()
            await page.get_by_test_id('ledger-detail-error-'+row).wait_for()
            check('SIMULATED nonJSON shows source error',await page.get_by_test_id('ledger-detail-error-'+row).inner_text(),'Source details unavailable')
            check('SIMULATED invalid source has no fake zero',await page.get_by_test_id('ledger-detail-'+row+'-original-amount').count(),0)
            await page.get_by_test_id('ledger-detail-close-'+row).click()
            await page.unroute_all(behavior='wait')
            await page.set_viewport_size({'width':390,'height':844})
            await page.get_by_test_id('ledger-mobile-entries').wait_for()
            for row,amount in [('opening:'+J['generic_opening_id']+':opening_0','₹100.00'),('bill:'+J['bill_a']+':bill','₹200.00'),('payment:'+pay+':payment','₹100.00')]:
                await detail(page,row,amount,mobile=True)
        error_text=await page.evaluate('''() => {const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el=>el.textContent).join(', ');}''')
        check(('readonly' if readonly else 'owner')+' no remaining errors',error_text,'')
    except Exception as e:
        check(('readonly' if readonly else 'owner')+' supplemental exception',str(e),None)
    await asyncio.gather(*TASKS,return_exceptions=True)
    await context.close()

async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        await run(browser)
        await run(browser,True)
        await browser.close()
    (ROOT/'ui_supplemental_assertions.json').write_text(json.dumps(RESULTS,indent=2))
    (ROOT/'ui_api_receipts.json').write_text(json.dumps(RECEIPTS,indent=2))
    print('Supplement UI result',sum(r['pass'] for r in RESULTS),'/',len(RESULTS),flush=True)

if __name__=='__main__':
    asyncio.run(main())
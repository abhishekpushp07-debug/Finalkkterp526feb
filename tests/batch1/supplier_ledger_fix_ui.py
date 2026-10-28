"""Actual supplier fix UI verification; no financial writes, no auth/grant changes.
Race probes delay REAL responses only (no MOCKED financial payload).
"""
import asyncio
import json
import re
import sys
import os
from pathlib import Path
from playwright.async_api import async_playwright
sys.path.insert(0,'/app/backend/tests')
from auth_session_helper import BASE_URL,login_session

ROOT=Path(os.environ.get('SUPPLIER_VERIFY_ROOT','/app/test_reports/batch1/fix_verification'))
ROOT.mkdir(parents=True,exist_ok=True)
J=json.loads(Path('/app/test_reports/batch1/supplier_ledger_journey.json').read_text())
M=json.loads(Path('/app/test_reports/full175/manifest.json').read_text())['masters']
PID=J['supplier_id']; RP=J['retention_supplier_id']; A=M['F175A']['id']; B=M['F175B']['id']
RESULTS=[]

def check(label,actual,expected=True):
    row={'label':label,'actual':actual,'expected':expected,'pass':actual==expected}
    RESULTS.append(row); print(('PASS ' if row['pass'] else 'FAIL ')+label+': '+str(actual),flush=True)

async def select(page,pid=PID,query='B1LedgerSupplier'):
    await page.get_by_test_id('ledger-party-select-trigger').click(force=True)
    await page.get_by_test_id('ledger-party-select-search').fill(query)
    await page.get_by_test_id('ledger-party-select-option-'+pid).click(force=True)
    await page.get_by_test_id('ledger-party-name').wait_for()

async def preset(page,key):
    await page.get_by_test_id('ledger-date-btn').click(force=True)
    await page.wait_for_timeout(200)
    await page.get_by_test_id('ledger-date-preset-'+key).click(force=True)

async def custom(page,frm,to):
    await preset(page,'custom')
    await page.get_by_test_id('ledger-date-from').click(force=True)
    check('custom mouse focus remains mounted',await page.get_by_test_id('ledger-date-from').count(),1)
    await page.get_by_test_id('ledger-date-from').fill(frm)
    await page.get_by_test_id('ledger-date-to').fill(to)
    await page.get_by_test_id('ledgers-title').click(force=True)

async def apply(page):
    async with page.expect_response(lambda r:'/api/ledgers/'+PID+'?' in r.url and '/export/' not in r.url):
        await page.get_by_test_id('ledger-apply-btn').click(force=True)
    await page.get_by_test_id('ledger-party-name').wait_for()

async def site(page,name):
    await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
    await page.wait_for_timeout(200)
    await page.get_by_role('button',name='All Sites',exact=True).last.click(force=True)
    await page.get_by_role('button',name=name,exact=True).click(force=True)
    await page.get_by_role('button',name='Done',exact=True).click(force=True)

async def layout(page,prefix):
    await page.mouse.move(2,2)
    await page.wait_for_timeout(350)
    rect=await page.get_by_test_id('ledgers-page').bounding_box()
    width=page.viewport_size['width']
    check(prefix+' wrapper bounds',rect['x']>=0 and rect['x']+rect['width']<=width)
    overflow=await page.evaluate('''() => Array.from(document.querySelectorAll('[data-testid]')).filter(e=>{const r=e.getBoundingClientRect(); return r.width && r.height && (r.x < -1 || r.right > innerWidth+1) && !e.closest('[role="tooltip"]')}).map(e=>({id:e.dataset.testid,x:e.getBoundingClientRect().x,right:e.getBoundingClientRect().right}))''')
    check(prefix+' visible test-id overflow',overflow,[])
    duplicates=await page.evaluate('''() => {const ids=Array.from(document.querySelectorAll('[data-testid]')).filter(e=>e.getBoundingClientRect().width&&e.getBoundingClientRect().height).map(e=>e.dataset.testid); return [...new Set(ids.filter((id,i)=>ids.indexOf(id)!==i))];}''')
    check(prefix+' duplicate eligible testids',duplicates,[])
    check(prefix+' balance proof visible',await page.get_by_test_id('ledger-balance-proof').is_visible())
    await page.get_by_test_id('ledger-balance-proof').scroll_into_view_if_needed()
    await page.mouse.move(2,2)
    await page.screenshot(path=str(ROOT/(prefix+'.jpeg')),quality=40,full_page=False)

async def owner_flow(browser):
    s=login_session('FU1750','9017532522')
    context=await browser.new_context(viewport={'width':1920,'height':800})
    await context.add_init_script('localStorage.setItem("token",'+json.dumps(s.headers['Authorization'].removeprefix('Bearer '))+')')
    page=await context.new_page()
    page.on('pageerror',lambda exc:check('browser pageerror',str(exc),None))
    try:
        await page.goto(BASE_URL+'/ledgers')
        await page.get_by_test_id('ledgers-page').wait_for()
        for key,label in [('this_month','This Month'),('last_30d','Last 30 Days'),('last_2y','Last 2 Years'),('this_fy','This FY'),('all','All Time')]:
            await preset(page,key)
            check('mouse date preset '+key,(await page.get_by_test_id('ledger-date-btn').inner_text()).strip(),label)
        await select(page)
        check('supplier netzero labelled account only','Net balance zero' in await page.get_by_test_id('ledgers-page').inner_text())
        check('cash summary separate',re.sub(r'\s+',' ',await page.get_by_test_id('ledger-cash-paid').inner_text()).strip(),'NET CASH PAID ₹340.00 Payments minus refunds')
        bill='bill:'+J['bill_a']+':bill'
        withheld='bill:'+J['bill_a']+':withholding'
        opening='opening:'+J['generic_opening_id']+':opening_0'
        payment='payment:'+J['operations']['billA-pay100-native-type']['response']['payment']['id']+':payment'
        reversal='payment:'+J['operations']['reverse80']['response']['reversal']['id']+':payment_reversal'
        for row,amount in [(opening,'₹100.00'),(bill,'₹200.00'),(withheld,'₹200.00'),(payment,'₹100.00')]:
            await page.mouse.move(2,2)
            if await page.get_by_test_id('close-viewer').count():
                await page.get_by_test_id('close-viewer').click(force=True)
            control=page.get_by_test_id('ledger-ref-'+row)
            await control.scroll_into_view_if_needed()
            print('Source click bounds',row,await control.bounding_box(),flush=True)
            await control.click()
            try:
                await page.get_by_test_id('ledger-detail-'+row).wait_for(timeout=5000)
            except Exception:
                check('source click failed '+row,False)
                print('Source failed DOM',row,await page.locator('[data-testid^="ledger-detail-"]').evaluate_all('(els)=>els.map(e=>({id:e.dataset.testid,text:e.innerText}))'),flush=True)
                if await page.get_by_test_id('close-viewer').count():
                    await page.get_by_test_id('close-viewer').click(force=True)
                continue
            try:
                await page.get_by_test_id('ledger-detail-'+row+'-original-amount').wait_for(timeout=8000)
            except Exception:
                check('source detail unavailable '+row,await page.get_by_test_id('ledger-detail-'+row).inner_text(),'Loaded original source')
                await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)
                continue
            check('source '+row+' original amount',await page.get_by_test_id('ledger-detail-'+row+'-original-amount').inner_text(),amount)
            source=await page.get_by_test_id('ledger-detail-source-'+row).inner_text()
            check('source ID preserved '+row,row.split(':')[1] in source)
            check('single row expansion '+row,await page.locator('[data-testid^="ledger-detail-source-"]').count(),1)
            if row in (bill,withheld):
                check('bill retention breakdown '+row,await page.get_by_test_id('ledger-detail-'+row+'-retention').inner_text(),'₹20.00')
                check('bill withholding breakdown '+row,await page.get_by_test_id('ledger-detail-'+row+'-withholding').inner_text(),'₹10.00')
            await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)
        check('withholding explicitly noncash','noncash' in await page.get_by_test_id('ledger-type-'+withheld).inner_text())
        check('refund debit positive visible',await page.get_by_test_id('ledger-debit-'+reversal).inner_text(),'₹80.00')
        # Draft filters MUST NOT alter successful displayed export state.
        await preset(page,'this_fy')
        for fmt in ('excel','pdf'):
            await page.wait_for_function("format => !document.querySelector(`[data-testid=\"export-${format}-btn\"]`).disabled", arg=fmt)
            async with page.expect_response(lambda r:'/export/'+fmt in r.url) as response:
                await page.get_by_test_id('export-'+fmt+'-btn').click(force=True)
            r=await response.value
            check('unapplied date export '+fmt,r.status==200 and 'from_date=' not in r.url and 'to_date=' not in r.url)
        await custom(page,'2026-01-01','2026-02-02')
        await site(page,'Full175 Site A'); await apply(page)
        advance='payment:'+J['operations']['advance30-native-type']['response']['payment']['id']+':payment'
        check('negative line balance Cr',await page.get_by_test_id('ledger-balance-'+advance).inner_text(),'₹30.00 Cr')
        check('negative closing visible','Cr' in await page.get_by_test_id('closing-balance').inner_text())
        await custom(page,'2026-01-01','2026-01-29'); await apply(page)
        check('applied A closing70',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),'₹70.00')
        await site(page,'Full175 Site B')
        async with page.expect_response(lambda r:'/export/excel' in r.url) as response:
            await page.get_by_test_id('export-excel-btn').click(force=True)
        r=await response.value
        check('unapplied site exports old applied A','site_ids='+A in r.url and B not in r.url)
        # Repeat actual A->B response race; no fabricated money.
        await site(page,'Full175 Site A')
        started=asyncio.Event()
        async def delay(route):
            response=await route.fetch(); started.set(); await asyncio.sleep(2)
            await route.fulfill(response=response)
        await page.route('**/api/ledgers/'+PID+'?*site_ids='+A+'*',delay)
        await page.get_by_test_id('ledger-apply-btn').click(force=True)
        await asyncio.wait_for(started.wait(),15)
        await site(page,'Full175 Site B'); await apply(page)
        await page.wait_for_timeout(2400)
        check('latest actual site response wins',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),'₹50.00')
        check('latest site no A rows','Full175 Site A' not in await page.get_by_test_id('ledger-entries-table').inner_text())
        await page.unroute_all(behavior='wait')
        # Two rapid party requests: delayed old supplier cannot overwrite specialised supplier.
        started.clear()
        await page.route('**/api/ledgers/'+PID+'?*',delay)
        await page.get_by_test_id('ledger-apply-btn').click(force=True)
        await asyncio.wait_for(started.wait(),15)
        await select(page,RP,'B1LedgerSupplierRetention')
        await page.wait_for_timeout(2400)
        check('latest party response wins',await page.get_by_test_id('ledger-party-name').inner_text(),'B1LedgerSupplierRetention')
        await page.unroute_all(behavior='wait')
        # Actual original supplier proof and clean desktop screenshot.
        await page.get_by_test_id('ledger-reset-btn').click(force=True)
        await preset(page,'all')
        await select(page,M['supplier']['id'],M['supplier']['name'])
        check('actual existing supplier120',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),'₹120.00')
        await layout(page,'actual_supplier_desktop')
        # Fresh mobile page, not simply a resized desktop DOM.
        mobile=await context.new_page()
        await mobile.set_viewport_size({'width':390,'height':844})
        await mobile.goto(BASE_URL+'/ledgers'); await mobile.get_by_test_id('ledgers-page').wait_for()
        await preset(mobile,'all'); await select(mobile,M['supplier']['id'],M['supplier']['name'])
        await layout(mobile,'actual_supplier_mobile')
        check('mobile source cards rendered',await mobile.get_by_test_id('ledger-mobile-entries').is_visible())
        await mobile.close()
        error_text=await page.evaluate('''() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el=>el.textContent).join(', '); }''')
        check('no owner error messages',error_text,'')
    except Exception as e:
        check('owner runner exception',str(e),None)
        print('Failure DOM',await page.locator('[data-testid^="ledger-detail-"]').evaluate_all('(els)=>els.map(e=>({id:e.dataset.testid,text:e.innerText}))'),flush=True)
        await page.mouse.move(2,2)
        await page.screenshot(path=str(ROOT/'owner_failure.jpeg'),quality=40,full_page=False)
    await context.close()

async def readonly_flow(browser):
    s=login_session('FU1750','9017532604')
    me=s.get(BASE_URL+'/api/auth/me',timeout=120).json()['user']
    context=await browser.new_context(viewport={'width':390,'height':844})
    await context.add_init_script('localStorage.setItem("token",'+json.dumps(s.headers['Authorization'].removeprefix('Bearer '))+')')
    page=await context.new_page()
    try:
        await page.goto(BASE_URL+'/ledgers'); await page.get_by_test_id('ledgers-page').wait_for()
        await preset(page,'all'); await select(page)
        check('readonly ledger readable',await page.get_by_test_id('ledger-party-name').inner_text(),'B1LedgerSupplier')
        allowed='finance.bill.view' in me.get('permission_keys',[]) or 'bill_view' in me.get('permissions',[])
        bill='bill:'+J['bill_a']+':bill'
        control=page.get_by_test_id('ledger-mobile-ref-'+bill)
        check('readonly bill detail control matches actual grants',await control.count()>0,allowed)
        if not allowed:
            check('readonly no bill details',await page.locator('[data-testid^="ledger-detail-source-"]').count(),0)
        await page.mouse.move(2,2)
        await page.screenshot(path=str(ROOT/'readonly_mobile.jpeg'),quality=40,full_page=False)
    except Exception as e:
        check('readonly runner exception',str(e),None)
    await context.close()

async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        await owner_flow(browser)
        await readonly_flow(browser)
        await browser.close()
    (ROOT/'ui_current_assertions.json').write_text(json.dumps(RESULTS,indent=2))
    print('UI result',sum(r['pass'] for r in RESULTS),'/',len(RESULTS),flush=True)

if __name__=='__main__':
    asyncio.run(main())
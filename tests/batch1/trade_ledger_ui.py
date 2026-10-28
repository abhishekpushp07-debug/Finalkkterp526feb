"""Read-only native /ledgers contractor browser journey; real source navigation, no writes."""
import asyncio
import json
import re
import os
from pathlib import Path
from playwright.async_api import async_playwright
from trade_ledger_journey import BASE_URL, login_session, FIX, ROOT, J, A, B

OUT=Path(os.environ.get('TRADE_UI_ROOT',str(ROOT/'trade_ui')))
OUT.mkdir(exist_ok=True)
RESULTS=[]
RECEIPTS=[]
TASKS=[]

def check(label,actual,expected=True):
    RESULTS.append({'label':label,'actual':actual,'expected':expected,'pass':actual==expected})
    print(('PASS ' if actual==expected else 'FAIL ')+label+': '+str(actual),flush=True)

async def receipt(r):
    if '/api/' not in r.url or not any(x in r.url for x in ['/ledgers/','/bills/','/payments/','/opening-balances/']):return
    record={'url':r.url,'status':r.status,'method':r.request.method}
    try:record['response']=await r.json()
    except Exception:record['content_type']=r.headers.get('content-type')
    RECEIPTS.append(record)

async def layout(page,label):
    await page.mouse.move(2,2)
    await page.wait_for_timeout(200)
    over=await page.evaluate('''() => Array.from(document.querySelectorAll('[data-testid]')).filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&(r.x<-1||r.right>innerWidth+1)&&!e.closest('[role="tooltip"]')}).map(e=>({id:e.dataset.testid,x:e.getBoundingClientRect().x,right:e.getBoundingClientRect().right}))''')
    check(label+' testid overflow',over,[])
    check(label+' document overflow',await page.evaluate('document.documentElement.scrollWidth <= innerWidth'),True)
    await page.screenshot(path=str(OUT/(label+'.jpeg')),quality=40,full_page=False)

async def preset(page,key):
    await page.get_by_test_id('ledger-date-btn').click(force=True)
    await page.wait_for_timeout(200)
    await page.get_by_test_id('ledger-date-preset-'+key).click(force=True)

async def select(page,kind):
    pid=J['parties'][kind]
    await page.get_by_test_id('ledger-party-select-trigger').click(force=True)
    await page.get_by_test_id('ledger-party-select-search').fill('B1TradeJourney '+kind)
    await page.get_by_test_id('ledger-party-select-option-'+pid).click(force=True)
    await page.get_by_test_id('ledger-party-name').wait_for(timeout=15000)
    check(kind+' selected name',await page.get_by_test_id('ledger-party-name').inner_text(),'B1TradeJourney '+kind)

async def details(page,kind,row,amount,mobile=False,navigate=False):
    prefix='ledger-mobile-ref-' if mobile else 'ledger-ref-'
    control=page.get_by_test_id(prefix+row)
    await control.scroll_into_view_if_needed()
    await control.click()
    await page.get_by_test_id('ledger-detail-'+row+'-original-amount').wait_for(timeout=10000)
    check(kind+' '+('mobile ' if mobile else 'desktop ')+'original amount '+row,await page.get_by_test_id('ledger-detail-'+row+'-original-amount').inner_text(),amount)
    check(kind+' single inline details',await page.locator('[data-testid^="ledger-detail-source-"]').count(),1)
    check(kind+' source ID '+row,row.split(':')[1] in await page.get_by_test_id('ledger-detail-source-'+row).inner_text())
    if navigate:
        link=page.get_by_test_id('ledger-detail-open-'+row)
        async with page.expect_popup() as popup:await link.click()
        source=await popup.value
        await source.wait_for_load_state('domcontentloaded')
        typ=row.split(':')[0]
        target={'opening':'opening-review-amount','bill':'bill-total','payment':'payment-amount'}[typ]
        await source.get_by_test_id(target).wait_for(timeout=15000)
        check(kind+' original route ID '+row,row.split(':')[1] in source.url)
        numeric=lambda t:float(re.sub(r'[^0-9.\-]','',t))
        check(kind+' native page value '+row,numeric(await source.get_by_test_id(target).inner_text()),numeric(amount))
        await source.close()
    await page.get_by_test_id('ledger-detail-close-'+row).click()

async def run(browser):
    s=login_session(FIX['company']['company_code'],FIX['company']['owner_phone'])
    context=await browser.new_context(viewport={'width':1920,'height':800},accept_downloads=True)
    await context.add_init_script('localStorage.setItem("token",'+json.dumps(s.headers['Authorization'].removeprefix('Bearer '))+')')
    context.on('response',lambda r:TASKS.append(asyncio.create_task(receipt(r))))
    page=await context.new_page()
    page.on('pageerror',lambda e:check('page error',str(e),None))
    try:
        await page.goto(BASE_URL+'/ledgers')
        await page.get_by_test_id('ledgers-page').wait_for(timeout=15000)
        await preset(page,'all')
        await page.get_by_test_id('ledger-advanced-toggle').click(force=True)
        options=await page.get_by_test_id('ledger-party-type').locator('option').evaluate_all('(els)=>els.map(e=>({value:e.value,text:e.textContent}))')
        check('direct labour unavailable in native picker','labour' not in [x['value'] for x in options])
        for kind in ['labour_contractor','subcontractor']:
            try:
                await page.set_viewport_size({'width':1920,'height':800})
                await page.get_by_test_id('ledger-party-type').select_option(kind)
                await select(page,kind)
                check(kind+' zero net labelled','Net balance zero' in await page.get_by_test_id('ledgers-page').inner_text())
                await layout(page,kind+'_desktop')
                oid=J['operations'][kind+'-opening']['response']['entry']['id']
                bill=J['bills'][kind]['A']
                pay=J['operations'][kind+'-partial']['response']['payment']['id']
                reversal=J['operations'][kind+'-refund']['response']['reversal']['id']
                op,gross,held=(70,230,20) if kind=='labour_contractor' else (90,310,30)
                rows=[('opening:'+oid+':opening_0',f'₹{op:.2f}'),('bill:'+bill+':bill',f'₹{gross:.2f}'),('payment:'+pay+':payment','₹50.00'),('payment:'+reversal+':payment_reversal',f'-₹{held:.2f}')]
                for row,amount in rows:
                    await details(page,kind,row,amount,navigate=True)
                for fmt,btn in [('excel','export-excel-btn'),('pdf','export-pdf-btn')]:
                    async with page.expect_download() as download:await page.get_by_test_id(btn).click(force=True)
                    dl=await download.value
                    await dl.save_as(str(OUT/(kind+'_download.'+('xlsx' if fmt=='excel' else 'pdf'))))
                    check(kind+' '+fmt+' real download',await dl.failure(),None)
                await page.set_viewport_size({'width':390,'height':844})
                await page.get_by_test_id('ledger-mobile-entries').wait_for()
                await layout(page,kind+'_mobile')
                for row,amount in rows[:3]:await details(page,kind,row,amount,mobile=True,navigate=True)
                # Native advanced date inputs remain focusable; advance-only cutoff must show signed balance.
                await preset(page,'custom')
                await page.get_by_test_id('ledger-date-from').fill('2026-03-19')
                await page.get_by_test_id('ledger-date-to').fill('2026-03-19')
                await page.get_by_test_id('ledgers-title').click(force=True)
                async with page.expect_response(lambda r:'/api/ledgers/'+J['parties'][kind]+'?' in r.url and '/export/' not in r.url):
                    await page.get_by_test_id('ledger-apply-btn').click(force=True)
                await page.get_by_test_id('ledger-party-name').wait_for()
                check(kind+' advance window source text','25.00' in await page.get_by_test_id('ledgers-page').inner_text())
                await layout(page,kind+'_mobile_advance')
                await preset(page,'all')
            except Exception as e:
                check(kind+' UI branch exception',str(e),None)
        error_text=await page.evaluate('''() => {const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));return errorElements.map(el=>el.textContent).join(', ');}''')
        check('remaining page errors',error_text,'')
    except Exception as e:check('UI setup exception',str(e),None)
    await asyncio.gather(*TASKS,return_exceptions=True)
    await context.close()

async def main():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        await run(browser)
        await browser.close()
    (OUT/'trade_assertions.json').write_text(json.dumps(RESULTS,indent=2))
    (OUT/'trade_api_receipts.json').write_text(json.dumps(RECEIPTS,indent=2))
    print('RESULT',sum(r['pass'] for r in RESULTS),'/',len(RESULTS),flush=True)

if __name__=='__main__':asyncio.run(main())
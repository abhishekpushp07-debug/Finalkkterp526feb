"""Read-only native source detail probe from /ledgers; preserve evidence of missing bank names."""
import asyncio
import json
from playwright.async_api import async_playwright
from trade_ledger_journey import ROOT,J,FIX,BASE_URL,login_session

async def main():
    results=[]
    s=login_session(FIX['company']['company_code'],FIX['company']['owner_phone'])
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        context=await browser.new_context(viewport={'width':1920,'height':800})
        await context.add_init_script('localStorage.setItem("token",'+json.dumps(s.headers['Authorization'].removeprefix('Bearer '))+')')
        page=await context.new_page()
        for kind in ['labour_contractor','subcontractor']:
            try:
                pid=J['parties'][kind]
                source=J['operations'][kind+'-partial']['response']['payment']['id']
                row='payment:'+source+':payment'
                await page.goto(BASE_URL+'/ledgers')
                await page.get_by_test_id('ledgers-page').wait_for()
                await page.get_by_test_id('ledger-date-btn').click(force=True)
                await page.wait_for_timeout(200)
                await page.get_by_test_id('ledger-date-preset-all').click(force=True)
                await page.get_by_test_id('ledger-party-select-trigger').click(force=True)
                await page.get_by_test_id('ledger-party-select-search').fill('B1TradeJourney '+kind)
                await page.get_by_test_id('ledger-party-select-option-'+pid).click(force=True)
                await page.get_by_test_id('ledger-ref-'+row).wait_for()
                await page.get_by_test_id('ledger-ref-'+row).click()
                await page.get_by_test_id('ledger-detail-'+row+'-original-amount').wait_for()
                async with page.expect_popup() as pop:await page.get_by_test_id('ledger-detail-open-'+row).click()
                src=await pop.value
                await src.get_by_test_id('payment-amount').wait_for()
                # Bank informational card has no testid in native PaymentDetailPage.
                text=await src.get_by_text('Bank',exact=True).locator('..').locator('..').inner_text()
                record={'kind':kind,'source_id':source,'bank_account_id':J['bank_id'],'actual_bank_card':text,'expected_bank_name':'B1TradeJourney Bank','pass':'B1TradeJourney Bank' in text,'native_source_url':src.url}
                results.append(record)
                print(('PASS' if record['pass'] else 'FAIL'),'native bank source card',record,flush=True)
                await src.screenshot(path=str(ROOT/('trade_'+kind+'_payment_bank.jpeg')),quality=40,full_page=False)
                await src.close()
            except Exception as e:
                results.append({'kind':kind,'error':str(e),'pass':False});print('FAIL bank probe',str(e),flush=True)
        await context.close();await browser.close()
    (ROOT/'trade_source_ui_probe.json').write_text(json.dumps(results,indent=2))

if __name__=='__main__':asyncio.run(main())
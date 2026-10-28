"""Read-only capture of remaining cosmetic/access-link failures, no business writes."""
import asyncio,json
from playwright.async_api import async_playwright
from trade_ui193_resume import t,OUT,op
async def main():
    evidence=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        for actor,phone in [('owner',None),('site_a_viewer','9017532602'),('read_only','9017532604')]:
            c=await t.context(browser,t.session(phone));page=await c.new_page()
            try:
                for kind in t.KINDS:
                    pid=op(kind,'partial-payment-UI')['response']['payment']['id']
                    async with page.expect_response(lambda r:'/api/supplier-settlements/'+t.J['parties'][kind] in r.url) as response:
                        await page.goto(t.BASE_URL+'/payments/'+pid)
                    res=await response.value
                    await page.get_by_test_id('settlement-net-due').wait_for();await page.wait_for_timeout(400)
                    data={'actor':actor,'kind':kind,'status':res.status,'response':await res.json(),'panel_html':await page.get_by_test_id('supplier-settlement-panel').inner_html(),'me':t.read(t.session(phone),'/api/auth/me')['user']['permission_keys']}
                    evidence.append(data)
                    await t.layout(page,'193_'+actor+'_'+kind+'_diagnostic_panel')
                    print(actor,kind,'panel links',await page.get_by_test_id('supplier-settlement-panel').locator('a').evaluate_all('(els)=>els.map(e=>({text:e.textContent,href:e.getAttribute("href"),tid:e.dataset.testid}))'),flush=True)
            except Exception as e:print('FAIL diagnostic',actor,str(e),flush=True)
            await c.close()
        await browser.close()
    (OUT/'remaining_issue_rca.json').write_text(json.dumps(evidence,indent=2))
if __name__=='__main__':asyncio.run(main())
"""Read-only partial cutoff UI exports and visible allocation-panel layout proof."""
import asyncio
from urllib.parse import parse_qs,urlparse
from playwright.async_api import async_playwright
from trade_ui192_resume import t,OUT

async def main():
    s=t.session();before=t.bank(s)
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True);c=await t.context(browser,s);page=await c.new_page()
        try:
            for kind,net in [('labour_contractor',61.22),('subcontractor',73.46)]:
                await t.ledger_select(page,t.J['parties'][kind],'B1TradeUi '+kind)
                await t.select(page,'ledger-date-btn',option='ledger-date-preset-custom')
                await page.get_by_test_id('ledger-date-from').fill('2026-04-01')
                await page.get_by_test_id('ledger-date-to').fill('2026-04-12')
                await page.get_by_test_id('ledger-date-btn').click(force=True)
                async with page.expect_response(lambda r:'/api/ledgers/'+t.J['parties'][kind] in r.url and parse_qs(urlparse(r.url).query).get('to_date')==['2026-04-12']) as resp:
                    await page.get_by_test_id('ledger-apply-btn').click(force=True)
                r=await resp.value;t.check('192 '+kind+' partial cutoff UI HTTP',r.status,200)
                await page.get_by_test_id('ledger-due-advance-amount').filter(has_text=f'₹{net:.2f}').wait_for()
                t.check('192 '+kind+' partial cutoff exact UI net',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),f'₹{net:.2f}')
                for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
                    async with page.expect_download() as download:await page.get_by_test_id('export-'+fmt+'-btn').click(force=True)
                    dl=await download.value;await dl.save_as(str(OUT/(kind+'_partial_UI_export.'+ext)))
                    t.check('192 '+kind+' partial '+fmt+' UI export',await dl.failure(),None)
                for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
                    await page.set_viewport_size({'width':w,'height':h});await t.layout(page,'192_'+kind+'_partial_ledger_'+v)
                await page.set_viewport_size({'width':1920,'height':800})
                pp=t.J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
                await page.goto(t.BASE_URL+'/payments/'+pp);await page.get_by_test_id('settlement-unallocated').wait_for()
                for w,h,v in [(1920,800,'desktop'),(390,844,'mobile')]:
                    await page.set_viewport_size({'width':w,'height':h})
                    await page.get_by_test_id('supplier-settlement-panel').scroll_into_view_if_needed()
                    await t.layout(page,'192_'+kind+'_visible_allocation_panel_'+v)
                await page.set_viewport_size({'width':1920,'height':800})
            error_text=await page.evaluate("""() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(', '); }""")
            print('Found error message: '+error_text if error_text else 'No error messages found on the page',flush=True)
        except Exception as e:
            t.J['blockers'].append({'iteration':192,'branch':'partial UI/layout','error':str(e)});t.save();print('FAIL',e,flush=True)
        finally:await c.close();await browser.close()
    t.check('192 partial UI no cash',t.bank(s),before);t.save()

if __name__=='__main__':asyncio.run(main())
"""Read-only existing bank/source/Reverses links, preserving all prior financial sources."""
import asyncio
from playwright.async_api import async_playwright
from trade_ui192_resume import t

async def main():
    s=t.session();before=t.bank(s,t.OLD['bank_id'])
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        try:await t.old_fixes(browser,s)
        except Exception as e:print('FAIL old source links',e,flush=True)
        finally:await browser.close();t.save()
    t.check('192 old links bank unchanged',t.bank(s,t.OLD['bank_id']),before)
    t.check('192 old links original bank goal',before,1140)

if __name__=='__main__':asyncio.run(main())
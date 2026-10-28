async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({'width':1920,'height':800})
        await page.wait_for_load_state('domcontentloaded')
        print('Frontend loaded:', await page.title())
        await page.screenshot(path='/app/test_reports/batch1/trade_precheck/automation_output/20261028_192529_aede1ce982c2/trade_precheck.jpeg', type="jpeg", quality=40, full_page=False)
    except Exception as e:
        print('FAIL frontend load',str(e))

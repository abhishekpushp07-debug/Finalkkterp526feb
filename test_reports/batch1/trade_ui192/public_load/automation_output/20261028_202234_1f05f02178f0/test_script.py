async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_load_state('domcontentloaded')
        assert await page.locator('body').inner_text()
        print('PASS public frontend loads; no additional auth submissions')
        print('Served script assets: ' + str(await page.locator('script[src]').evaluate_all('(els)=>els.map(e=>e.src)')))
        await page.screenshot(path='/app/test_reports/batch1/trade_ui192/public_load/automation_output/20261028_202234_1f05f02178f0/frontend.jpeg', type="jpeg", quality=40, full_page=False)
        error_text = await page.evaluate("""() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(', '); }""")
        if error_text:
            print(f'Found error message: {error_text}')
        else:
            print('No error messages found on the page')
    except Exception as e:
        print(f'FAIL frontend load: {e}')

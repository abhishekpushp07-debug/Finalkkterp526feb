async def run_test(page, output_dir, page_url):
    await page.set_viewport_size({'width':1920,'height':800})
    try:
        await page.wait_for_load_state('domcontentloaded')
        print('PASS public frontend loads; URL',page.url)
        print('Visible test ids', await page.locator('[data-testid]').evaluate_all('(els)=>els.map(e=>e.dataset.testid).slice(0,20)'))
    except Exception as e:
        print('FAIL frontend load',str(e))
    error_text=await page.evaluate('''() => { const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]')); return errorElements.map(el => el.textContent).join(", "); }''')
    print(f'Found error message: {error_text}' if error_text else 'No error messages found on the page')

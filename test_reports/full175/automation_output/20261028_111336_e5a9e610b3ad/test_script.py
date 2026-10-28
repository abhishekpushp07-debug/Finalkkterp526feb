async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.goto(page.url if page.url and page.url != 'about:blank' else 'about:blank')
    except Exception:
        pass

    try:
        from dotenv import dotenv_values
        env = dotenv_values('/app/frontend/.env')
        app_url = env.get('REACT_APP_BACKEND_URL', '')
        if app_url:
            await page.goto(app_url, wait_until='domcontentloaded', timeout=30000)
            await page.wait_for_timeout(1500)
            await page.screenshot(path='/app/test_reports/full175/automation_output/20261028_111336_e5a9e610b3ad/frontend_load_check.jpeg', type="jpeg", quality=40, full_page=False)
            print('Frontend load screenshot captured')
        else:
            print('REACT_APP_BACKEND_URL missing')
    except Exception as e:
        print(f'Frontend load check failed: {e}')

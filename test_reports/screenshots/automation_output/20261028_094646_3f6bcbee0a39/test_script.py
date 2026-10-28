async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))
        await page.wait_for_timeout(800)
        await page.wait_for_selector('text=Login', timeout=15000)
        print('Frontend loaded: login visible')
        await page.screenshot(path='/app/test_reports/screenshots/automation_output/20261028_094646_3f6bcbee0a39/full175_login_load.jpeg', type="jpeg", quality=40, full_page=False)
        print('Screenshot captured')
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f'Frontend load check failed: {e}')

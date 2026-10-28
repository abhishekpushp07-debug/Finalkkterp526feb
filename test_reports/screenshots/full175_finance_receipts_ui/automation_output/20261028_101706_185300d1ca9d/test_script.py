async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_timeout(800)
        await page.get_by_placeholder('E. G. KK5524', exact=True).fill('FU1750')
        await page.get_by_placeholder('Your registered phone', exact=True).fill('9017532522')
        await page.get_by_role('button', name='Sign In', exact=True).click(force=True)
        await page.wait_for_timeout(5000)
        print(f"URL after sign in: {page.url}")
        logged_in = '/login' not in page.url
        print(f"Login success flag: {logged_in}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print('No error messages found on the page')
    except Exception as e:
        print(f"Login validation failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(800)
        inputs = page.locator('input')
        await inputs.nth(0).fill('GC0001')
        await inputs.nth(1).fill('9000000001')
        await page.click('button:has-text("Sign In")', force=True)
        await page.wait_for_timeout(3500)
        count = await page.evaluate("""() => document.querySelectorAll('[data-testid]').length""")
        print(f"data-testid count after login: {count}")
        sidebar_buttons = await page.evaluate("""() => Array.from(document.querySelectorAll('button, a')).slice(0,20).map(e=>e.getAttribute('data-testid')).filter(Boolean)""")
        print(f"sample testids: {sidebar_buttons}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"FAILURE: {str(e)}")

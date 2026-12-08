async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_timeout(1500)
        current = page.url
        print(f"Initial URL: {current}")
        has_login_fields = await page.evaluate("""() => {
          const text = document.body.innerText.toLowerCase();
          return text.includes('company code') && text.includes('phone number');
        }""")
        print(f"Login screen detected on /loans: {has_login_fields}")

        routes = ['/fd', '/bg', '/p2', '/receipts']
        for r in routes:
          await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{r}', wait_until='domcontentloaded', timeout=20000)
          await page.wait_for_timeout(1200)
          cur = page.url
          login_present = await page.evaluate("""() => {
            const text = document.body.innerText.toLowerCase();
            return text.includes('company code') && text.includes('phone number');
          }""")
          print(f"Route {r} url={cur} login_detected={login_present}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print('No error messages found on the page')
    except Exception as e:
        print(f"Route-auth check failed: {str(e)}")

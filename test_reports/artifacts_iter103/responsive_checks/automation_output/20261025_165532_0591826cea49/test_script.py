async def run_test(page, output_dir, page_url):
    try:
        paths = ['/login', '/signup/company', '/signup/employee']

        await page.set_viewport_size({"width": 1920, "height": 800})
        for i, path in enumerate(paths):
            await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
            await page.wait_for_timeout(500)
            ov = await page.evaluate("""() => ({
              body: document.body.scrollWidth > window.innerWidth,
              html: document.documentElement.scrollWidth > window.innerWidth,
              bodyW: document.body.scrollWidth,
              htmlW: document.documentElement.scrollWidth,
              innerW: window.innerWidth
            })""")
            print(f'Desktop overflow {path}: {ov}')
            if i == 0:
                await page.screenshot(path='/app/test_reports/artifacts_iter103/responsive_checks/automation_output/20261025_165532_0591826cea49/login_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        for i, path in enumerate(paths):
            await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
            await page.wait_for_timeout(500)
            ov = await page.evaluate("""() => ({
              body: document.body.scrollWidth > window.innerWidth,
              html: document.documentElement.scrollWidth > window.innerWidth,
              bodyW: document.body.scrollWidth,
              htmlW: document.documentElement.scrollWidth,
              innerW: window.innerWidth
            })""")
            print(f'Mobile overflow {path}: {ov}')
            if i == 0:
                await page.screenshot(path='/app/test_reports/artifacts_iter103/responsive_checks/automation_output/20261025_165532_0591826cea49/login_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f'Responsive check failed: {str(e)}')

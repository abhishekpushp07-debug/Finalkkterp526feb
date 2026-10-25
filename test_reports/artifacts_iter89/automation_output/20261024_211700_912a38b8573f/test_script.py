async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(1200)

        inputs = page.locator('input')
        count = await inputs.count()
        print(f"Found input count: {count}")
        if count < 2:
            raise Exception("Less than two input fields found on login screen")

        await inputs.nth(0).fill('GC0001')
        await inputs.nth(1).fill('9000000001')
        await page.click('button:has-text("Sign In")', force=True)
        await page.wait_for_timeout(4500)
        print("Submitted login with generic selectors")

        await page.screenshot(path='/app/test_reports/artifacts_iter89/automation_output/20261024_211700_912a38b8573f/ui_owner_desktop_generic.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        await page.screenshot(path='/app/test_reports/artifacts_iter89/automation_output/20261024_211700_912a38b8573f/ui_owner_mobile_generic.jpeg', type="jpeg", quality=40, full_page=False)
        print("Mobile render captured")
    except Exception as e:
        print(f"FAILURE during UI smoke: {str(e)}")

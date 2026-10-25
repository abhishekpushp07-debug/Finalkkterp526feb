async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(1000)
        print("Step 1: Desktop viewport ready")

        await page.wait_for_selector('input[placeholder="E.G. KK5524"]', timeout=15000)
        await page.fill('input[placeholder="E.G. KK5524"]', 'GC0001')
        await page.fill('input[placeholder="Your registered phone"]', '9000000001')
        await page.click('button:has-text("Sign In")', force=True)
        await page.wait_for_timeout(4000)
        print("Step 1 done: Owner sign-in clicked")

        await page.screenshot(path='/app/test_reports/artifacts_iter89/automation_output/20261024_211636_801852a53bc7/ui_owner_desktop.jpeg', type="jpeg", quality=40, full_page=False)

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
        await page.screenshot(path='/app/test_reports/artifacts_iter89/automation_output/20261024_211636_801852a53bc7/ui_owner_mobile.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 2 done: Mobile screenshot captured")

    except Exception as e:
        print(f"FAILURE during UI smoke: {str(e)}")

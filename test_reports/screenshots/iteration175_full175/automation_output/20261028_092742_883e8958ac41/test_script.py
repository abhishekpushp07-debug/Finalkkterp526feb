async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("Step 1: Open login page")
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com", wait_until="domcontentloaded")
        await page.wait_for_timeout(1000)

        print("Step 2: Fill login credentials")
        company_input = page.locator('input[placeholder*="KK"]').first
        phone_input = page.locator('input[placeholder*="phone"]').first
        await company_input.fill("FU1750")
        await phone_input.fill("9017532522")
        await page.get_by_role("button", name="Sign In", exact=False).click(force=True)
        await page.wait_for_timeout(2500)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Step 3: Check representative module routes")
        routes = [
            "/dashboard",
            "/bills",
            "/payments",
            "/inventory",
            "/salary-v2",
            "/loans-v2",
            "/reports"
        ]

        for r in routes:
            try:
                await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{r}", wait_until="domcontentloaded")
                await page.wait_for_timeout(1200)
                h1 = await page.locator("h1, h2").first.text_content()
                print(f"Route {r} loaded. Heading: {h1}")
            except Exception as route_err:
                print(f"Route {r} failed: {str(route_err)}")

        await page.screenshot(path="/app/test_reports/screenshots/iteration175_full175/automation_output/20261028_092742_883e8958ac41/post_login_modules.jpeg", type="jpeg", quality=40, full_page=False)
        print("UI representative journey completed")
    except Exception as e:
        print(f"UI representative journey failed: {str(e)}")

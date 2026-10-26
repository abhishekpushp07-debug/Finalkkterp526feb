async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("STEP 1: open login page")
        await page.wait_for_load_state("domcontentloaded", timeout=15000)
        await page.wait_for_timeout(800)

        testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid')).slice(0,120)""")
        print(f"STEP 2: found data-testids count sample={len(testids)}")
        print(testids)

        # try known login selectors first
        code = page.locator('[data-testid="company-code-input"]')
        if await code.count() == 0:
            code = page.locator('input[placeholder*="E.G." i]').first
        phone = page.locator('[data-testid="phone-input"]')
        if await phone.count() == 0:
            phone = page.locator('input[placeholder*="phone" i]').first

        await code.fill("XX0000")
        await phone.fill("1")
        print("STEP 3: filled owner credentials")

        submit = page.locator('[data-testid="login-submit-button"]')
        if await submit.count() == 0:
            submit = page.get_by_role("button", name="Sign In", exact=True)
        await submit.click(force=True)
        await page.wait_for_timeout(2500)

        url = page.url
        print(f"STEP 4: post-login url={url}")

        authed_testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid')).slice(0,200)""")
        print(f"STEP 5: auth page data-testids sample count={len(authed_testids)}")
        print(authed_testids)

        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_probe/automation_output/20261026_184951_ca2718274709/owner_post_login_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI PROBE RESULT: SUCCESS")
    except Exception as e:
        print(f"UI PROBE RESULT: FAILURE - {str(e)}")

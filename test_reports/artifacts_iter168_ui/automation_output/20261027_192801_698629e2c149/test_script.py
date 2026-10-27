async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Desktop viewport set")
        await page.wait_for_timeout(1200)
        await page.wait_for_load_state("networkidle")
        print("Desktop page loaded")

        heading = await page.locator("h1, h2, [role='heading']").first.text_content()
        print(f"Desktop first heading: {heading}")

        await page.screenshot(path="/app/test_reports/artifacts_iter168_ui/automation_output/20261027_192801_698629e2c149/desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Desktop screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await page.set_viewport_size({"width": 390, "height": 844})
        print("Mobile viewport set")
        await page.wait_for_timeout(1200)
        await page.wait_for_load_state("networkidle")

        m_heading = await page.locator("h1, h2, [role='heading']").first.text_content()
        print(f"Mobile first heading: {m_heading}")

        await page.screenshot(path="/app/test_reports/artifacts_iter168_ui/automation_output/20261027_192801_698629e2c149/mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        print("Mobile screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI smoke failed: {str(e)}")

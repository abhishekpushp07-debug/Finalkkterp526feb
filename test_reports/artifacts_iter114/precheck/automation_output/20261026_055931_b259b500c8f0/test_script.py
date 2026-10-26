async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Set desktop viewport")

        await page.wait_for_timeout(800)
        await page.wait_for_load_state("domcontentloaded")
        print("Step 2: Page DOM loaded")

        await page.screenshot(path="/app/test_reports/artifacts_iter114/precheck/automation_output/20261026_055931_b259b500c8f0/frontend_load_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 3: Captured desktop load screenshot")

        title = await page.title()
        print(f"Step 4: Title detected: {title}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Precheck failed: {str(e)}")

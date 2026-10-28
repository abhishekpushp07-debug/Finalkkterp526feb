async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.wait_for_timeout(800)
        print("Step 1: Opening app root")
        await page.wait_for_load_state("domcontentloaded", timeout=15000)
        await page.wait_for_timeout(1200)
        await page.screenshot(path="/app/test_reports/screenshots/iteration178_precheck/automation_output/20261028_095858_62f18a3cdac0/root_desktop_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 1 PASS: Root screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI smoke failed: {str(e)}")

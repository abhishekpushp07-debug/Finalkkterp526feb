async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(1500)
        print("Precheck: page opened")
        testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid'))""")
        print(f"Found data-testid count: {len(testids)}")
        print("Sample testids:", testids[:80])
        await page.screenshot(path="/app/test_reports/artifacts_iter132_precheck/automation_output/20261026_153806_a2cdf2550f53/login_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("Captured precheck screenshot")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Precheck failed: {str(e)}")

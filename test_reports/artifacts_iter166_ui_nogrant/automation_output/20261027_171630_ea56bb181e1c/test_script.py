async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('input[placeholder*="KK5524"]', 'XX0000')
        await page.fill('input[placeholder*="registered phone"]', '9000000126')
        await page.get_by_role('button', name='Sign In', exact=True).click(force=True)
        await page.wait_for_timeout(4500)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/fd-bg')
        await page.wait_for_timeout(3000)
        body_text = await page.locator('body').inner_text()
        denied = ('access denied' in body_text.lower()) or ('not authorized' in body_text.lower()) or ('forbidden' in body_text.lower())
        print(f"no_grant_denied_detected={denied}")
        await page.screenshot(path='/app/test_reports/artifacts_iter166_ui_nogrant/automation_output/20261027_171630_ea56bb181e1c/fd_bg_nogrant_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"No-grant script failed: {str(e)}")

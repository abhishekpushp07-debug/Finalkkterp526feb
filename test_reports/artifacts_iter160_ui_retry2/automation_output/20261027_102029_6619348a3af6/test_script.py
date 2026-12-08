async def run_test(page, output_dir, page_url):
    try:
        backend_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1000)

        inputs_meta = await page.evaluate("""() => Array.from(document.querySelectorAll('input')).map((el, i) => ({
          i,
          type: el.type,
          name: el.name || null,
          id: el.id || null,
          placeholder: el.placeholder || null,
          testid: el.getAttribute('data-testid') || null,
          className: el.className || null
        }))""")
        print(f"Input diagnostics: {inputs_meta}")

        all_inputs = page.locator('input')
        count = await all_inputs.count()
        if count < 2:
            raise Exception(f"Expected at least 2 inputs, found {count}")

        company_input = all_inputs.nth(0)
        phone_input = all_inputs.nth(1)
        await company_input.fill("XX0000")
        await phone_input.fill("1")
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(2500)
        print("Step 1: Logged in using positional inputs")

        await page.goto(f"{backend_url}/p2/1e7e63d7-3f09-4418-89f8-81be478f1938")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.screenshot(path="/app/test_reports/artifacts_iter160_ui_retry2/automation_output/20261027_102029_6619348a3af6/p2_detail_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{backend_url}/p2/1e7e63d7-3f09-4418-89f8-81be478f1938")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(350)

        overflow = await page.evaluate("""() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > (window.innerWidth + 1)
        })""")
        print(f"Mobile overflow: {overflow}")
        await page.screenshot(path="/app/test_reports/artifacts_iter160_ui_retry2/automation_output/20261027_102029_6619348a3af6/p2_detail_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"UI test failed: {str(e)}")

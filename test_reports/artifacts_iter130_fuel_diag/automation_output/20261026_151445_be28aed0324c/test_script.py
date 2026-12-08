async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]')
        await page.wait_for_url('**/dashboard**', timeout=30000)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new?usage=vehicle_fuel')
        await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=20000)
        await page.fill('[data-testid="consume-date"]', '2029-06-05')
        await page.click('[data-testid="consume-site"]')
        await page.wait_for_timeout(300)
        await page.get_by_role('option', name='PHAUD124 Site', exact=True).click()

        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(500)

        info = await page.evaluate("""() => {
          const nodes = Array.from(document.querySelectorAll('*')).filter(el => (el.textContent || '').includes('Search items...'));
          return nodes.slice(0,10).map((el, idx) => ({
            idx,
            tag: el.tagName,
            cls: el.className,
            text: (el.textContent || '').trim().slice(0,80),
            rect: el.getBoundingClientRect().toJSON ? el.getBoundingClientRect().toJSON() : {
              x: el.getBoundingClientRect().x, y: el.getBoundingClientRect().y, width: el.getBoundingClientRect().width, height: el.getBoundingClientRect().height
            }
          }));
        }""")
        print(f"Search-items node candidates: {info}")

        await page.screenshot(path='/app/test_reports/artifacts_iter130_fuel_diag/automation_output/20261026_151445_be28aed0324c/desktop_fuel_selector_diag_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL DIAG: {str(e)}")

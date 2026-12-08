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

        await page.click('[data-testid="consume-vehicle-trigger"]')
        await page.wait_for_timeout(300)
        await page.click('[data-testid="consume-vehicle-option-572bdec3-5d30-45cf-880b-2aab3aa29105"]')

        await page.fill('[data-testid="consume-fuel-reference"]', 'PHAUD130-VOUCHER-ERRCAP')

        await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
        await page.wait_for_timeout(500)
        await page.get_by_text('Search items...', exact=True).first.click()
        await page.wait_for_timeout(400)
        await page.locator('input[placeholder="Type to search..."]').last.fill('PHAUD124 Diesel')
        await page.wait_for_timeout(1000)
        await page.get_by_text('PHAUD124 Diesel', exact=False).first.click()
        await page.fill('[data-testid="consume-qty-0"]', '1')
        await page.click('[data-testid="submit-consumption"]')
        await page.wait_for_timeout(2500)

        toast_text = await page.evaluate("""() => {
          const nodes = Array.from(document.querySelectorAll('[data-sonner-toast], [data-rich-colors], .sonner-toast, [role="status"], [role="alert"]'));
          return nodes.map(n => (n.textContent || '').trim()).filter(Boolean).join(' || ');
        }""")
        print(f"TOAST_OR_ALERT={toast_text}")

        form_text = await page.evaluate("""() => {
          const body = document.body?.innerText || '';
          return body.includes('Insufficient') || body.includes('Failed') || body.includes('stock') ? body.slice(0, 1200) : '';
        }""")
        if form_text:
          print(f"BODY_SNIPPET={form_text}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL error capture: {str(e)}")

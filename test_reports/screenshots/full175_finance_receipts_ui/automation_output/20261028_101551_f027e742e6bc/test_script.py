async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Opened login page")
        await page.wait_for_timeout(1200)

        company_filled = await page.evaluate("""() => {
          const candidates = [
            document.querySelector('input[name="company_code"]'),
            ...Array.from(document.querySelectorAll('input')).filter(i => (i.placeholder || '').toLowerCase().includes('company')),
            document.querySelectorAll('input')[0]
          ].filter(Boolean);
          if (!candidates.length) return false;
          candidates[0].focus();
          candidates[0].value = 'FU1750';
          candidates[0].dispatchEvent(new Event('input', {bubbles:true}));
          return true;
        }""")
        print(f"Step 2: Company field filled={company_filled}")

        phone_filled = await page.evaluate("""() => {
          const inputs = Array.from(document.querySelectorAll('input'));
          const byName = document.querySelector('input[name="phone"]');
          const byPlaceholder = inputs.find(i => (i.placeholder || '').toLowerCase().includes('phone'));
          const target = byName || byPlaceholder || inputs[1] || null;
          if (!target) return false;
          target.focus();
          target.value = '9017532522';
          target.dispatchEvent(new Event('input', {bubbles:true}));
          return true;
        }""")
        print(f"Step 3: Phone field filled={phone_filled}")

        try:
          await page.get_by_role('button', name='Login', exact=True).click(force=True)
        except Exception:
          await page.get_by_role('button', name='Sign In', exact=True).click(force=True)
        print("Step 4: Login click attempted")
        await page.wait_for_timeout(4000)

        current_url = page.url
        print(f"Step 5: URL after login: {current_url}")

        routes = ['/loans', '/fd', '/bg', '/p2', '/receipts']
        for route in routes:
          try:
            await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{route}', wait_until='domcontentloaded', timeout=20000)
            await page.wait_for_timeout(1800)
            title = await page.title()
            print(f"Route {route} loaded. title={title}")
          except Exception as route_err:
            print(f"Route {route} failed: {str(route_err)}")

        await page.screenshot(path='/app/test_reports/screenshots/full175_finance_receipts_ui/automation_output/20261028_101551_f027e742e6bc/finance_routes.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 6: Screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print('No error messages found on the page')
    except Exception as e:
        print(f"UI route validation failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 1: Mobile viewport set")

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print("Step 2: Logged in on mobile")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances')
        await page.wait_for_selector('[data-testid="staff-advances-page"]', timeout=20000)
        print("Step 3: Advances page opened")

        await page.click('[data-testid="new-advance-btn"]', force=True)
        await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)
        await page.wait_for_timeout(400)

        dialog_fit = await page.evaluate("""() => {
          const el = document.querySelector('[data-testid="advance-action-dialog"]');
          if (!el) return { ok:false };
          const r = el.getBoundingClientRect();
          return {
            ok: true,
            left: r.left,
            right: r.right,
            width: r.width,
            viewport: window.innerWidth,
            in_view: r.left >= 0 && r.right <= window.innerWidth
          };
        }""")
        print(f"Step 4: Advance dialog fit check = {dialog_fit}")
        await page.screenshot(path='/app/test_reports/artifacts_iter116/ui_mobile/automation_output/20261026_080310_36bc24525cf9/advance_dialog_mobile.jpeg', type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="advance-cancel"]', force=True)
        await page.wait_for_timeout(500)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips')
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=20000)
        print("Step 5: Salary slips mobile page opened")

        pay_buttons = await page.query_selector_all('[data-testid^="pay-btn-"]')
        if len(pay_buttons) > 0:
            await pay_buttons[0].click(force=True)
            await page.wait_for_selector('[data-testid="slip-payment-bank"]', timeout=10000)
            await page.wait_for_timeout(1800)
            bank_option_count = await page.evaluate("""() => {
                const sel = document.querySelector('[data-testid="slip-payment-bank"]');
                return sel ? sel.options.length : 0;
            }""")
            print(f"Step 6: Mobile bank option count = {bank_option_count}")
            await page.screenshot(path='/app/test_reports/artifacts_iter116/ui_mobile/automation_output/20261026_080310_36bc24525cf9/salary_pay_dialog_mobile.jpeg', type="jpeg", quality=40, full_page=False)
        else:
            print("Step 6: No payable slips found on mobile")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

        print('Mobile UI checks completed')
    except Exception as e:
        print(f'Mobile UI test failed: {str(e)}')

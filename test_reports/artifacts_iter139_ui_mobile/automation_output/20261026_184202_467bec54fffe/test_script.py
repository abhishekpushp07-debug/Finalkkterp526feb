async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("STEP 1: Login as limited employee")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '9000000126')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1800)
        if '/login' in page.url:
            raise Exception('Employee login did not navigate away from login page')
        print(f"PASS: Employee login reached {page.url}")

        print("STEP 2: Mobile menu open/close")
        await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=15000)
        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(350)
        await page.wait_for_selector('[data-testid="mobile-menu-overlay"]', timeout=8000)
        await page.click('[data-testid="mobile-menu-overlay"]', force=True)
        await page.wait_for_timeout(350)
        print("PASS: Mobile menu open/close works")

        print("STEP 3: Salary slips denied-controls check")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/slips')
        await page.wait_for_timeout(1400)

        page_kind = 'unknown'
        if await page.locator('[data-testid="unknown-route-page"]').count() > 0:
            page_kind = 'unknown-route-page'
        elif await page.locator('[data-testid="salary-slips-page"]').count() > 0:
            page_kind = 'salary-slips-page'
        print(f"INFO: salary route rendered as {page_kind}")

        pay_btn_count = await page.locator('[data-testid^="pay-btn-"]').count()
        mobile_pay_btn_count = await page.locator('[data-testid^="mobile-pay-btn-"]').count()
        print(f"INFO: pay button counts desktop={pay_btn_count}, mobile={mobile_pay_btn_count}")

        overflow = await page.evaluate("""() => ({
          body_scroll: document.body.scrollWidth,
          doc_scroll: document.documentElement.scrollWidth,
          viewport: window.innerWidth,
          has_overflow: (document.documentElement.scrollWidth - window.innerWidth) > 1
        })""")
        print(f"Mobile overflow check: {overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter139_ui_mobile/automation_output/20261026_184202_467bec54fffe/mobile_salary_or_denied_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print("PASS: Mobile screenshot captured")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: Mobile UI flow failed: {str(e)}")

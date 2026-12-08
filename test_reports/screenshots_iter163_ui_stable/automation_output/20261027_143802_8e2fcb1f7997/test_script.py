async def run_test(page, output_dir, page_url):
    try:
        captured_urls = []
        async def on_response(resp):
            try:
                u = resp.url
                if "/api/dashboard/company-report/current_status_v1" in u or "/api/dashboard/company-report/summary_v1" in u:
                    captured_urls.append(u)
            except Exception:
                pass
        page.on("response", on_response)

        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', "XX0000")
        await page.fill('[data-testid="login-phone"]', "1")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        print("Step 1: Logged in")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)
        await page.wait_for_timeout(2200)
        print("Step 2: Company report loaded")

        # Modal visible: use visible date inputs + apply button.
        date_inputs = page.locator('input[type="date"]')
        count_dates = await date_inputs.count()
        print(f"Step 3: Date inputs visible count={count_dates}")
        if count_dates >= 2:
            await date_inputs.nth(0).fill("2028-01-01")
            await date_inputs.nth(1).fill("2028-01-31")

        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(2200)
        print("Step 4: Applied date filter")

        if captured_urls:
            last_url = captured_urls[-1]
            print(f"Last status URL: {last_url}")
            print(f"Date params persisted: {'from_date=2028-01-01' in last_url and 'to_date=2028-01-31' in last_url}")
            print(f"Site param present: {'site_id=' in last_url}")
        else:
            print("No current-status URL captured")

        # Formula labels check
        pos_formula_visible = await page.locator('[data-testid="status-positive-transfer-formula"]').count()
        neg_formula_visible = await page.locator('[data-testid="status-negative-transfer-formula"]').count()
        print(f"Step 5: Formula elements count positive={pos_formula_visible} negative={neg_formula_visible}")

        # Desktop overflow check
        desktop_overflow = await page.evaluate("""() => {
          const root = document.scrollingElement || document.documentElement;
          return { scroll_width: root.scrollWidth, viewport: window.innerWidth, overflow: root.scrollWidth > window.innerWidth };
        }""")
        print(f"Step 6: Desktop overflow={desktop_overflow}")
        await page.screenshot(path="/app/test_reports/screenshots_iter163_ui_stable/automation_output/20261027_143802_8e2fcb1f7997/company_report_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        # Mobile overflow check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        mobile_overflow = await page.evaluate("""() => {
          const root = document.scrollingElement || document.documentElement;
          return { scroll_width: root.scrollWidth, viewport: window.innerWidth, overflow: root.scrollWidth > window.innerWidth };
        }""")
        print(f"Step 7: Mobile overflow={mobile_overflow}")
        await page.screenshot(path="/app/test_reports/screenshots_iter163_ui_stable/automation_output/20261027_143802_8e2fcb1f7997/company_report_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Stable UI verification completed")
    except Exception as e:
        print(f"Stable UI verification failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    import re

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP 1 PASS: Desktop viewport set to 1920x800")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.wait_for_timeout(700)
        print("STEP 2 PASS: Login page loaded")

        login_code = page.locator('[data-testid="login-company-code"]')
        if await login_code.count() > 0:
            await login_code.first.fill("XX0000")
            await page.locator('[data-testid="login-phone"]').first.fill("1")
            await page.locator('[data-testid="login-submit"]').first.click(force=True)
            await page.wait_for_timeout(1400)
            print("STEP 3 PASS: Login submitted with owner credentials")
        else:
            print("STEP 3 PASS: Session already authenticated; login form not shown")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/site-cost", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="source-report-site-cost"]', timeout=15000)
        print("STEP 4 PASS: Site-cost report page loaded")

        site_id = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
        await page.locator('[data-testid="source-report-selection-trigger"]').first.click(force=True)
        await page.wait_for_timeout(300)
        await page.locator(f'[data-testid="source-report-selection-option-{site_id}"]').first.click(force=True)
        print("STEP 5 PASS: Exact PHAUD124 site selected")

        await page.locator('[data-testid="source-report-from"]').first.fill("2029-04-01")
        await page.locator('[data-testid="source-report-to"]').first.fill("2029-06-30")
        await page.locator('[data-testid="source-report-apply"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="source-report-purchase_cost"]', timeout=15000)
        await page.wait_for_timeout(800)
        print("STEP 6 PASS: Applied date filter and report computed")

        purchase_text = (await page.locator('[data-testid="source-report-purchase_cost"]').first.text_content() or "").strip()
        stock_text = (await page.locator('[data-testid="source-report-closing_stock_value"]').first.text_content() or "").strip()
        fuel_text = (await page.locator('[data-testid="source-report-fuel_allocation"]').first.text_content() or "").strip()

        def to_num(txt):
            cleaned = re.sub(r"[^0-9.\-]", "", txt or "")
            return float(cleaned) if cleaned else 0.0

        purchase_val = to_num(purchase_text)
        stock_val = to_num(stock_text)
        fuel_val = to_num(fuel_text)

        if round(purchase_val, 2) == 1000.00 and round(stock_val, 2) == 500.00 and round(fuel_val, 2) == 500.00:
            print(f"STEP 7 PASS: UI totals match expected purchase={purchase_val}, stock={stock_val}, fuel={fuel_val}")
        else:
            raise Exception(f"UI totals mismatch: purchase={purchase_text}, stock={stock_text}, fuel={fuel_text}")

        export_btn = page.locator('[data-testid="source-report-export"]').first
        await export_btn.wait_for(state="visible", timeout=8000)

        async with page.expect_response(lambda r: "/api/source-reports/site-cost/export" in r.url and r.request.method == "GET") as export_info:
            await export_btn.click(force=True)
        export_response = await export_info.value

        cd_header = export_response.headers.get("content-disposition", "")
        csv_body = await export_response.text()

        if "site-purchase-usage.csv" in cd_header:
            print(f"STEP 8 PASS: Export filename from Content-Disposition is correct: {cd_header}")
        else:
            raise Exception(f"Wrong export filename header: {cd_header}")

        if ("purchase_cost" in csv_body and "closing_stock_value" in csv_body and "fuel_allocation" in csv_body and
            ("1000" in csv_body) and ("500" in csv_body)):
            print("STEP 9 PASS: CSV content includes expected columns and values (1000/500/500)")
        else:
            raise Exception("CSV content missing expected values/columns")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("TARGETED UI RESULT: PASS")

    except Exception as e:
        print(f"TARGETED UI RESULT: FAIL - {str(e)}")
        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
        raise


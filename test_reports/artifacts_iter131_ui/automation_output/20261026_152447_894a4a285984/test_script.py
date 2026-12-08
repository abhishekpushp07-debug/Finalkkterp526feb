async def run_test(page, output_dir, page_url):
    import re, json

    SITE_ID = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
    ITEM_ID = "d1b98c72-4c41-4ac0-8511-c978248091b3"
    VEHICLE_ID = "572bdec3-5d30-45cf-880b-2aab3aa29105"
    BANK_ID = "9d866707-c163-4030-9a3b-cb78f03bbcc1"
    COMPANY_CODE = "XX0000"
    PHONE = "1"
    REFERENCE = "PHAUD130-FUEL-UI"

    result = {
        "login": False,
        "issue_created": False,
        "consumption_id": None,
        "unit_value": None,
        "issue_value_text": None,
        "register_totals_ui": {},
        "api_checks": {},
        "overflow": {},
        "blocker": None,
    }

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP: Desktop viewport set 1920x800")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        print("STEP: Login form loaded")

        await page.fill('[data-testid="login-company-code"]', COMPANY_CODE)
        await page.fill('[data-testid="login-phone"]', PHONE)
        await page.click('[data-testid="login-submit"]')
        await page.wait_for_timeout(1500)
        await page.wait_for_url("**/dashboard", timeout=30000)
        result["login"] = True
        print("STEP: Login successful")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new?usage=vehicle_fuel", wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=30000)
        print("STEP: Fuel issue form opened")

        await page.fill('[data-testid="consume-date"]', "2029-06-05")

        await page.click('[data-testid="consume-site"]')
        await page.wait_for_timeout(300)
        site_option = page.locator(f'[role="option"][data-value="{SITE_ID}"]')
        await site_option.first.click()
        await page.wait_for_timeout(1200)
        print(f"STEP: Site selected {SITE_ID}")

        await page.click('[data-testid="consume-vehicle-trigger"]')
        await page.wait_for_timeout(250)
        await page.click(f'[data-testid="consume-vehicle-option-{VEHICLE_ID}"]')
        await page.wait_for_timeout(500)
        print(f"STEP: Vehicle selected {VEHICLE_ID}")

        await page.fill('[data-testid="consume-fuel-reference"]', REFERENCE)

        await page.click('[data-testid="consume-item-0"]')
        await page.wait_for_timeout(350)
        await page.fill('[data-testid="consume-item-0-search"]', "diesel")
        await page.wait_for_timeout(800)
        await page.click(f'[data-testid="consume-item-0-option-{ITEM_ID}"]')
        await page.wait_for_timeout(1400)
        print(f"STEP: Item selected {ITEM_ID}")

        unit_val = await page.locator('[data-testid="consume-unit-0"]').input_value()
        result["unit_value"] = unit_val
        print(f"STEP: Readonly unit value = {unit_val}")

        await page.fill('[data-testid="consume-qty-0"]', "1")

        await page.screenshot(path="/app/test_reports/artifacts_iter131_ui/automation_output/20261026_152447_894a4a285984/desktop_fuel_issue_form_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        overflow_issue = await page.evaluate("""() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        result["overflow"]["desktop_issue"] = overflow_issue
        print(f"STEP: Desktop issue overflow check {overflow_issue}")

        await page.click('[data-testid="submit-consumption"]')
        await page.wait_for_timeout(2500)

        current_url = page.url
        if "/inventory/consumptions/" in current_url and current_url.endswith("/return"):
            result["issue_created"] = True
            m = re.search(r"/inventory/consumptions/([^/]+)/return", current_url)
            if m:
                result["consumption_id"] = m.group(1)
            print(f"STEP: Issue created; redirected to return page {result['consumption_id']}")
        else:
            error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(", ");
    }""")
            save_error = ""
            if await page.locator('[data-testid="consumption-save-error"]').count() > 0:
                save_error = await page.locator('[data-testid="consumption-save-error"]').first.text_content()
            result["blocker"] = {
                "ids": {
                    "site_id": SITE_ID,
                    "item_id": ITEM_ID,
                    "vehicle_id": VEHICLE_ID,
                    "bank_id": BANK_ID
                },
                "error_text": (save_error or "") + (" | " + error_text if error_text else ""),
                "url": current_url
            }
            print(f"BLOCKED: {json.dumps(result['blocker'])}")

        if result["issue_created"]:
            await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=20000)
            issue_value_text = await page.locator('[data-testid="consumption-issue-value"]').first.text_content()
            result["issue_value_text"] = issue_value_text
            print(f"STEP: Consumption issue value shown {issue_value_text}")

            await page.screenshot(path="/app/test_reports/artifacts_iter131_ui/automation_output/20261026_152447_894a4a285984/desktop_fuel_return_page_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

            if await page.locator('[data-testid="issue-return-qty-0"]').count() > 0:
                await page.fill('[data-testid="issue-return-qty-0"]', "1")
            await page.fill('[data-testid="consumption-return-date"]', "2029-06-06")
            await page.fill('[data-testid="consumption-return-reason"]', "unused fuel return")
            await page.click('[data-testid="consumption-return-save"]')
            await page.wait_for_timeout(2500)
            print("STEP: Return submitted for 1L on 2029-06-06")

            error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(", ");
    }""")
            if error_text:
                print(f"Found error message: {error_text}")
            else:
                print("No error messages found on the page")

            await page.click('[data-testid="consumption-fuel-register"]')
            await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=20000)
            await page.wait_for_timeout(1200)
            print("STEP: Navigated to vehicle fuel register")

            issued_ui = await page.locator('[data-testid="fuel-total-issued_litres"]').first.text_content()
            returned_ui = await page.locator('[data-testid="fuel-total-returned_litres"]').first.text_content()
            net_ui = await page.locator('[data-testid="fuel-total-net_litres"]').first.text_content()
            value_ui = await page.locator('[data-testid="fuel-total-net_allocated_cost"]').first.text_content()
            result["register_totals_ui"] = {
                "issued_litres": issued_ui,
                "returned_litres": returned_ui,
                "net_litres": net_ui,
                "net_allocated_cost": value_ui
            }
            print(f"STEP: Register totals UI {result['register_totals_ui']}")

            await page.screenshot(path="/app/test_reports/artifacts_iter131_ui/automation_output/20261026_152447_894a4a285984/desktop_vehicle_fuel_register_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

            overflow_reg = await page.evaluate("""() => ({
              scrollWidth: document.documentElement.scrollWidth,
              innerWidth: window.innerWidth,
              hasOverflow: document.documentElement.scrollWidth > window.innerWidth
            })""")
            result["overflow"]["desktop_register"] = overflow_reg

            api_checks = await page.evaluate("""async ({siteId, itemId, vehicleId, bankId}) => {
              const out = {};
              try {
                const stockRes = await fetch(`/api/inventory/stock?site_id=${siteId}&item_id=${itemId}`);
                out.stock_status = stockRes.status;
                out.stock = await stockRes.json();
              } catch (e) { out.stock_error = String(e); }

              try {
                const fuelRes = await fetch(`/api/inventory/vehicle-fuel?vehicle_id=${vehicleId}&site_id=${siteId}&from_date=2029-06-01&to_date=2029-06-30`);
                out.fuel_status = fuelRes.status;
                out.fuel = await fuelRes.json();
              } catch (e) { out.fuel_error = String(e); }

              try {
                const bankRes = await fetch(`/api/reports/bank-book?bank_account_id=${bankId}&from_date=2029-06-01&to_date=2029-06-30`);
                out.bank_status = bankRes.status;
                out.bank = await bankRes.json();
              } catch (e) { out.bank_error = String(e); }
              return out;
            }""", {"siteId": SITE_ID, "itemId": ITEM_ID, "vehicleId": VEHICLE_ID, "bankId": BANK_ID})
            result["api_checks"] = api_checks
            print(f"STEP: Read-only API checks done: {json.dumps(api_checks)[:1200]}")

            await page.set_viewport_size({"width": 390, "height": 844})
            await page.wait_for_timeout(700)
            print("STEP: Mobile viewport set 390x844")

            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new?usage=vehicle_fuel", wait_until="domcontentloaded", timeout=90000)
            await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=30000)
            await page.screenshot(path="/app/test_reports/artifacts_iter131_ui/automation_output/20261026_152447_894a4a285984/mobile_fuel_issue_form_390x844.jpeg", type="jpeg", quality=40, full_page=False)
            result["overflow"]["mobile_issue"] = await page.evaluate("""() => ({
              scrollWidth: document.documentElement.scrollWidth,
              innerWidth: window.innerWidth,
              hasOverflow: document.documentElement.scrollWidth > window.innerWidth
            })""")

            if result["consumption_id"]:
                await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumptions/{result['consumption_id']}/return", wait_until="domcontentloaded", timeout=90000)
                await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=30000)
                await page.screenshot(path="/app/test_reports/artifacts_iter131_ui/automation_output/20261026_152447_894a4a285984/mobile_fuel_return_page_390x844.jpeg", type="jpeg", quality=40, full_page=False)
                result["overflow"]["mobile_return"] = await page.evaluate("""() => ({
                  scrollWidth: document.documentElement.scrollWidth,
                  innerWidth: window.innerWidth,
                  hasOverflow: document.documentElement.scrollWidth > window.innerWidth
                })""")

            await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/vehicle-fuel", wait_until="domcontentloaded", timeout=90000)
            await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=30000)
            await page.wait_for_timeout(1200)
            await page.screenshot(path="/app/test_reports/artifacts_iter131_ui/automation_output/20261026_152447_894a4a285984/mobile_vehicle_fuel_register_390x844.jpeg", type="jpeg", quality=40, full_page=False)
            result["overflow"]["mobile_register"] = await page.evaluate("""() => ({
              scrollWidth: document.documentElement.scrollWidth,
              innerWidth: window.innerWidth,
              hasOverflow: document.documentElement.scrollWidth > window.innerWidth
            })""")

        print("FINAL_RESULT=" + json.dumps(result))

    except Exception as e:
        print(f"TEST_FAILURE: {str(e)}")
        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(", ");
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")


async def run_test(page, output_dir, page_url):
    import re
    from datetime import datetime

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    site_id = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
    vehicle_id = "572bdec3-5d30-45cf-880b-2aab3aa29105"
    item_name = "PHAUD124 Diesel"
    voucher_ref = f"PHAUD130-VOUCHER-{datetime.utcnow().strftime('%H%M%S')}"

    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))
        await page.set_viewport_size({"width": 1920, "height": 800})

        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]')
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("PASS: Login")

        await page.goto(f"{base_url}/inventory/consumption/new?usage=vehicle_fuel")
        await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=20000)
        await page.fill('[data-testid="consume-date"]', '2029-06-05')

        await page.click('[data-testid="consume-site"]')
        await page.wait_for_timeout(300)
        await page.get_by_role('option', name='PHAUD124 Site', exact=True).click()

        await page.click('[data-testid="consume-vehicle-trigger"]')
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="consume-vehicle-option-{vehicle_id}"]')

        await page.fill('[data-testid="consume-fuel-reference"]', voucher_ref)

        # Scroll to items and select item
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(500)

        await page.get_by_text('Search items...', exact=True).first.click()
        await page.wait_for_timeout(400)
        await page.locator('input[placeholder="Type to search..."]').last.fill(item_name)
        await page.wait_for_timeout(1000)
        await page.get_by_text(item_name, exact=True).first.click()

        await page.fill('[data-testid="consume-qty-0"]', '1')
        await page.screenshot(path='/app/test_reports/artifacts_iter130_fuel_retry3/automation_output/20261026_151513_ff85bae496b9/desktop_fuel_issue_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="submit-consumption"]')
        await page.wait_for_url('**/inventory/consumptions/**/return', timeout=30000)
        current_url = page.url
        print(f"PASS: issue created {current_url}")

        await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=20000)
        await page.screenshot(path='/app/test_reports/artifacts_iter130_fuel_retry3/automation_output/20261026_151513_ff85bae496b9/desktop_consumption_detail_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.fill('[data-testid="issue-return-qty-0"]', '1')
        await page.fill('[data-testid="consumption-return-date"]', '2029-06-06')
        await page.fill('[data-testid="consumption-return-reason"]', 'Unused fuel return')
        await page.click('[data-testid="consumption-return-save"]')
        await page.wait_for_timeout(2500)

        await page.click('[data-testid="consumption-fuel-register"]')
        await page.wait_for_url('**/inventory/vehicle-fuel**', timeout=20000)
        await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=15000)

        await page.select_option('[data-testid="fuel-filter-site"]', site_id)
        await page.click('[data-testid="fuel-filter-vehicle-trigger"]')
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="fuel-filter-vehicle-option-{vehicle_id}"]')
        await page.fill('[data-testid="fuel-filter-from"]', '2029-01-01')
        await page.fill('[data-testid="fuel-filter-to"]', '2029-12-31')
        await page.wait_for_timeout(2000)

        net_l = await page.locator('[data-testid="fuel-total-net_litres"]').text_content()
        net_v = await page.locator('[data-testid="fuel-total-net_allocated_cost"]').text_content()
        print(f"Fuel totals after roundtrip: net_litres={net_l}, net_value={net_v}")

        await page.screenshot(path='/app/test_reports/artifacts_iter130_fuel_retry3/automation_output/20261026_151513_ff85bae496b9/desktop_vehicle_fuel_register_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: Fuel flow failed: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print("No error messages found on the page")

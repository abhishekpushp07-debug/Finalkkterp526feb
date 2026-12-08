async def run_test(page, output_dir, page_url):
    import re

    SITE_NAME = "PHAUD124 Site"
    VEHICLE_ID = "572bdec3-5d30-45cf-880b-2aab3aa29105"
    VEHICLE_NO = "PHAUD124VH"
    ITEM_NAME = "PHAUD124 Diesel"
    fuel_issue_id = None

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('Login success')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new?usage=vehicle_fuel', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=15000)
        await page.fill('[data-testid="consume-date"]', '2029-05-05')

        await page.click('[data-testid="consume-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.get_by_role('option', name=SITE_NAME, exact=True).click(force=True)

        await page.click('[data-testid="consume-vehicle-trigger"]', force=True)
        await page.wait_for_selector('[data-testid="consume-vehicle-search"]', timeout=10000)
        await page.fill('[data-testid="consume-vehicle-search"]', VEHICLE_NO)
        await page.wait_for_timeout(700)
        option_by_id = page.locator(f'[data-testid="consume-vehicle-option-{VEHICLE_ID}"]')
        if await option_by_id.count() > 0:
            await option_by_id.first.click(force=True)
        else:
            await page.get_by_text(VEHICLE_NO, exact=False).first.click(force=True)
        vehicle_label = await page.inner_text('[data-testid="consume-vehicle-trigger"]')
        print(f'Vehicle trigger label after select: {vehicle_label}')

        await page.fill('[data-testid="consume-fuel-reference"]', 'PHAUD125-FUEL-UI')

        await page.click('text=Search items...', force=True)
        await page.wait_for_selector('input[placeholder="Type to search..."]', timeout=10000)
        await page.fill('input[placeholder="Type to search..."]', ITEM_NAME)
        await page.wait_for_timeout(800)
        await page.get_by_text(ITEM_NAME, exact=False).first.click(force=True)

        await page.fill('[data-testid="consume-qty-0"]', '1')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_fuel_only_retry1/automation_output/20261026_131831_776e86b6ba00/desktop_fuel_issue_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="submit-consumption"]', force=True)
        await page.wait_for_url('**/inventory/consumptions/*/return', timeout=20000)
        m = re.search(r'/inventory/consumptions/([^/]+)/return', page.url)
        if m:
            fuel_issue_id = m.group(1)
        print(f'Created fuel issue id={fuel_issue_id}')

        await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=15000)
        fuel_ref_text = await page.inner_text('[data-testid="consumption-fuel-reference"]')
        print(f'Fuel reference block: {fuel_ref_text}')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_fuel_only_retry1/automation_output/20261026_131831_776e86b6ba00/desktop_fuel_detail_created_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.fill('[data-testid="issue-return-qty-0"]', '1')
        await page.fill('[data-testid="consumption-return-date"]', '2029-05-06')
        await page.fill('[data-testid="consumption-return-reason"]', 'PHAUD125 mobile fuel return full quantity')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_fuel_only_retry1/automation_output/20261026_131831_776e86b6ba00/mobile_fuel_return_form_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="consumption-return-save"]', force=True)
        await page.wait_for_timeout(1800)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/vehicle-fuel', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=15000)
        await page.click('[data-testid="fuel-filter-vehicle-trigger"]', force=True)
        await page.wait_for_selector('[data-testid="fuel-filter-vehicle-search"]', timeout=10000)
        await page.fill('[data-testid="fuel-filter-vehicle-search"]', VEHICLE_NO)
        await page.wait_for_timeout(500)
        fuel_opt = page.locator(f'[data-testid="fuel-filter-vehicle-option-{VEHICLE_ID}"]')
        if await fuel_opt.count() > 0:
            await fuel_opt.first.click(force=True)
        else:
            await page.get_by_text(VEHICLE_NO, exact=False).first.click(force=True)
        await page.wait_for_timeout(1500)

        net_litres = await page.inner_text('[data-testid="fuel-total-net_litres"]')
        net_value = await page.inner_text('[data-testid="fuel-total-net_allocated_cost"]')
        print(f'Vehicle fuel totals after return: net_litres={net_litres}, net_allocated_cost={net_value}')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_fuel_only_retry1/automation_output/20261026_131831_776e86b6ba00/mobile_vehicle_fuel_totals_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print(f'RESULT fuel_issue_id={fuel_issue_id}')
        print('FUEL_UI_FLOW_SUCCESS')

    except Exception as e:
        print(f'FUEL_UI_FLOW_FAILED: {str(e)}')
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    issue_reference = "PHAUD130-FUEL-UI"
    expected_site_text = "PHAUD124"
    expected_vehicle_id = "572bdec3-5d30-45cf-880b-2aab3aa29105"
    created_or_found_source = False

    async def login_if_needed():
        if await page.locator('[data-testid="login-form"]').count() > 0:
            print("Step login: login form present")
            await page.fill('[data-testid="login-company-code"]', 'XX0000')
            await page.fill('[data-testid="login-phone"]', '1')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1200)
            print("Step login: submit clicked")
        else:
            print("Step login: already authenticated")

    async def open_register_and_wait():
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/vehicle-fuel', wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=15000)
        print('Step register: opened vehicle fuel page')

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print('Viewport set: 1920x800 before navigation')
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com', wait_until='domcontentloaded')
        await page.wait_for_timeout(800)

        await login_if_needed()
        await page.wait_for_timeout(1200)

        # Register pre-check for existing voucher reference
        await open_register_and_wait()

        body_text = await page.locator('body').inner_text()
        ref_exists = issue_reference in body_text
        print(f"Step register precheck: reference exists={ref_exists}")

        if not ref_exists:
            print('Step issue: reference not found, creating source issue via UI')
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new?usage=vehicle_fuel', wait_until='domcontentloaded')
            await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=15000)
            await page.wait_for_timeout(1200)

            await page.fill('[data-testid="consume-date"]', '2029-06-05')
            print('Step issue: date set')

            await page.click('[data-testid="consume-site"]', force=True)
            await page.wait_for_timeout(350)
            site_option = page.get_by_role('option', name='PHAUD124 Site')
            if await site_option.count() > 0:
                await site_option.first.click(force=True)
                print('Step issue: selected site PHAUD124 Site')
            else:
                await page.get_by_role('option', name='PHAUD124 Site').click(force=True)
                print('Step issue: selected site via fallback role option')
            await page.wait_for_timeout(900)

            await page.click('[data-testid="consume-vehicle-trigger"]', force=True)
            await page.wait_for_timeout(350)
            await page.fill('[data-testid="consume-vehicle-search"]', 'PHAUD124')
            await page.wait_for_timeout(800)
            vehicle_option = page.locator(f'[data-testid="consume-vehicle-option-{expected_vehicle_id}"]')
            await vehicle_option.first.click(force=True)
            print('Step issue: vehicle selected')

            await page.fill('[data-testid="consume-fuel-reference"]', issue_reference)
            print('Step issue: reference filled')

            await page.click('[data-testid="consume-fuel-stock-0-trigger"]', force=True)
            await page.wait_for_timeout(350)
            await page.fill('[data-testid="consume-fuel-stock-0-search"]', 'diesel')
            await page.wait_for_timeout(1000)

            all_options = page.locator('[data-testid^="consume-fuel-stock-0-option-"]')
            option_count = await all_options.count()
            print(f'Step issue: fuel stock option count after diesel search={option_count}')
            if option_count == 0:
                raise Exception('No fuel stock options rendered for diesel search on consume-fuel-stock-0')

            target_option = page.locator('[data-testid^="consume-fuel-stock-0-option-"]', has_text='PHAUD124')
            if await target_option.count() > 0:
                await target_option.first.click(force=True)
                print('Step issue: selected PHAUD124 scoped fuel stock option')
            else:
                await all_options.first.click(force=True)
                print('Step issue: selected first available fuel stock option (PHAUD124 not text-matched)')

            await page.wait_for_timeout(900)

            unit_val = await page.input_value('[data-testid="consume-unit-0"]')
            src_loc_val = await page.input_value('[data-testid="consume-source-stage-0"]')
            print(f"Step issue readonly bind: unit='{unit_val}' source='{src_loc_val}'")

            await page.fill('[data-testid="consume-qty-0"]', '1')
            await page.wait_for_timeout(300)

            await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_desktop/automation_output/20261026_153857_eb0380e5b80a/desktop_source_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
            print('Captured desktop source screenshot')

            await page.click('[data-testid="submit-consumption"]', force=True)
            await page.wait_for_timeout(2000)

            # Expect redirect to return page
            await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=20000)
            created_or_found_source = True
            print('Step issue submit: consumption created and redirected to return page')
        else:
            print('Step issue: existing reference found; navigating register entry to return page')
            # open first matching source/return link near the reference
            ref_locator = page.get_by_text(issue_reference, exact=False)
            await ref_locator.first.wait_for(timeout=8000)
            row = ref_locator.first.locator('xpath=ancestor::*[@data-testid][1]')
            link_in_row = row.locator('a[data-testid^="fuel-source-"]')
            if await link_in_row.count() == 0:
                link_in_row = page.locator('a[data-testid^="fuel-source-"]', has_text='Issue / returns')
            await link_in_row.first.click(force=True)
            await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=20000)
            created_or_found_source = True
            print('Step issue: opened existing source return page')

        # Return flow (only if page loaded)
        if created_or_found_source:
            await page.wait_for_timeout(800)
            issue_returnable = await page.locator('[data-testid="issue-returnable-0"]').inner_text()
            print(f"Step return: returnable line text='{issue_returnable}'")

            if 'Returnable 0' not in issue_returnable and 'Returnable 0.0' not in issue_returnable:
                await page.fill('[data-testid="issue-return-qty-0"]', '1')
                await page.fill('[data-testid="consumption-return-date"]', '2029-06-06')
                await page.fill('[data-testid="consumption-return-reason"]', 'Unused fuel return')
                await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_desktop/automation_output/20261026_153857_eb0380e5b80a/desktop_return_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
                print('Captured desktop return screenshot')
                await page.click('[data-testid="consumption-return-save"]', force=True)
                await page.wait_for_timeout(2200)
                print('Step return: submitted 1L return')
            else:
                await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_desktop/automation_output/20261026_153857_eb0380e5b80a/desktop_return_existing_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
                print('Step return: already returned previously; captured return state screenshot')

        # Register verification
        await open_register_and_wait()
        await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_desktop/automation_output/20261026_153857_eb0380e5b80a/desktop_register_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print('Captured desktop register screenshot')

        issued = await page.locator('[data-testid="fuel-total-issued_litres"]').inner_text()
        returned = await page.locator('[data-testid="fuel-total-returned_litres"]').inner_text()
        net = await page.locator('[data-testid="fuel-total-net_litres"]').inner_text()
        net_cost = await page.locator('[data-testid="fuel-total-net_allocated_cost"]').inner_text()
        print(f"Register totals: issued={issued}, returned={returned}, net={net}, cost={net_cost}")

        # check for reference visibility
        body_after = await page.locator('body').inner_text()
        print(f"Reference visible in register now={issue_reference in body_after}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print('Desktop targeted flow completed')
    except Exception as e:
        print(f"Desktop targeted flow failed: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

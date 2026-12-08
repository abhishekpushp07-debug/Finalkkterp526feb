async def run_test(page, output_dir, page_url):
    import re

    SITE_ID = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
    BANK_ID = "9d866707-c163-4030-9a3b-cb78f03bbcc1"
    VEHICLE_ID = "572bdec3-5d30-45cf-880b-2aab3aa29105"
    ITEM_NAME = "PHAUD124 Diesel"

    receipt_id = None
    fuel_issue_id = None

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        print("Step 1: Desktop login")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print("Login success")

        print("Step 2: Create desktop receipt with exact bank option")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/receipts/new', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="receipt-form-page"]', timeout=15000)

        await page.fill('[data-testid="receipt-date"]', '2029-05-01')
        await page.click('[data-testid="receipt-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.click(f'[role="option"][data-value="{SITE_ID}"]', force=True)

        await page.fill('[data-testid="receipt-ra-bill"]', 'PHAUD125-UI-RECEIPT')
        await page.fill('[data-testid="receipt-gross"]', '100')
        await page.fill('[data-testid="receipt-tds"]', '0')
        await page.fill('[data-testid="receipt-gst"]', '0')
        await page.fill('[data-testid="receipt-retention"]', '10')
        await page.fill('[data-testid="receipt-other"]', '0')
        await page.select_option('[data-testid="receipt-retention-basis"]', 'deferred')
        await page.fill('[data-testid="receipt-cheque"]', 'PHAUD125-UI-REF')

        await page.click('[data-testid="receipt-bank"]', force=True)
        await page.wait_for_timeout(250)
        await page.click(f'[data-testid="receipt-bank-option-{BANK_ID}"]', force=True)

        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/desktop_receipt_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_url('**/receipts/*', timeout=20000)
        receipt_url = page.url
        receipt_id = receipt_url.rstrip('/').split('/')[-1]
        print(f"Created receipt_id={receipt_id}")

        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=15000)
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/desktop_receipt_detail_created_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 3: Verify original through 30s countdown")
        await page.click('[data-testid="receipt-review"]', force=True)
        await page.wait_for_selector('[data-testid="approve-btn"]', timeout=10000)

        # pre-unlock assertions
        approve_disabled_pre = await page.is_disabled('[data-testid="approve-btn"]')
        checkbox_count_pre = await page.locator('[data-testid="confirm-checkbox"]').count()
        print(f"Pre-unlock: approve_disabled={approve_disabled_pre}, checkbox_count={checkbox_count_pre}")

        # wait until checkbox appears after countdown
        await page.wait_for_selector('[data-testid="confirm-checkbox"]', timeout=40000)
        approve_disabled_mid = await page.is_disabled('[data-testid="approve-btn"]')
        print(f"Post-countdown before checkbox tick: approve_disabled={approve_disabled_mid}")

        await page.check('[data-testid="confirm-checkbox"]', force=True)
        await page.click('[data-testid="approve-btn"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="approve-btn"]', state='detached', timeout=10000)
        print("Review approved successfully")

        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/desktop_receipt_post_review_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 4: Mobile settlement/reversal flow")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/receipts/{receipt_id}', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=15000)
        await page.fill('[data-testid="receipt-as-of"]', '2029-05-02')

        await page.click('[data-testid="receipt-open-settlement"]', force=True)
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)

        # invalid first to verify error + save still visible
        await page.fill('[data-testid="receipt-action-date"]', '2029-05-02')
        await page.fill('[data-testid="receipt-action-amount"]', '11')
        await page.select_option('[data-testid="receipt-action-bank"]', BANK_ID)
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD125-SETTLE-INVALID')
        await page.fill('[data-testid="receipt-action-reason"]', 'Invalid attempt to verify modal error')
        await page.click('[data-testid="receipt-action-save"]', force=True)
        await page.wait_for_timeout(1200)
        err_visible = await page.locator('[data-testid="receipt-action-error"]').count()
        save_visible = await page.locator('[data-testid="receipt-action-save"]').count()
        print(f"Invalid-state modal check: error_visible={err_visible}, save_visible={save_visible}")

        await page.fill('[data-testid="receipt-action-amount"]', '10')
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD125-SETTLE-M1')
        await page.fill('[data-testid="receipt-action-reason"]', 'Retention collected via mobile')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/mobile_settlement_modal_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="receipt-action-save"]', force=True)
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', state='detached', timeout=15000)
        print("Settlement saved")

        # reverse settlement event (first available reverse-event button)
        reverse_btn = page.locator('[data-testid^="receipt-reverse-event-"]').first
        await reverse_btn.wait_for(timeout=15000)
        await reverse_btn.click(force=True)
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-05-03')
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD125-SETTLE-REV-M1')
        await page.fill('[data-testid="receipt-action-reason"]', 'Reverse settlement via mobile')
        await page.click('[data-testid="receipt-action-save"]', force=True)
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', state='detached', timeout=15000)
        print("Settlement reversal saved")

        # reverse original
        await page.click('[data-testid="receipt-open-reversal"]', force=True)
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-05-04')
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD125-ORIG-REV-M1')
        await page.fill('[data-testid="receipt-action-reason"]', 'Reverse original via mobile')
        await page.click('[data-testid="receipt-action-save"]', force=True)
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', state='detached', timeout=15000)
        print("Original reversal saved")

        await page.fill('[data-testid="receipt-as-of"]', '2029-05-04')
        await page.wait_for_timeout(1200)
        status_text = await page.inner_text('[data-testid="receipt-position-status"]')
        cash_text = await page.inner_text('[data-testid="receipt-balance-cash"]')
        rev_text = await page.inner_text('[data-testid="receipt-balance-revenue"]')
        exp_text = await page.inner_text('[data-testid="receipt-balance-expense"]')
        print(f"Final receipt status={status_text}; cash={cash_text}; revenue={rev_text}; expense={exp_text}")
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/mobile_receipt_final_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 5: Desktop fuel issue create")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new?usage=vehicle_fuel', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=15000)

        await page.fill('[data-testid="consume-date"]', '2029-05-05')
        await page.click('[data-testid="consume-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.click(f'[role="option"][data-value="{SITE_ID}"]', force=True)

        await page.click('[data-testid="consume-vehicle-trigger"]', force=True)
        await page.wait_for_selector('[data-testid="consume-vehicle-search"]', timeout=10000)
        await page.fill('[data-testid="consume-vehicle-search"]', VEHICLE_ID)
        await page.wait_for_timeout(500)
        await page.click(f'[data-testid="consume-vehicle-option-{VEHICLE_ID}"]', force=True)

        await page.fill('[data-testid="consume-fuel-reference"]', 'PHAUD125-FUEL-UI')

        # Select item by searching known fuel item name
        await page.click('text=Search items...', force=True)
        await page.wait_for_selector('input[placeholder="Type to search..."]', timeout=10000)
        await page.fill('input[placeholder="Type to search..."]', ITEM_NAME)
        await page.wait_for_timeout(800)
        await page.click(f'text={ITEM_NAME}', force=True)

        await page.fill('[data-testid="consume-qty-0"]', '1')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/desktop_fuel_issue_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="submit-consumption"]', force=True)

        await page.wait_for_url('**/inventory/consumptions/*/return', timeout=20000)
        fuel_url = page.url
        m = re.search(r'/inventory/consumptions/([^/]+)/return', fuel_url)
        if m:
            fuel_issue_id = m.group(1)
        print(f"Created fuel issue id={fuel_issue_id}")
        await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=15000)
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/desktop_fuel_detail_created_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        print("Step 6: Mobile fuel full return")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.fill('[data-testid="issue-return-qty-0"]', '1')
        await page.fill('[data-testid="consumption-return-date"]', '2029-05-06')
        await page.fill('[data-testid="consumption-return-reason"]', 'PHAUD125 mobile fuel return full quantity')
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/mobile_fuel_return_form_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="consumption-return-save"]', force=True)
        await page.wait_for_timeout(1800)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/vehicle-fuel', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="vehicle-fuel-page"]', timeout=15000)
        await page.click('[data-testid="fuel-filter-vehicle-trigger"]', force=True)
        await page.wait_for_selector('[data-testid="fuel-filter-vehicle-search"]', timeout=10000)
        await page.fill('[data-testid="fuel-filter-vehicle-search"]', VEHICLE_ID)
        await page.wait_for_timeout(500)
        await page.click(f'[data-testid="fuel-filter-vehicle-option-{VEHICLE_ID}"]', force=True)
        await page.wait_for_timeout(1500)

        net_litres = await page.inner_text('[data-testid="fuel-total-net_litres"]')
        net_value = await page.inner_text('[data-testid="fuel-total-net_allocated_cost"]')
        print(f"Vehicle fuel totals: net_litres={net_litres}, net_allocated_cost={net_value}")
        await page.screenshot(path='/app/test_reports/artifacts_iter125_ui/automation_output/20261026_131405_452e4a9c77ad/mobile_vehicle_fuel_totals_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print(f"RESULT receipt_id={receipt_id} fuel_issue_id={fuel_issue_id}")
        print("UI_FLOW_SUCCESS")

    except Exception as e:
        print(f"UI_FLOW_FAILED: {str(e)}")
        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

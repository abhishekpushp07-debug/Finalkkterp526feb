async def run_test(page, output_dir, page_url):
    import re
    from datetime import datetime

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    site_id = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
    bank_id = "9d866707-c163-4030-9a3b-cb78f03bbcc1"
    item_id = "d1b98c72-4c41-4ac0-8511-c978248091b3"
    vehicle_id = "572bdec3-5d30-45cf-880b-2aab3aa29105"

    receipt_id = None
    consumption_id = None
    voucher_ref = f"PHAUD130-VOUCHER-{datetime.utcnow().strftime('%H%M%S')}"


    def parse_money(txt: str) -> float:
        cleaned = re.sub(r"[^0-9.\-]", "", txt or "")
        try:
            return float(cleaned) if cleaned else 0.0
        except Exception:
            return 0.0

    async def check_overflow(label: str):
        ov = await page.evaluate("""() => {
          const de = document.documentElement;
          return {
            body_scroll_w: document.body ? document.body.scrollWidth : 0,
            doc_client_w: de.clientWidth,
            body_overflow: (document.body ? document.body.scrollWidth : 0) > de.clientWidth,
            doc_overflow: de.scrollWidth > de.clientWidth
          };
        }""")
        print(f"OVERFLOW {label}: {ov}")

    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # Login
        print("STEP 1: Login")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]')
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("PASS: Login")

        # Resolve site name for deterministic UI selection
        site_name = await page.evaluate(f"""async () => {{
          const token = localStorage.getItem('token');
          const res = await fetch('/api/sites', {{ headers: {{ Authorization: `Bearer ${{token}}` }} }});
          if (!res.ok) return '';
          const data = await res.json();
          const rows = data.sites || [];
          const row = rows.find(s => s.id === '{site_id}');
          return row ? row.name : '';
        }}""")
        print(f"Resolved site name: {site_name}")

        if not site_name:
          raise Exception('Required site id not available for logged user')

        # Receipt create
        print("STEP 2: Create receipt")
        await page.goto(f"{base_url}/receipts/new")
        await page.wait_for_selector('[data-testid="receipt-form-page"]', timeout=20000)
        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/desktop_receipt_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await check_overflow('receipt_form_desktop')

        await page.fill('[data-testid="receipt-date"]', '2029-06-01')
        await page.click('[data-testid="receipt-site"]')
        await page.wait_for_timeout(300)
        await page.get_by_role('option', name=site_name, exact=True).click()

        await page.fill('[data-testid="receipt-ra-bill"]', 'PHAUD130 UI receipt')
        await page.fill('[data-testid="receipt-gross"]', '10')
        await page.fill('[data-testid="receipt-retention"]', '10')
        await page.fill('[data-testid="receipt-cheque"]', 'PHAUD130-REC-REF-01')

        await page.click('[data-testid="receipt-bank"]')
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="receipt-bank-option-{bank_id}"]')

        await page.fill('[data-testid="receipt-remarks"]', 'PHAUD130 UI correction loop')
        await page.click('[data-testid="submit-receipt-btn"]')
        await page.wait_for_url('**/receipts/**', timeout=30000)
        m = re.search(r'/receipts/([a-f0-9\-]+)$', page.url)
        receipt_id = m.group(1) if m else None
        print(f"PASS: Receipt created id={receipt_id}")

        await page.wait_for_selector('[data-testid="receipt-detail-page"]', timeout=20000)
        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/desktop_receipt_detail_created_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Verify popup
        print("STEP 3: Review verify popup")
        await page.click('[data-testid="receipt-review"]')
        await page.wait_for_selector('[data-testid="popup-entry-no"]', timeout=10000)
        await page.wait_for_timeout(31000)
        await page.click('[data-testid="confirm-checkbox"]')
        await page.click('[data-testid="approve-btn"]')
        await page.wait_for_timeout(2500)
        print("PASS: Receipt verified")

        # Mobile settlement
        print("STEP 4: Mobile settlement")
        await page.fill('[data-testid="receipt-as-of"]', '2029-06-02')
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(500)
        await page.click('[data-testid="receipt-open-settlement"]')
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-06-02')
        await page.select_option('[data-testid="receipt-action-component"]', 'retention')
        await page.select_option('[data-testid="receipt-action-kind"]', 'collection')
        await page.fill('[data-testid="receipt-action-amount"]', '10')
        await page.select_option('[data-testid="receipt-action-bank"]', bank_id)
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD130-COLLECT-MOBILE')
        await page.fill('[data-testid="receipt-action-reason"]', 'Retention collected via mobile UI')
        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/mobile_receipt_settlement_dialog_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        await check_overflow('receipt_settlement_mobile')
        await page.click('[data-testid="receipt-action-save"]')
        await page.wait_for_timeout(2200)

        # Reverse actions
        print("STEP 5: Reverse settlement and original")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(400)
        await page.locator('[data-testid^="receipt-reverse-event-"]').first.click()
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-06-03')
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD130-COLLECT-REV')
        await page.fill('[data-testid="receipt-action-reason"]', 'Reverse settlement loop')
        await page.click('[data-testid="receipt-action-save"]')
        await page.wait_for_timeout(2200)

        await page.click('[data-testid="receipt-open-reversal"]')
        await page.wait_for_selector('[data-testid="receipt-action-dialog"]', timeout=10000)
        await page.fill('[data-testid="receipt-action-date"]', '2029-06-04')
        await page.fill('[data-testid="receipt-action-reference"]', 'PHAUD130-ORIG-REV')
        await page.fill('[data-testid="receipt-action-reason"]', 'Reverse original loop')
        await page.click('[data-testid="receipt-action-save"]')
        await page.wait_for_timeout(2500)

        await page.fill('[data-testid="receipt-as-of"]', '2029-06-04')
        await page.wait_for_timeout(1200)
        status_txt = (await page.locator('[data-testid="receipt-position-status"]').text_content() or '').strip().lower()
        cash_txt = await page.locator('[data-testid="receipt-balance-cash"]').text_content()
        rev_txt = await page.locator('[data-testid="receipt-balance-revenue"]').text_content()
        ret_txt = await page.locator('[data-testid="receipt-balance-retention"]').text_content()
        print(f"Receipt final => status={status_txt}, cash={cash_txt}, revenue={rev_txt}, retention={ret_txt}")

        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/desktop_receipt_detail_final_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await check_overflow('receipt_detail_final_desktop')

        # Fuel flow
        print("STEP 6: Fuel issue + return")
        await page.goto(f"{base_url}/inventory/consumption/new?usage=vehicle_fuel")
        await page.wait_for_selector('[data-testid="consumption-form-page"]', timeout=20000)

        await page.fill('[data-testid="consume-date"]', '2029-06-05')
        await page.click('[data-testid="consume-site"]')
        await page.wait_for_timeout(300)
        await page.get_by_role('option', name=site_name, exact=True).click()

        await page.click('[data-testid="consume-vehicle-trigger"]')
        await page.wait_for_selector('[data-testid="consume-vehicle-dropdown"]', timeout=10000)
        await page.click(f'[data-testid="consume-vehicle-option-{vehicle_id}"]')

        await page.fill('[data-testid="consume-fuel-reference"]', voucher_ref)

        item_name = await page.evaluate(f"""async () => {{
          const token = localStorage.getItem('token');
          const res = await fetch('/api/inventory/stock?site_id={site_id}', {{ headers: {{ Authorization: `Bearer ${{token}}` }} }});
          if (!res.ok) return '';
          const data = await res.json();
          const row = (data.stock || []).find(r => r.item_id === '{item_id}');
          return row ? row.item_name : '';
        }}""")
        if not item_name:
          raise Exception('Required fuel stock item not available in selected site stock')

        await page.locator('div').filter(has_text='Search items...').first.click()
        await page.wait_for_timeout(350)
        await page.locator('input[placeholder="Type to search..."]').first.fill(item_name)
        await page.wait_for_timeout(1000)
        await page.locator(f'text={item_name}').first.click()

        await page.fill('[data-testid="consume-qty-0"]', '1')
        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/desktop_fuel_issue_form_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await page.click('[data-testid="submit-consumption"]')

        await page.wait_for_url('**/inventory/consumptions/**/return', timeout=30000)
        m2 = re.search(r'/inventory/consumptions/([a-f0-9\-]+)/return', page.url)
        consumption_id = m2.group(1) if m2 else None
        print(f"PASS: Consumption issue created id={consumption_id}")

        await page.wait_for_selector('[data-testid="consumption-detail-page"]', timeout=20000)
        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/desktop_consumption_detail_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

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
        await page.fill('[data-testid="fuel-filter-from"]', '2029-06-01')
        await page.fill('[data-testid="fuel-filter-to"]', '2029-06-30')
        await page.wait_for_timeout(2000)

        net_l_txt = await page.locator('[data-testid="fuel-total-net_litres"]').text_content()
        net_v_txt = await page.locator('[data-testid="fuel-total-net_allocated_cost"]').text_content()
        print(f"Fuel totals => net litres={net_l_txt}, net allocated={net_v_txt}")

        await page.screenshot(path='/app/test_reports/artifacts_iter130_ui_retry1/automation_output/20261026_151157_507bfefebd07/desktop_vehicle_fuel_register_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        await check_overflow('vehicle_fuel_register_desktop')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print(f"FINAL_IDS receipt_id={receipt_id} consumption_id={consumption_id} bank_id={bank_id} vehicle_id={vehicle_id} item_id={item_id} voucher_ref={voucher_ref}")

    except Exception as e:
        print(f"FAIL: UI loop failed: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

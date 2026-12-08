async def run_test(page, output_dir, page_url):
    challan_id = "96f1d8fd-01a5-4ebf-b167-dcb7ef14b603"

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print("Step 2: Login submitted")

        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans/{challan_id}")
        await page.wait_for_timeout(1800)
        if await page.locator('[data-testid="approve-challan-btn"]').count() > 0:
            await page.click('[data-testid="approve-challan-btn"]', force=True)
            await page.wait_for_timeout(2500)
            print("Step 3: Approved diagnostic challan")
        else:
            print("Step 3: Approve button not shown (already approved/converted)")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans")
        await page.wait_for_selector('[data-testid="challans-page"]', timeout=15000)
        await page.wait_for_timeout(2000)

        list_btn = f'[data-testid="convert-challan-{challan_id}"]'
        await page.wait_for_selector(list_btn, timeout=15000)
        await page.click(list_btn, force=True)
        await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
        await page.wait_for_timeout(400)
        print("Step 4: List dialog opened")

        await page.click('[data-testid="conversion-cancel-button"]', force=True)
        await page.wait_for_timeout(1000)
        print("Step 5: List dialog cancel passed")

        await page.click(list_btn, force=True)
        await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
        await page.fill('[data-testid="conversion-bill-date"]', '2026-01-18')
        await page.fill('[data-testid="conversion-due-date"]', '2026-01-17')
        await page.click('[data-testid="conversion-submit-button"]', force=True)
        await page.wait_for_timeout(800)
        err_visible = await page.locator('[data-testid="conversion-error"]').count() > 0
        print(f"Step 6: Invalid due-date handled; error visible={err_visible}")
        await page.click('[data-testid="conversion-cancel-button"]', force=True)
        await page.wait_for_timeout(1000)

        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans/{challan_id}")
        await page.wait_for_selector('[data-testid="challan-no"]', timeout=15000)
        await page.click('[data-testid="convert-challan-btn"]', force=True)
        await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
        await page.wait_for_timeout(400)
        print("Step 7: Detail dialog opened")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(400)

        overlay_count = await page.locator('[data-testid="challan-conversion-dialog-overlay"]').count()
        close_count = await page.locator('[data-testid="challan-conversion-dialog-close"]').count()
        cancel_count = await page.locator('[data-testid="conversion-cancel-button"]').count()
        print(f"Step 8: Mobile dialog checks overlay={overlay_count}, close={close_count}, cancel={cancel_count}")

        overflow = await page.evaluate("""() => {
          const doc = document.documentElement;
          return {
            body_overflow_x: document.body.scrollWidth > window.innerWidth,
            doc_overflow_x: doc.scrollWidth > window.innerWidth
          };
        }""")
        print(f"Step 9: Overflow check {overflow}")

        await page.screenshot(path="/app/test_reports/artifacts_iter109/ui_phase_c_xx/automation_output/20261025_220455_4c39305735ec/mobile_dialog_before_submit.jpeg", type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="challan-conversion-dialog-close"]', force=True)
        await page.wait_for_timeout(700)
        await page.click('[data-testid="convert-challan-btn"]', force=True)
        await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
        await page.fill('[data-testid="conversion-bill-date"]', '2026-01-18')
        await page.fill('[data-testid="conversion-due-date"]', '2026-01-31')
        await page.click('[data-testid="conversion-submit-button"]', force=True)
        await page.wait_for_timeout(2800)
        print("Step 10: Submitted detail conversion")

        status_text = await page.locator('text=converted').count()
        convert_btn_left = await page.locator('[data-testid="convert-challan-btn"]').count()
        print(f"Step 11: Post-submit status converted_count={status_text}, convert_button_count={convert_btn_left}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("SUCCESS: UI flow completed")
    except Exception as e:
        print(f"FAIL: UI flow failed: {str(e)}")

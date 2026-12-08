async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Step 2: Login form visible")

        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        print("Step 3: Login submitted")

        await page.wait_for_timeout(1500)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=20000)
        print("Step 4: Opening balances page loaded")

        await page.screenshot(path='/app/test_reports/artifacts_iter169_ui_opening/automation_output/20261027_212317_c15ad4b5e5d3/openings_desktop.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 5: Desktop opening page screenshot captured")

        heading = await page.locator('[data-testid="opening-balances-heading"]').text_content()
        print(f"Step 6: Heading found: {heading}")

        review_buttons = page.locator('[data-testid^="opening-review-"]')
        review_count = await review_buttons.count()
        print(f"Step 7: Found review buttons: {review_count}")

        specialised_found = False
        max_try = review_count if review_count < 8 else 8
        for i in range(max_try):
            try:
                await review_buttons.nth(i).click(force=True)
                await page.wait_for_timeout(500)
                dialog_visible = await page.locator('[data-testid="opening-review-content"]').is_visible()
                if not dialog_visible:
                    continue

                name_txt = await page.locator('[data-testid="opening-review-name"]').text_content()
                print(f"Step 8.{i+1}: Opened review dialog for {name_txt}")

                spec_section = page.locator('[data-testid="specialised-opening-settlement"]')
                if await spec_section.count() > 0 and await spec_section.first.is_visible():
                    specialised_found = True
                    as_of = await page.locator('[data-testid="opening-position-as-of"]').text_content()
                    print(f"Step 9: Specialized settlement section visible: {as_of}")

                    has_action = await page.locator('[data-testid="opening-settlement-action"]').is_visible()
                    has_amount = await page.locator('[data-testid="opening-settlement-amount"]').is_visible()
                    has_bank = await page.locator('[data-testid="opening-settlement-bank-select"]').is_visible()
                    has_submit = await page.locator('[data-testid="opening-settlement-submit"]').is_visible()
                    print(f"Step 10: Form fields visible action={has_action}, amount={has_amount}, bank={has_bank}, submit={has_submit}")
                    break

                await page.keyboard.press('Escape')
                await page.wait_for_timeout(300)
            except Exception as loop_err:
                print(f"Review iteration {i+1} failed: {str(loop_err)}")

        if not specialised_found:
            print("Step 11: Specialized settlement section not found in first reviewed entries")

        await page.keyboard.press('Escape')
        await page.wait_for_timeout(300)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(800)
        print("Step 12: Mobile viewport set")

        await page.screenshot(path='/app/test_reports/artifacts_iter169_ui_opening/automation_output/20261027_212317_c15ad4b5e5d3/openings_mobile.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 13: Mobile opening page screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI opening flow check completed")
    except Exception as e:
        print(f"UI opening flow failed: {str(e)}")

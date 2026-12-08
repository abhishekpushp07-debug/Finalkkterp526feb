async def run_test(page, output_dir, page_url):
    import asyncio

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(12000)
        print(f"Step 2: Logged in, current URL: {page.url}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/p2', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="p2-dashboard-page"]', timeout=15000)
        print("Step 3: P2 dashboard loaded")

        await page.click('[data-testid="new-deal-btn"]', force=True)
        await page.wait_for_selector('[data-testid="p2-create-form"]', timeout=12000)
        print("Step 4: New deal form opened")

        await page.fill('[data-testid="bill-amount"]', '20000')

        await page.click('[data-testid="commission-type"]', force=True)
        await page.wait_for_timeout(200)
        await page.click('text=Flat Amount', force=True)
        await page.fill('[data-testid="commission-rate"]', '15000')

        await page.click('[data-testid="party-select-trigger"]', force=True)
        await page.wait_for_selector('[data-testid="party-select-search"]', timeout=8000)
        await page.fill('[data-testid="party-select-search"]', 'PHAUD159')
        await page.wait_for_timeout(800)
        await page.click('button[data-testid^="party-select-option-"]', force=True)

        await page.fill('[data-testid="notes"]', 'PHAUD159-931bfb30-MAIN')

        net_preview = await page.locator('[data-testid="p2-preview-net"]').inner_text()
        print(f"Step 5: Net preview seen: {net_preview}")

        await page.click('[data-testid="submit-btn"]', force=True)
        await page.wait_for_timeout(3000)
        await page.wait_for_selector('[data-testid="p2-deal-detail"]', timeout=15000)
        print(f"Step 6: Deal saved and redirected: {page.url}")

        # First receipt 2000 bank
        await page.click('[data-testid="add-receipt-btn"]', force=True)
        await page.wait_for_selector('[data-testid="p2-receipt-form"]', timeout=8000)
        await page.fill('[data-testid="receipt-amount"]', '2000')

        await page.click('[data-testid="receipt-mode"]', force=True)
        await page.wait_for_timeout(200)
        await page.click('text=Bank', force=True)

        await page.select_option('[data-testid="p2-receipt-bank"]', '6a5fee23-ce78-476d-9091-d889fd3623bf')
        await page.fill('[data-testid="receipt-ref"]', 'PHAUD159-R1')
        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_timeout(2500)
        print("Step 7: First receipt submitted")

        await page.screenshot(path='/app/test_reports/artifacts_iter159_ui/automation_output/20261027_092809_a6e04324c644/p2_after_partial_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        status_after_first = await page.locator('[data-testid="p2-financial-status"]').inner_text()
        print(f"Step 8: Status after first receipt: {status_after_first}")

        # Second receipt 3000 upi
        await page.click('[data-testid="add-receipt-btn"]', force=True)
        await page.wait_for_selector('[data-testid="p2-receipt-form"]', timeout=8000)
        await page.fill('[data-testid="receipt-amount"]', '3000')

        await page.click('[data-testid="receipt-mode"]', force=True)
        await page.wait_for_timeout(200)
        await page.click('text=UPI', force=True)

        await page.select_option('[data-testid="p2-receipt-bank"]', '6a5fee23-ce78-476d-9091-d889fd3623bf')
        await page.fill('[data-testid="receipt-ref"]', 'PHAUD159-R2')
        await page.click('[data-testid="submit-receipt-btn"]', force=True)
        await page.wait_for_timeout(3500)
        print("Step 9: Second receipt submitted")

        status_after_second = await page.locator('[data-testid="p2-financial-status"]').inner_text()
        print(f"Step 10: Status after second receipt: {status_after_second}")

        await page.screenshot(path='/app/test_reports/artifacts_iter159_ui/automation_output/20261027_092809_a6e04324c644/p2_after_closed_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Mobile resize check after desktop interaction
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        overflow_after_resize = await page.evaluate('''() => ({
          sw: document.documentElement.scrollWidth,
          iw: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Step 11: Mobile resized overflow check: {overflow_after_resize}")
        await page.screenshot(path='/app/test_reports/artifacts_iter159_ui/automation_output/20261027_092809_a6e04324c644/p2_mobile_after_resize_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Fresh mobile load check
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/p2', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="p2-dashboard-page"]', timeout=15000)
        await page.wait_for_timeout(1000)
        overflow_fresh_mobile = await page.evaluate('''() => ({
          sw: document.documentElement.scrollWidth,
          iw: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })''')
        print(f"Step 12: Fresh mobile overflow check: {overflow_fresh_mobile}")
        await page.screenshot(path='/app/test_reports/artifacts_iter159_ui/automation_output/20261027_092809_a6e04324c644/p2_mobile_fresh_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI workflow test completed successfully")

    except Exception as e:
        print(f"UI workflow test failed: {str(e)}")
        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
        raise


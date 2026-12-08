async def run_test(page, output_dir, page_url):
    staff_party_id = "183306c7-abc7-4fa4-8d76-a3a11c8ffcec"
    site_id = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
    bank_id = "e4a77608-359d-494e-afac-ce03be4f1618"

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-page"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)

        await page.click('[data-testid="site-selector"]', force=True)
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="site-option-{site_id}"]', force=True)
        await page.wait_for_timeout(700)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/advances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="new-advance-btn"]', timeout=15000)
        await page.click('[data-testid="new-advance-btn"]', force=True)
        await page.wait_for_selector('[data-testid="advance-action-dialog"]', timeout=10000)

        await page.click('[data-testid="advance-staff-trigger"]', force=True)
        await page.wait_for_timeout(250)
        await page.fill('[data-testid="advance-staff-search"]', 'PHAUD117 UI Staff')
        await page.wait_for_timeout(300)
        await page.click(f'[data-testid="advance-staff-option-{staff_party_id}"]', force=True)

        await page.select_option('[data-testid="advance-site"]', site_id)
        await page.fill('[data-testid="advance-effective-date"]', '2027-03-15')
        await page.fill('[data-testid="advance-amount"]', '40')
        await page.select_option('[data-testid="advance-bank"]', bank_id)
        await page.fill('[data-testid="advance-remarks"]', 'PHAUD117-UI advance40 bank debug')

        current_staff = await page.locator('[data-testid="advance-staff-trigger"]').text_content()
        print(f"Debug selected staff trigger text: {current_staff}")

        await page.click('[data-testid="advance-save"]', force=True)
        await page.wait_for_timeout(1400)

        err_vis = await page.locator('[data-testid="advance-action-error"]').count()
        if err_vis > 0:
            err_text = await page.locator('[data-testid="advance-action-error"]').first.text_content()
            print(f"Debug advance dialog error: {err_text}")
        else:
            print('Debug no dialog error shown')

        still_open = await page.locator('[data-testid="advance-action-dialog"]').count()
        print(f"Debug dialog still open count={still_open}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
          print(f"Found error message: {error_text}")
        else:
          print('No error messages found on the page')

    except Exception as e:
        print(f'Debug flow failed: {str(e)}')

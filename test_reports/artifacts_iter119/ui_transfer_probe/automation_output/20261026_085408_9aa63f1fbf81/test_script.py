async def run_test(page, output_dir, page_url):
    try:
        print('Step 1: Set desktop viewport 1920x800')
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_timeout(500)

        print('Step 2: Login with XX0000 owner')
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('Login successful')

        print('Step 3: Open Roznamcha transfer page (desktop)')
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/roznamcha/transfer')
        await page.wait_for_selector('[data-testid="roznamcha-transfer-page"]', timeout=15000)

        print('Step 4: Probe selects and overflow on desktop')
        await page.click('[data-testid="from-wallet"]', force=True)
        await page.wait_for_timeout(200)
        await page.keyboard.press('Escape')
        await page.click('[data-testid="to-wallet"]', force=True)
        await page.wait_for_timeout(200)
        await page.keyboard.press('Escape')

        desktop_overflow = await page.evaluate("""() => ({
          has_horizontal_overflow: document.documentElement.scrollWidth > window.innerWidth,
          hidden_tabindex_nodes: document.querySelectorAll('[aria-hidden="true"][tabindex]').length,
          radix_hidden_select_nodes: document.querySelectorAll('[data-radix-select-content][aria-hidden="true"]').length
        })""")
        print(f"Desktop overflow probe: {desktop_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter119/ui_transfer_probe/automation_output/20261026_085408_9aa63f1fbf81/transfer_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print('Desktop screenshot captured')

        print('Step 5: Switch to mobile viewport 390x844 and recheck')
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/roznamcha/transfer')
        await page.wait_for_selector('[data-testid="roznamcha-transfer-page"]', timeout=15000)
        await page.wait_for_timeout(800)

        await page.click('[data-testid="from-wallet"]', force=True)
        await page.wait_for_timeout(200)
        await page.keyboard.press('Escape')

        mobile_overflow = await page.evaluate("""() => ({
          has_horizontal_overflow: document.documentElement.scrollWidth > window.innerWidth,
          body_overflow_x: getComputedStyle(document.body).overflowX,
          hidden_tabindex_nodes: document.querySelectorAll('[aria-hidden="true"][tabindex]').length
        })""")
        print(f"Mobile overflow probe: {mobile_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter119/ui_transfer_probe/automation_output/20261026_085408_9aa63f1fbf81/transfer_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print('Mobile screenshot captured')

        print('Step 6: Capture explicit error text sweep')
        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(', ');
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

        print('UI probe completed successfully')
    except Exception as e:
        print(f'UI probe failed: {str(e)}')

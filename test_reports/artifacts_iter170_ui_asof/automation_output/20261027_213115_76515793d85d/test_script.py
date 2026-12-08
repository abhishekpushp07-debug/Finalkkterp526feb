async def run_test(page, output_dir, page_url):
    import asyncio

    RETENTION_ID = "6c27a93d-c9f8-4018-b390-92adc9e11ea4"
    TAX_ID = "08a670b8-d6f1-42ea-ab34-ed89eac429b3"

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        print('Step 1: Logged in for as-of refresh check')

        # Retention
        await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances?source_id={RETENTION_ID}', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="specialised-opening-settlement"]', timeout=15000)
        await page.fill('[data-testid="opening-settlement-date"]', '2033-12-31')
        await page.wait_for_timeout(1200)
        held = await page.locator('[data-testid="opening-position-retention-held"]').text_content()
        payable = await page.locator('[data-testid="opening-position-payable-now"]').text_content()
        print(f'Step 2: Retention as-of values held={held}, payable={payable}')

        # Tax
        await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances?source_id={TAX_ID}', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="specialised-opening-settlement"]', timeout=15000)
        await page.fill('[data-testid="opening-settlement-date"]', '2033-12-31')
        await page.wait_for_timeout(1200)
        tax_due = await page.locator('[data-testid="opening-position-withholding-due"]').text_content()
        print(f'Step 3: Tax as-of value withholding_due={tax_due}')

        await page.screenshot(path='/app/test_reports/artifacts_iter170_ui_asof/automation_output/20261027_213115_76515793d85d/desktop_asof_refresh_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print('No error messages found on the page')

    except Exception as e:
        print(f'As-of refresh test failed: {str(e)}')


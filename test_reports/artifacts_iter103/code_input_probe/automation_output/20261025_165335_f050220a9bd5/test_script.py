async def run_test(page, output_dir, page_url):
    try:
        # Desktop probe
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="employee-signup-company-code"]', timeout=15000)

        await page.fill('[data-testid="employee-signup-company-code"]', 'TE7134')
        v1 = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Desktop direct fill value: {v1}')

        await page.fill('[data-testid="employee-signup-company-code"]', '')
        await page.type('[data-testid="employee-signup-company-code"]', 'te7134')
        v2 = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Desktop typed value: {v2}')

        await page.fill('[data-testid="employee-signup-company-code"]', '')
        await page.evaluate("""() => {
          const el = document.querySelector('[data-testid=\"employee-signup-company-code\"]');
          el.focus();
          const dt = new DataTransfer();
          dt.setData('text', '  te7134  ');
          const evt = new ClipboardEvent('paste', { clipboardData: dt, bubbles: true });
          el.dispatchEvent(evt);
        }""")
        await page.wait_for_timeout(300)
        v3 = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Desktop paste value: {v3}')

        # Mobile probe
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="employee-signup-company-code"]', timeout=15000)

        await page.fill('[data-testid="employee-signup-company-code"]', 'TE7134')
        mv1 = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Mobile direct fill value: {mv1}')

        await page.fill('[data-testid="employee-signup-company-code"]', '')
        await page.type('[data-testid="employee-signup-company-code"]', 'te7134')
        mv2 = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Mobile typed value: {mv2}')

        await page.screenshot(path='/app/test_reports/artifacts_iter103/code_input_probe/automation_output/20261025_165335_f050220a9bd5/code_probe_mobile.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f'Code input probe failed: {str(e)}')

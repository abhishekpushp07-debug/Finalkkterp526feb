async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="employee-signup-company-code"]', timeout=20000)
        await page.fill('[data-testid="employee-signup-company-code"]', 'TE7134')
        direct = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Live direct value: {direct}')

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
        pasted = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Live whitespace paste value: {pasted}')

        await page.screenshot(path='/app/test_reports/artifacts_iter103/live_optional/automation_output/20261025_165545_a8929eb83fae/live_employee_code_probe.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f'Live optional probe failed: {str(e)}')

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_selector('input[placeholder*="KKS524"], input[name="company_code"], input[data-testid="login-company-code"]', timeout=15000)
        await page.locator('input[data-testid="login-company-code"], input[name="company_code"], input[placeholder*="KKS524"]').first.fill('XX0000')
        await page.locator('input[data-testid="login-phone"], input[name="phone"], input[placeholder*="registered phone"]').first.fill('1')
        await page.locator('[data-testid="login-form-submit-button"], button:has-text("Sign In")').first.click(force=True)
        await page.wait_for_selector('[data-testid="dashboard-page"]', timeout=20000)
        await page.locator('[data-testid="nav-challans"]').first.click(force=True)
        await page.wait_for_timeout(1500)

        await page.screenshot(path='/app/test_reports/artifacts_iter110/ui_probe_xx/automation_output/20261025_222250_8e1bdb8f0973/challans_page.jpeg', type="jpeg", quality=40, full_page=False)

        testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid'))""")
        uniq = sorted(set(testids))
        conv_related = [t for t in uniq if 'challan' in t or 'convert' in t or 'conversion' in t or 'approve' in t or 'detail' in t or 'status' in t]
        print('CONV_RELATED_TESTIDS:', conv_related)

        rows_text = await page.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('tr')).slice(0, 25);
          return rows.map(r => r.innerText).join('\n---\n');
        }""")
        print('TABLE_ROWS_PREVIEW_START')
        print(rows_text[:4000])
        print('TABLE_ROWS_PREVIEW_END')

        error_text = await page.evaluate("""() => {
    const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
    return errorElements.map(el => el.textContent).join(", ");
    }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f'FAIL: challan probe failed: {str(e)}')

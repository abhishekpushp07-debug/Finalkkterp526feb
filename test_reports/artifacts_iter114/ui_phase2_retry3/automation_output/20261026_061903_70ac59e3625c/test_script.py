async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1800)

        token = await page.evaluate("""() => localStorage.getItem('token')""")
        if not token:
            raise Exception("Login blocked")

        data = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const auth = { Authorization: `Bearer ${token}` };
          const loansJson = await (await fetch('/api/loans-v2', { headers: auth })).json();
          const loans = loansJson.loans || [];
          const loan = loans.find(l => l.lender_party_id && (l.outstanding_amount || 0) > 200) || loans.find(l => l.lender_party_id);
          return {
            loanId: loan?.id || null,
            siteId: loan?.site_id || null,
            lenderPartyId: loan?.lender_party_id || null,
            lenderName: loan?.lender_display_name || loan?.lender_name || null
          };
        }""")
        if not data.get('loanId'):
            raise Exception('No loan fixture found')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_timeout(1200)

        overflow_desktop = await page.evaluate("""() => document.documentElement.scrollWidth > window.innerWidth + 1""")
        print(f"Desktop overflow flag: {overflow_desktop}")

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(300)
        await page.get_by_text('Loan Repayment', exact=True).click(force=True)
        await page.wait_for_timeout(350)

        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(300)
        await page.locator(f"[data-value='{data['siteId']}']").first.click(force=True)
        await page.wait_for_timeout(300)

        await page.click('[data-testid="payment-party-type"]', force=True)
        await page.wait_for_timeout(300)
        await page.get_by_text('Lender', exact=True).click(force=True)
        await page.wait_for_timeout(300)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(300)
        if data.get('lenderName'):
            await page.fill('[data-testid="payment-party-search"]', str(data['lenderName']))
            await page.wait_for_timeout(500)
        await page.click(f"[data-testid='payment-party-option-{data['lenderPartyId']}']", force=True)
        await page.wait_for_timeout(900)

        await page.locator('[data-testid^="loan-link-"]').first.click(force=True)
        await page.wait_for_timeout(450)

        await page.fill('[data-testid="loan-payment-principal"]', '1000')
        await page.fill('[data-testid="loan-payment-interest"]', '100')
        await page.wait_for_timeout(300)

        amount_value = await page.input_value('[data-testid="payment-amount"]')
        readonly = await page.locator('[data-testid="payment-amount"]').get_attribute('readonly')
        print(f"Amount after split: {amount_value}, readonly={readonly}")
        if amount_value not in ['1100', '1100.0', '1100.00']:
            raise Exception(f"Expected total 1100, got {amount_value}")

        await page.screenshot(path='/app/test_reports/artifacts_iter114/ui_phase2_retry3/automation_output/20261026_061903_70ac59e3625c/split_1100_desktop.jpeg', type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(2000)
        print(f"Post-save URL: {page.url}")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_timeout(1200)
        overflow_mobile = await page.evaluate("""() => document.documentElement.scrollWidth > window.innerWidth + 1""")
        print(f"Mobile overflow flag: {overflow_mobile}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI retry3 failed: {str(e)}")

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
            msg = await page.locator('text=Too many attempts').first.text_content()
            raise Exception(f"Login blocked: {msg}")
        print("Step 2: Logged in")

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
        print(f"Step 3: Using loan {data['loanId']}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_timeout(1200)

        overflow_desktop = await page.evaluate("""() => {
          const offenders = Array.from(document.querySelectorAll('*')).filter(el => el.scrollWidth - el.clientWidth > 2)
            .slice(0, 8).map(el => ({tag: el.tagName, cls: el.className, diff: el.scrollWidth - el.clientWidth}));
          return { hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1, offenders };
        }""")
        print(f"Step 4: Desktop overflow hasOverflow={overflow_desktop['hasOverflow']} offenders={overflow_desktop['offenders']}")

        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='loan_repayment']").first.click(force=True)
        await page.wait_for_timeout(250)

        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator(f"[data-value='{data['siteId']}']").first.click(force=True)
        await page.wait_for_timeout(250)

        await page.click('[data-testid="payment-party-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='lender']").first.click(force=True)
        await page.wait_for_timeout(250)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(250)
        if data.get('lenderName'):
            await page.fill('[data-testid="payment-party-search"]', str(data['lenderName']))
            await page.wait_for_timeout(400)
        await page.click(f"[data-testid='payment-party-option-{data['lenderPartyId']}']", force=True)
        await page.wait_for_timeout(700)

        await page.locator('[data-testid^="loan-link-"]').first.click(force=True)
        await page.wait_for_timeout(400)

        await page.fill('[data-testid="loan-payment-principal"]', '1000')
        await page.fill('[data-testid="loan-payment-interest"]', '100')
        await page.wait_for_timeout(300)

        amount_value = await page.input_value('[data-testid="payment-amount"]')
        readonly = await page.locator('[data-testid="payment-amount"]').get_attribute('readonly')
        if amount_value not in ['1100', '1100.0', '1100.00']:
            raise Exception(f"Expected total 1100, got {amount_value}")
        if readonly is None:
            raise Exception("Expected amount input to be readonly for linked loan")

        await page.screenshot(path='/app/test_reports/artifacts_iter114/ui_phase2_retry2/automation_output/20261026_061813_f1019a05abc5/split_1100_desktop.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 5: Captured split_1100 desktop screenshot')

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1700)
        if '/payments' not in page.url:
            raise Exception(f"Save did not redirect to payments list: {page.url}")
        print('Step 6: Loan split payment saved')

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_timeout(1200)
        await page.mouse.wheel(0, 1500)
        await page.wait_for_timeout(250)
        overflow_mobile = await page.evaluate("""() => {
          const offenders = Array.from(document.querySelectorAll('*')).filter(el => el.scrollWidth - el.clientWidth > 2)
            .slice(0, 8).map(el => ({tag: el.tagName, cls: el.className, diff: el.scrollWidth - el.clientWidth}));
          return { hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1, offenders };
        }""")
        print(f"Step 7: Mobile overflow hasOverflow={overflow_mobile['hasOverflow']} offenders={overflow_mobile['offenders']}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI retry2 failed: {str(e)}")

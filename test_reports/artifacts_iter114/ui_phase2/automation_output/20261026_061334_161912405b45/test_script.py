async def run_test(page, output_dir, page_url):
    try:
        # Desktop flow
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")
        await page.wait_for_timeout(400)

        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)

        # Check login error selector
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        token = await page.evaluate("""() => localStorage.getItem('token')""")
        if not token:
            raise Exception("Login token not found; auth likely failed")
        print("Step 2: Logged in successfully")

        # Collect dynamic IDs for stable selection
        data = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const auth = { Authorization: `Bearer ${token}` };

          const loansResp = await fetch('/api/loans-v2', { headers: auth });
          const loansJson = await loansResp.json();
          const loans = loansJson.loans || [];
          const loan = loans.find(l => l.lender_party_id && (l.outstanding_amount || 0) > 200) || loans.find(l => l.lender_party_id);

          const slipsResp = await fetch('/api/salary-v2/slips?payment_status=partial&limit=50', { headers: auth });
          const slipsJson = await slipsResp.json();
          const partialSlip = (slipsJson.slips || [])[0] || null;

          let staffPartyId = null;
          let staffName = null;
          if (partialSlip && partialSlip.staff_id) {
            const staffResp = await fetch(`/api/salary-v2/staff/${partialSlip.staff_id}`, { headers: auth });
            if (staffResp.ok) {
              const staffJson = await staffResp.json();
              staffPartyId = staffJson.staff?.masters_party_id || null;
              staffName = staffJson.staff?.name || partialSlip.staff_name || null;
            }
          }

          return {
            loanId: loan?.id || null,
            loanSiteId: loan?.site_id || null,
            lenderPartyId: loan?.lender_party_id || null,
            lenderName: loan?.lender_display_name || loan?.lender_name || null,
            staffPartyId,
            staffName,
          };
        }""")

        if not data.get('loanId') or not data.get('lenderPartyId'):
            raise Exception(f"No suitable lender loan found: {data}")
        print(f"Step 3: Found loan fixture {data['loanId']}")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_timeout(1200)

        # Desktop overflow check
        overflow_desktop = await page.evaluate("""() => {
          const offenders = Array.from(document.querySelectorAll('*')).filter(el => el.scrollWidth - el.clientWidth > 2)
            .slice(0, 12).map(el => ({tag: el.tagName, cls: el.className, diff: el.scrollWidth - el.clientWidth}));
          return { hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1, offenders };
        }""")
        print(f"Step 4: Desktop overflow: {JSON.stringify(overflow_desktop)}")

        # Loan payment type
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='loan_repayment']").first.click(force=True)
        await page.wait_for_timeout(300)

        # Site
        await page.click('[data-testid="payment-site"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator(f"[data-value='{data['loanSiteId'] or data['loanSiteId'] or ''}']").first.click(force=True)
        await page.wait_for_timeout(300)

        # Party type lender
        await page.click('[data-testid="payment-party-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='lender']").first.click(force=True)
        await page.wait_for_timeout(300)

        # Party select
        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(250)
        if data.get('lenderName'):
            await page.fill('[data-testid="payment-party-search"]', str(data['lenderName']))
            await page.wait_for_timeout(500)
        await page.click(f"[data-testid='payment-party-option-{data['lenderPartyId']}']", force=True)
        await page.wait_for_timeout(800)

        # Verify linked loan section appears
        await page.wait_for_selector('[data-testid="loan-link-section"]', timeout=6000)
        await page.locator('[data-testid^="loan-link-"]').first.click(force=True)
        await page.wait_for_timeout(500)

        # Verify change payment type clears selected party + linked source section
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='staff_salary']").first.click(force=True)
        await page.wait_for_timeout(500)

        trigger_text = await page.locator('[data-testid="payment-party-trigger"]').inner_text()
        loan_section_count = await page.locator('[data-testid="loan-link-section"]').count()
        if 'Search party' in trigger_text and loan_section_count == 0:
            print('Step 5: Payment type change cleared party/source as expected')
        else:
            raise Exception(f"Payment type change did not clear linked fields. trigger='{trigger_text}' sections={loan_section_count}")

        # Re-setup for loan split save
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='loan_repayment']").first.click(force=True)
        await page.wait_for_timeout(300)

        await page.click('[data-testid="payment-party-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='lender']").first.click(force=True)
        await page.wait_for_timeout(300)

        await page.click('[data-testid="payment-party-trigger"]', force=True)
        await page.wait_for_timeout(250)
        if data.get('lenderName'):
            await page.fill('[data-testid="payment-party-search"]', str(data['lenderName']))
            await page.wait_for_timeout(500)
        await page.click(f"[data-testid='payment-party-option-{data['lenderPartyId']}']", force=True)
        await page.wait_for_timeout(700)

        await page.locator('[data-testid^="loan-link-"]').first.click(force=True)
        await page.wait_for_timeout(500)

        await page.fill('[data-testid="loan-payment-principal"]', '1000')
        await page.fill('[data-testid="loan-payment-interest"]', '100')
        await page.wait_for_timeout(300)

        amount_value = await page.input_value('[data-testid="payment-amount"]')
        readonly = await page.locator('[data-testid="payment-amount"]').get_attribute('readonly')
        if amount_value in ['1100', '1100.0', '1100.00'] and readonly is not None:
            print('Step 6: Loan split auto-total 1100 and amount is readOnly')
        else:
            raise Exception(f"Loan split total/readonly mismatch amount={amount_value} readonly={readonly}")

        await page.screenshot(path='/app/test_reports/artifacts_iter114/ui_phase2/automation_output/20261026_061334_161912405b45/split_1100_desktop.jpeg', type="jpeg", quality=40, full_page=False)
        print('Step 7: Captured split 1100 desktop proof')

        await page.click('[data-testid="submit-payment-btn"]', force=True)
        await page.wait_for_timeout(1800)
        if '/payments' in page.url:
            print('Step 8: Loan split payment saved and redirected to payments list')
        else:
            raise Exception(f"Expected redirect to payments list, got {page.url}")

        # Salary inline rejection flow
        if data.get('staffPartyId'):
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
            await page.wait_for_timeout(1000)

            await page.click('[data-testid="payment-type"]', force=True)
            await page.wait_for_timeout(250)
            await page.locator("[data-value='staff_salary']").first.click(force=True)
            await page.wait_for_timeout(250)

            await page.click('[data-testid="payment-site"]', force=True)
            await page.wait_for_timeout(250)
            await page.locator(f"[data-value='{data['loanSiteId'] or ''}']").first.click(force=True)
            await page.wait_for_timeout(250)

            await page.click('[data-testid="payment-party-type"]', force=True)
            await page.wait_for_timeout(250)
            await page.locator("[data-value='staff']").first.click(force=True)
            await page.wait_for_timeout(250)

            await page.click('[data-testid="payment-party-trigger"]', force=True)
            await page.wait_for_timeout(250)
            if data.get('staffName'):
                await page.fill('[data-testid="payment-party-search"]', str(data['staffName']))
                await page.wait_for_timeout(500)
            await page.click(f"[data-testid='payment-party-option-{data['staffPartyId']}']", force=True)
            await page.wait_for_timeout(800)

            if await page.locator('[data-testid^="slip-link-"]').count() > 0:
                await page.locator('[data-testid^="slip-link-"]').first.click(force=True)
                await page.wait_for_timeout(300)
                await page.fill('[data-testid="payment-amount"]', '99999')
                await page.click('[data-testid="submit-payment-btn"]', force=True)
                await page.wait_for_timeout(1200)
                if await page.locator('[data-testid="payment-save-error"]').count() > 0:
                    err = await page.locator('[data-testid="payment-save-error"]').first.inner_text()
                    print(f"Step 9: Salary overpay inline error shown: {err}")
                else:
                    raise Exception('Salary overpay inline error not shown')
            else:
                print('Step 9: No pending salary slips found for inline rejection check')

        # Mobile viewport overflow check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new')
        await page.wait_for_timeout(1200)

        # Open dropdowns + scroll split section to stress overflow
        await page.click('[data-testid="payment-type"]', force=True)
        await page.wait_for_timeout(250)
        await page.locator("[data-value='loan_repayment']").first.click(force=True)
        await page.wait_for_timeout(250)
        await page.mouse.wheel(0, 1200)
        await page.wait_for_timeout(250)

        overflow_mobile = await page.evaluate("""() => {
          const offenders = Array.from(document.querySelectorAll('*')).filter(el => el.scrollWidth - el.clientWidth > 2)
            .slice(0, 12).map(el => ({tag: el.tagName, cls: el.className, diff: el.scrollWidth - el.clientWidth}));
          return { hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1, offenders };
        }""")
        print(f"Step 10: Mobile overflow: {JSON.stringify(overflow_mobile)}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI phase2 test failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    try:
        # Desktop flow: exact requested viewport
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set to 1920x800")
        await page.wait_for_timeout(600)

        # Login if needed
        try:
            if await page.locator('[data-testid="login-company-code"]').count() > 0:
                await page.fill('[data-testid="login-company-code"]', 'XX0000')
                await page.fill('[data-testid="login-phone"]', '1')
                await page.click('[data-testid="login-submit"]', force=True)
                await page.wait_for_timeout(1800)
                print("Step 2: Login submitted")
            else:
                print("Step 2: Login form not present, session likely active")
        except Exception as e:
            print(f"Step 2 warning: login interaction issue: {str(e)}")

        # Navigate directly to simple reports for deterministic selector coverage
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/simple', wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        print("Step 3: Opened /reports/simple")

        # Section -> People
        await page.wait_for_selector('[data-testid="section-people"]', timeout=10000)
        await page.click('[data-testid="section-people"]', force=True)
        await page.wait_for_timeout(1000)
        print("Step 4: Opened People section")

        # Report -> labour-subcontract
        await page.wait_for_selector('[data-testid="report-labour-subcontract"]', timeout=10000)
        await page.click('[data-testid="report-labour-subcontract"]', force=True)
        await page.wait_for_timeout(1500)
        print("Step 5: Opened labour-subcontract report")

        # Date toggle + apply for Feb 2028
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.wait_for_timeout(300)
        await page.fill('[data-testid="report-filter-from-date"]', '2028-02-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2028-02-29')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2600)
        print("Step 6: Applied Feb-2028 date filter")

        # Validate source report rendered and expected bridge values visible
        await page.wait_for_selector('[data-testid="supplier-source-report"]', timeout=10000)
        held_text = await page.locator('[data-testid="supplier-total-held-retention"]').first.text_content()
        tax_text = await page.locator('[data-testid="supplier-total-tax-due"]').first.text_content()
        print(f"Step 7: Held retention tile: {held_text}")
        print(f"Step 7: Tax due tile: {tax_text}")

        # Expanded source details + accessibility probes
        await page.click('[data-testid="supplier-invoices-0-open"]', force=True)
        await page.wait_for_timeout(400)
        await page.click('[data-testid="supplier-payments-0-open"]', force=True)
        await page.wait_for_timeout(400)
        print("Step 8: Expanded first invoice and payment source details")

        invoices_count = await page.locator('[data-testid="supplier-invoices-count"]').text_content()
        payments_count = await page.locator('[data-testid="supplier-payments-count"]').text_content()
        print(f"Step 9: Invoice count badge: {invoices_count}, payment count badge: {payments_count}")

        # Desktop overflow audit
        desktop_overflow = await page.evaluate("""() => {
          const offenders = [];
          const nodes = Array.from(document.querySelectorAll('*'));
          for (const el of nodes) {
            if (!el.className || typeof el.className !== 'string') continue;
            const cs = window.getComputedStyle(el);
            if (el.scrollWidth > el.clientWidth + 2 && cs.overflowX !== 'hidden') {
              offenders.push({className: el.className, testid: el.getAttribute('data-testid') || ''});
            }
          }
          return offenders.slice(0, 30);
        }""")
        print(f"Step 10: Desktop overflow offenders: {desktop_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter164_ui/automation_output/20261027_154037_65237f3a2e65/reports_labour_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 11: Captured desktop report screenshot")

        # Mobile verification after fresh-mobile navigation
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(250)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/simple', wait_until='domcontentloaded')
        await page.wait_for_timeout(1800)
        print("Step 12: Fresh mobile navigation to /reports/simple")

        # Reopen same flow in mobile
        await page.wait_for_selector('[data-testid="section-people"]', timeout=10000)
        await page.click('[data-testid="section-people"]', force=True)
        await page.wait_for_timeout(700)
        await page.click('[data-testid="report-labour-subcontract"]', force=True)
        await page.wait_for_timeout(1200)
        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.wait_for_timeout(300)
        await page.fill('[data-testid="report-filter-from-date"]', '2028-02-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2028-02-29')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2200)
        print("Step 13: Mobile date apply completed")

        mobile_overflow = await page.evaluate("""() => {
          const offenders = [];
          const nodes = Array.from(document.querySelectorAll('*'));
          for (const el of nodes) {
            if (!el.className || typeof el.className !== 'string') continue;
            const cs = window.getComputedStyle(el);
            if (el.scrollWidth > el.clientWidth + 2 && cs.overflowX !== 'hidden') {
              offenders.push({className: el.className, testid: el.getAttribute('data-testid') || ''});
            }
          }
          return offenders.slice(0, 40);
        }""")
        print(f"Step 14: Mobile overflow offenders: {mobile_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter164_ui/automation_output/20261027_154037_65237f3a2e65/reports_labour_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 15: Captured mobile report screenshot")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI flow completed")
    except Exception as e:
        print(f"UI flow failed: {str(e)}")

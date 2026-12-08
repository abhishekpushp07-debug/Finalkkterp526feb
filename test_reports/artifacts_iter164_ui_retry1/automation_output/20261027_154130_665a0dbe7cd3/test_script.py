async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_timeout(500)

        if await page.locator('[data-testid="login-company-code"]').count() > 0:
            await page.fill('[data-testid="login-company-code"]', 'XX0000')
            await page.fill('[data-testid="login-phone"]', '1')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1800)
            print("Step 2: Logged in")
        else:
            print("Step 2: Existing session used")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_timeout(1800)
        print("Step 3: Opened /reports")

        await page.wait_for_selector('[data-testid="section-people"]', timeout=12000)
        await page.click('[data-testid="section-people"]', force=True)
        await page.wait_for_timeout(900)
        print("Step 4: Opened People section")

        await page.wait_for_selector('[data-testid="report-labour-subcontract"]', timeout=12000)
        await page.click('[data-testid="report-labour-subcontract"]', force=True)
        await page.wait_for_timeout(1500)
        print("Step 5: Opened labour-subcontract report")

        await page.click('[data-testid="report-filter-date-toggle"]', force=True)
        await page.wait_for_timeout(250)
        await page.fill('[data-testid="report-filter-from-date"]', '2028-02-01')
        await page.fill('[data-testid="report-filter-to-date"]', '2028-02-29')
        await page.click('[data-testid="report-filter-apply"]', force=True)
        await page.wait_for_timeout(2600)
        print("Step 6: Applied Feb date filter")

        await page.wait_for_selector('[data-testid="supplier-source-report"]', timeout=12000)
        held = await page.locator('[data-testid="supplier-total-held-retention"]').first.text_content()
        tax = await page.locator('[data-testid="supplier-total-tax-due"]').first.text_content()
        print(f"Step 7: held_retention={held}, tax_due={tax}")

        await page.click('[data-testid="supplier-invoices-0-open"]', force=True)
        await page.wait_for_timeout(250)
        await page.click('[data-testid="supplier-payments-0-open"]', force=True)
        await page.wait_for_timeout(250)
        print("Step 8: Expanded source details")

        desktop_overflow = await page.evaluate("""() => {
          const offenders = [];
          for (const el of Array.from(document.querySelectorAll('*'))) {
            if (!(el instanceof HTMLElement)) continue;
            const cls = (el.className || '').toString();
            if (!cls) continue;
            const cs = window.getComputedStyle(el);
            if (el.scrollWidth > el.clientWidth + 2 && cs.overflowX !== 'hidden') {
              offenders.push({className: cls, testid: el.getAttribute('data-testid') || ''});
            }
          }
          return offenders.slice(0, 20);
        }""")
        print(f"Step 9: Desktop overflow offenders: {desktop_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter164_ui_retry1/automation_output/20261027_154130_665a0dbe7cd3/labour_report_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(300)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_timeout(2000)
        print("Step 10: Fresh mobile /reports navigation")

        await page.wait_for_selector('[data-testid="section-people"]', timeout=12000)
        await page.click('[data-testid="section-people"]', force=True)
        await page.wait_for_timeout(700)
        await page.click('[data-testid="report-labour-subcontract"]', force=True)
        await page.wait_for_timeout(1200)

        mobile_overflow = await page.evaluate("""() => {
          const offenders = [];
          for (const el of Array.from(document.querySelectorAll('*'))) {
            if (!(el instanceof HTMLElement)) continue;
            const cls = (el.className || '').toString();
            if (!cls) continue;
            const cs = window.getComputedStyle(el);
            if (el.scrollWidth > el.clientWidth + 2 && cs.overflowX !== 'hidden') {
              offenders.push({className: cls, testid: el.getAttribute('data-testid') || ''});
            }
          }
          return offenders.slice(0, 30);
        }""")
        print(f"Step 11: Mobile overflow offenders: {mobile_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter164_ui_retry1/automation_output/20261027_154130_665a0dbe7cd3/labour_report_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # Check legacy old reports page overflow offender classes explicitly
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/old', wait_until='domcontentloaded')
        await page.wait_for_timeout(1200)
        old_root_class = await page.evaluate("""() => {
          const root = document.querySelector('[data-testid="reports-title"]')?.closest('div.-m-4') || document.querySelector('div.-m-4');
          const content = document.querySelector('div.max-w-5xl');
          return {
            rootClass: root ? root.className : '',
            contentClass: content ? content.className : ''
          };
        }""")
        print(f"Step 12: /reports/old class probe: {old_root_class}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI regression completed")
    except Exception as e:
        print(f"UI regression failed: {str(e)}")

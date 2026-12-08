async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)

        if await page.locator('[data-testid="login-form"]').count() > 0:
            await page.fill('[data-testid="login-company-code"]', 'XX0000')
            await page.fill('[data-testid="login-phone"]', '1')
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1500)
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
            await page.wait_for_timeout(1200)

        await page.click('[data-testid="report-tab-bank-book"]', force=True)
        await page.wait_for_timeout(1200)

        # bank-book has only date filters (no site)
        date_inputs = page.locator('input[type="date"]')
        count_dates = await date_inputs.count()
        print(f'date input count={count_dates}')
        if count_dates >= 2:
            await date_inputs.nth(0).fill('2029-06-01')
            await date_inputs.nth(1).fill('2029-06-30')
            await page.wait_for_timeout(250)
            await page.click('[data-testid="apply-filters-btn"]', force=True)
            await page.wait_for_timeout(1800)
            print('Applied June 2029 filter on bank-book')

        await page.screenshot(path='/app/test_reports/artifacts_iter132_ui_bankcheck/automation_output/20261026_154028_f74df6e931ce/desktop_bankbook_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        body = await page.locator('body').inner_text()
        has_9990 = '9,990' in body or '9990' in body
        print(f"Bank-book text contains 9990={has_9990}")

        # get all closing amounts by finding 'Closing' labels sibling text
        closing_values = await page.evaluate("""() => {
          const result = [];
          const cards = Array.from(document.querySelectorAll('.glass-card'));
          cards.forEach(card => {
            const t = card.textContent || '';
            if (t.includes('Closing')) {
              result.push(t.replace(/\s+/g,' ').trim());
            }
          });
          return result.slice(0, 5);
        }""")
        print('Bank book card snippets:', closing_values)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Bank check failed: {str(e)}")
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=20000)

        refs = await page.evaluate("""() => {
          const rows = Array.from(document.querySelectorAll('[data-testid^="opening-row-"]'));
          return rows.slice(0, 60).map((row, idx) => {
            const refEl = row.querySelector('[data-testid^="opening-reference-"]');
            const nameEl = row.querySelector('[data-testid^="opening-name-"]');
            const reviewEl = row.querySelector('[data-testid^="opening-review-"]');
            return {
              idx,
              name: nameEl ? nameEl.textContent.trim() : '',
              ref: refEl ? refEl.textContent.trim() : '',
              review_testid: reviewEl ? reviewEl.getAttribute('data-testid') : null,
            };
          });
        }""")

        print(f"Total rows inspected: {len(refs)}")
        keywords = ['supplier retention','supplier tax','salary arrears','interest due','interest credit','withholding','loan interest','salary']
        matched = []
        for r in refs:
          text = (r['ref'] or '').lower()
          if any(k in text for k in keywords):
            matched.append(r)

        if matched:
          print(f"Specialized-like rows found: {len(matched)}")
          for m in matched[:20]:
            print(f"row={m['idx']} testid={m['review_testid']} name={m['name']} ref={m['ref']}")
        else:
          print('No specialized-like rows found in current page payload')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Probe failed: {str(e)}")

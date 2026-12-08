async def run_test(page, output_dir, page_url):
    try:
        # Desktop login
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'JO2026')
        await page.fill('[data-testid="login-phone"]', '9000000201')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)
        print("Step 2: Logged in on desktop")

        # Payment form controls smoke
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="payment-form-page"]', timeout=15000)
        await page.wait_for_selector('[data-testid="payment-date"]', timeout=8000)
        await page.wait_for_selector('[data-testid="payment-site"]', timeout=8000)
        await page.wait_for_selector('[data-testid="submit-payment-btn"]', timeout=8000)
        print("Step 3: Payment form controls loaded")

        # Site transfer form controls smoke
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/site-transfers/new', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="site-transfer-form-page"]', timeout=15000)
        await page.wait_for_selector('[data-testid="source-site"]', timeout=8000)
        await page.wait_for_selector('[data-testid="dest-site"]', timeout=8000)
        await page.wait_for_selector('[data-testid="add-line-btn"]', timeout=8000)
        await page.wait_for_selector('[data-testid="submit-btn"]', timeout=8000)
        print("Step 4: Site transfer controls loaded")

        # Consumption form controls smoke
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumption/new', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="consume-date"]', timeout=15000)
        await page.wait_for_selector('[data-testid="consume-site"]', timeout=8000)
        await page.wait_for_selector('[data-testid="submit-consumption"]', timeout=8000)
        print("Step 5: Consumption controls loaded")

        # Mobile dashboard overflow diagnostics
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/dashboard', wait_until='domcontentloaded')
        await page.wait_for_timeout(2200)

        overflow_report = await page.evaluate("""() => {
          const offenders = [];
          const all = Array.from(document.querySelectorAll('*'));
          for (const el of all) {
            if (!(el instanceof HTMLElement)) continue;
            const style = getComputedStyle(el);
            if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
              offenders.push({
                tag: el.tagName.toLowerCase(),
                className: (el.className || '').toString().slice(0, 180),
                id: el.id || '',
                scrollWidth: el.scrollWidth,
                clientWidth: el.clientWidth,
                overflowX: style.overflowX,
              });
            }
          }
          const root1 = document.querySelector('[class*="-m-3"][class*="lg:-m-6"][class*="min-h-screen"]');
          const root2 = document.querySelector('[class*="max-w-6xl"][class*="mx-auto"][class*="px-4"][class*="py-6"][class*="space-y-6"]');
          const svgWide = Array.from(document.querySelectorAll('svg')).map((s, i) => ({
            idx: i,
            className: (s.getAttribute('class') || '').slice(0, 120),
            widthAttr: s.getAttribute('width') || '',
            bboxW: Math.round(s.getBoundingClientRect().width || 0),
          })).filter(x => x.bboxW > 390);
          return {
            bodyScrollWidth: document.body.scrollWidth,
            bodyClientWidth: document.body.clientWidth,
            docScrollWidth: document.documentElement.scrollWidth,
            docClientWidth: document.documentElement.clientWidth,
            offenderCount: offenders.length,
            topOffenders: offenders.slice(0, 30),
            hasRootMinusMarginClass: !!root1,
            hasRootContainerClass: !!root2,
            wideSvgs: svgWide,
          };
        }""")
        print(f"OVERFLOW_REPORT: {overflow_report}")

        await page.screenshot(path='/app/test_reports/artifacts_iter111/ui/automation_output/20261026_053228_e63c17c54d6a/mobile_dashboard_overflow.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 6: Mobile dashboard screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("SUCCESS: UI journey + overflow diagnostics completed")
    except Exception as e:
        print(f"FAIL: UI journey failed - {str(e)}")

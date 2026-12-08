async def run_test(page, output_dir, page_url):
    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # Desktop flow
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP: Desktop viewport set")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'FU1750')
        await page.fill('[data-testid="login-phone"]', '9017532522')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        print("PASS: Logged in on desktop")

        await page.click('[data-testid="nav-reports"]', force=True)
        await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=20000)
        print("PASS: Reports home opened")

        # Validate section ids and text (no hardcoded section-D)
        section_check = await page.evaluate("""() => {
          const cards = Array.from(document.querySelectorAll('[data-testid^="section-"]'));
          const card = cards.find(c => (c.textContent || '').includes('Company Profit & Summary'));
          return {
            cardCount: cards.length,
            hasTarget: !!card,
            targetTestId: card ? card.getAttribute('data-testid') : null
          };
        }""")
        if not section_check.get('hasTarget'):
          raise Exception(f"Company Profit & Summary section not found. Found sections={section_check}")
        print(f"PASS: Company section found with testid={section_check.get('targetTestId')}")

        await page.click(f"[data-testid='{section_check.get('targetTestId')}']", force=True)
        await page.wait_for_selector('[data-testid="simple-section-detail"]', timeout=15000)
        await page.wait_for_timeout(800)

        report_check = await page.evaluate("""() => {
          const reports = Array.from(document.querySelectorAll('[data-testid^="report-"]'));
          const card = reports.find(c => (c.textContent || '').includes('Company Money Summary'));
          return {
            reportCount: reports.length,
            hasTarget: !!card,
            targetTestId: card ? card.getAttribute('data-testid') : null
          };
        }""")
        if not report_check.get('hasTarget'):
          raise Exception(f"Company Money Summary report not found. Found reports={report_check}")
        print(f"PASS: Company Money Summary report found with testid={report_check.get('targetTestId')}")

        await page.click(f"[data-testid='{report_check.get('targetTestId')}']", force=True)
        await page.wait_for_selector('[data-testid="source-position-report"]', timeout=25000)
        print("PASS: Source position renderer loaded")

        desktop_overflow = await page.evaluate("""() => {
          const vw = window.innerWidth;
          const offenders = [];
          const nodes = Array.from(document.querySelectorAll('body *'));
          for (const el of nodes) {
            const r = el.getBoundingClientRect();
            if (r.width <= 0 || r.height <= 0) continue;
            const style = window.getComputedStyle(el);
            if (style.position === 'fixed' && style.left === '0px' && style.top === '0px' && el.matches('[data-testid="mobile-app-header"]')) continue;
            if (r.left < -1 || r.right > vw + 1) {
              offenders.push({
                testid: el.getAttribute('data-testid') || '',
                cls: (el.className || '').toString().slice(0, 80),
                left: Math.round(r.left),
                right: Math.round(r.right)
              });
              if (offenders.length >= 8) break;
            }
          }
          return offenders;
        }""")
        print(f"Desktop overflow offenders: {desktop_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter188_ui/automation_output/20261028_115900_413b51495e0f/q16_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print("PASS: Desktop screenshot captured")

        # Mobile flow
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1200)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="simple-reports-home"]', timeout=20000)
        await page.wait_for_timeout(1200)
        print("PASS: Mobile reports page loaded")

        sidebar_hidden = await page.evaluate("""() => {
          const el = document.querySelector('[data-testid="app-sidebar"]');
          if (!el) return {exists:false};
          const st = window.getComputedStyle(el);
          return {exists:true, display: st.display, visibility: st.visibility, transform: st.transform};
        }""")
        print(f"Mobile sidebar initial state: {sidebar_hidden}")

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(500)
        await page.wait_for_selector('[data-testid="mobile-menu-close-button"]', timeout=10000)
        print("PASS: Mobile menu opened")

        await page.click('[data-testid="mobile-menu-close-button"]', force=True)
        await page.wait_for_timeout(500)
        print("PASS: Mobile menu closed")

        mobile_overflow = await page.evaluate("""() => {
          const vw = window.innerWidth;
          const offenders = [];
          const nodes = Array.from(document.querySelectorAll('body *'));
          for (const el of nodes) {
            const r = el.getBoundingClientRect();
            if (r.width <= 0 || r.height <= 0) continue;
            const tid = el.getAttribute('data-testid') || '';
            if (tid === 'mobile-company-name') continue;
            if (r.left < -1 || r.right > vw + 1) {
              offenders.push({
                testid: tid,
                cls: (el.className || '').toString().slice(0, 80),
                left: Math.round(r.left),
                right: Math.round(r.right),
                txt: (el.textContent || '').trim().slice(0, 40)
              });
              if (offenders.length >= 8) break;
            }
          }
          return offenders;
        }""")
        print(f"Mobile overflow offenders: {mobile_overflow}")

        await page.screenshot(path='/app/test_reports/artifacts_iter188_ui/automation_output/20261028_115900_413b51495e0f/q16_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print("PASS: Mobile screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: UI verification failed: {str(e)}")

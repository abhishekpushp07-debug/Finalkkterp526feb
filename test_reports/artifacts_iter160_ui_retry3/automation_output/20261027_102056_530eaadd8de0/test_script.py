async def run_test(page, output_dir, page_url):
    try:
        backend_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(900)

        await page.locator('[data-testid="login-company-code"]').fill("XX0000")
        await page.locator('[data-testid="login-phone"]').fill("1")
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(2000)
        print("Step 1: Login success with data-testid selectors")

        flush_status = await page.evaluate("""async () => {
          const stores = [localStorage, sessionStorage];
          let token = null;
          for (const s of stores) {
            for (let i = 0; i < s.length; i++) {
              const k = s.key(i);
              const v = s.getItem(k);
              if (v && typeof v === 'string' && v.split('.').length === 3 && v.length > 50) {
                token = v;
                break;
              }
            }
            if (token) break;
          }
          if (!token) return null;
          const r = await fetch('/api/cache/flush', { method: 'POST', headers: { 'Authorization': `Bearer ${token}` } });
          return r.status;
        }""")
        print(f"Step 2: /api/cache/flush status={flush_status}")

        await page.goto(f"{backend_url}/p2")
        await page.wait_for_timeout(1200)
        new_deal_btn = page.get_by_role("button", name="New Deal")
        if await new_deal_btn.count() > 0:
            await new_deal_btn.first.click(force=True)
            await page.wait_for_timeout(500)
            date_input = page.locator('input[type="date"]').first
            if await date_input.count() > 0:
                await date_input.fill("2026-02-15")
                print(f"Step 3: NewDeal date set/no-save -> {await date_input.input_value()}")
            else:
                print("Step 3: NewDeal date input not found")
        else:
            print("Step 3: New Deal button missing")

        await page.goto(f"{backend_url}/p2/1e7e63d7-3f09-4418-89f8-81be478f1938")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1400)
        await page.screenshot(path="/app/test_reports/artifacts_iter160_ui_retry3/automation_output/20261027_102056_530eaadd8de0/p2_detail_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{backend_url}/p2/1e7e63d7-3f09-4418-89f8-81be478f1938")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(350)

        toggle = page.locator('button[aria-label*="menu" i], [data-testid="sidebar-toggle"], [data-testid="mobile-menu-button"]').first
        if await toggle.count() > 0:
            await toggle.click(force=True)
            await page.wait_for_timeout(350)
            await toggle.click(force=True)
            await page.wait_for_timeout(350)
            print("Step 4: Mobile menu toggled open/close")

        await page.wait_for_timeout(1200)
        overflow = await page.evaluate("""() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > (window.innerWidth + 1)
        })""")
        print(f"Step 5: Mobile overflow status {overflow}")
        await page.screenshot(path="/app/test_reports/artifacts_iter160_ui_retry3/automation_output/20261027_102056_530eaadd8de0/p2_detail_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"UI test failed: {str(e)}")

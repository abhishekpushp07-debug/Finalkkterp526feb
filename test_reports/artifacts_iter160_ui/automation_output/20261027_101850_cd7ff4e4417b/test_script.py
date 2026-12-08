async def run_test(page, output_dir, page_url):
    try:
        backend_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

        # Desktop login and P2 detail verification
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set (1920x800)")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1200)

        company_input = page.locator('[data-testid="login-company-code-input"]').first
        if await company_input.count() == 0:
            company_input = page.locator('input[placeholder*="company" i], input[name="company_code"]').first
        phone_input = page.locator('[data-testid="login-phone-input"]').first
        if await phone_input.count() == 0:
            phone_input = page.locator('input[placeholder*="phone" i], input[name="phone"]').first
        login_btn = page.locator('[data-testid="login-form-submit-button"]').first
        if await login_btn.count() == 0:
            login_btn = page.get_by_role("button", name="Sign In", exact=True)

        await company_input.fill("XX0000")
        await phone_input.fill("1")
        await page.wait_for_timeout(200)
        await login_btn.click(force=True)
        await page.wait_for_timeout(2200)
        print("Step 2: Login submitted")

        # flush cache using current auth token from storage if available
        flush_status = None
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
          const r = await fetch('/api/cache/flush', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${token}` }
          });
          return r.status;
        }""")
        print(f"Step 3: cache flush status={flush_status}")

        await page.goto(f"{backend_url}/p2/1e7e63d7-3f09-4418-89f8-81be478f1938")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.screenshot(path="/app/test_reports/artifacts_iter160_ui/automation_output/20261027_101850_cd7ff4e4417b/p2_detail_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 4: P2 detail route loaded and desktop screenshot captured")

        body_text = (await page.locator("body").inner_text()).lower()
        if "failed trial" in body_text:
            print("Warning: Found 'failed trial' text on P2 detail page")
        else:
            print("Step 5: No 'failed trial' text detected on current page")

        # New Deal form smoke (no submit)
        await page.goto(f"{backend_url}/p2")
        await page.wait_for_timeout(1200)
        new_deal_btn = page.locator('[data-testid="p2-new-deal-button"]').first
        if await new_deal_btn.count() == 0:
            new_deal_btn = page.get_by_role("button", name="New Deal", exact=True)
        if await new_deal_btn.count() > 0:
            await new_deal_btn.click(force=True)
            await page.wait_for_timeout(500)
            date_input = page.locator('[data-testid="p2-deal-date-input"]').first
            if await date_input.count() == 0:
                date_input = page.locator('input[type="date"]').first
            if await date_input.count() > 0:
                await date_input.fill("2026-02-15")
                val = await date_input.input_value()
                print(f"Step 6: New Deal date input set (no save): {val}")
            else:
                print("Step 6: Date input selector not found in New Deal form")
        else:
            print("Step 6: New Deal button not found")

        # Mobile fresh load and sidebar ghost check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{backend_url}/p2/1e7e63d7-3f09-4418-89f8-81be478f1938")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(350)

        menu_btn = page.locator('[data-testid="mobile-menu-button"]').first
        if await menu_btn.count() == 0:
            menu_btn = page.locator('button[aria-label*="menu" i], [data-testid="sidebar-toggle"]').first
        if await menu_btn.count() > 0:
            await menu_btn.click(force=True)
            await page.wait_for_timeout(350)
            await menu_btn.click(force=True)
            await page.wait_for_timeout(350)
            print("Step 7: Mobile menu open/close executed")
        else:
            print("Step 7: Mobile menu button not found")

        overflow = await page.evaluate("""() => ({
          scrollWidth: document.documentElement.scrollWidth,
          innerWidth: window.innerWidth,
          hasOverflow: document.documentElement.scrollWidth > (window.innerWidth + 1)
        })""")
        print(f"Step 8: Mobile overflow check -> {overflow}")
        await page.screenshot(path="/app/test_reports/artifacts_iter160_ui/automation_output/20261027_101850_cd7ff4e4417b/p2_detail_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"UI test failed: {str(e)}")

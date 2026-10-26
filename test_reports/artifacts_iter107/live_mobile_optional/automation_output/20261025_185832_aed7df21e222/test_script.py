async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', "ZZ3639")
        await page.fill('[data-testid="login-phone"]', "9792953639")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=20000)
        await page.wait_for_timeout(1200)

        await page.evaluate("""() => {
          const btn = document.querySelector('[data-testid="mobile-menu-btn"]');
          if (btn) btn.click();
        }""")
        await page.wait_for_timeout(900)

        sidebar_state = await page.evaluate("""() => {
          const aside = document.querySelector('aside');
          if (!aside) return {exists:false};
          const rect = aside.getBoundingClientRect();
          return {exists:true, left: rect.left, className: aside.className || ''};
        }""")
        print(f"Sidebar state after js click: {sidebar_state}")

        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=10000)
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("LIVE mobile logout succeeded")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"LIVE mobile confirmation failed: {str(e)}")

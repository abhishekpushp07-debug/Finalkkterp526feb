async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.fill('[data-testid="login-company-code"]', "JO2026")
        await page.fill('[data-testid="login-phone"]', "9000000201")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1400)
        await page.get_by_role("link", name="Backup & Restore", exact=True).click(force=True)
        await page.wait_for_selector('[data-testid="backup-page"]', timeout=15000)
        labels = await page.evaluate("""() => {
          return Array.from(document.querySelectorAll('button')).map(b => (b.textContent || '').trim().toLowerCase())
        }""")
        bad = []
        for t in labels:
          if ("run backup" in t) or ("cleanup" in t) or ("factory reset" in t) or ("wipe" in t) or (t == "restore"):
            bad.append(t)
        print(f"Button labels: {labels}")
        print(f"Destructive button labels found: {bad}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"Button verification failed: {str(e)}")

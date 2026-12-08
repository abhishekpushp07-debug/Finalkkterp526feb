async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        captured = []
        page.on("request", lambda req: captured.append(req.url) if "/api/dashboard/company-report/current_status_v1" in req.url else None)
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login")
        await page.fill('[data-testid="login-company-code"]', "XX0000")
        await page.fill('[data-testid="login-phone"]', "1")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report")
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)
        await page.wait_for_timeout(1800)
        before = len(captured)
        print(f"Status request count before apply: {before}")

        d0 = page.locator('input[type="date"]').nth(0)
        d1 = page.locator('input[type="date"]').nth(1)
        await d0.fill("2028-01-01")
        await d1.fill("2028-01-31")
        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(2200)

        after = len(captured)
        print(f"Status request count after apply: {after}")
        if captured:
            print("Last URL=" + captured[-1])
    except Exception as e:
        print("Date probe2 failed: " + str(e))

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
        await page.wait_for_timeout(1500)

        d0 = page.locator('input[type="date"]').nth(0)
        d1 = page.locator('input[type="date"]').nth(1)
        await d0.click(force=True)
        await d0.fill("2028-01-01")
        await d1.click(force=True)
        await d1.fill("2028-01-31")
        v0 = await d0.input_value()
        v1 = await d1.input_value()
        print(f"Values after fill: from={v0} to={v1}")

        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(1800)

        status_urls = [u for u in captured if "/api/dashboard/company-report/current_status_v1" in u]
        if status_urls:
            print("Last URL=" + status_urls[-1])
        else:
            print("No status requests captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print("Date probe failed: " + str(e))

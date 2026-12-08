async def run_test(page, output_dir, page_url):
    tracker = {"request_urls": [], "backup_api_hits": 0}

    def _on_request(req):
        u = req.url
        tracker["request_urls"].append(u)
        if "/api/admin/backups" in u:
            tracker["backup_api_hits"] += 1

    page.on("request", _on_request)

    async def ui_login(company_code, phone, label):
        for attempt in range(1, 4):
            await page.fill('[data-testid="login-company-code"]', company_code)
            await page.fill('[data-testid="login-phone"]', phone)
            await page.click('[data-testid="login-submit"]', force=True)
            await page.wait_for_timeout(1200)
            if "/dashboard" in page.url or await page.locator('[data-testid="logout-btn"]').count() > 0:
                print(f"{label}: login success on attempt {attempt}")
                return True
            txt = (await page.locator("body").inner_text())[:3000]
            if "Too many attempts" in txt or "Too Many" in txt:
                print(f"{label}: rate limited on attempt {attempt}, waiting")
                await page.wait_for_timeout(12000)
                continue
        print(f"{label}: login failed after retries")
        return False

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        print("Preview login page loaded")

        owner_ok = await ui_login("JO2026", "9000000201", "Owner")
        if not owner_ok:
            raise Exception("Owner login failed")

        await page.wait_for_timeout(1500)
        await page.get_by_role("link", name="Backup & Restore", exact=True).click(force=True)
        await page.wait_for_selector('[data-testid="backup-page"]', timeout=15000)
        await page.wait_for_timeout(1200)
        print("Backup page opened for owner")

        status_label = await page.locator('[data-testid="backup-status-label"]').inner_text()
        daily_val = await page.locator('[data-testid="backup-daily-value"]').inner_text()
        offserver_val = await page.locator('[data-testid="backup-off-server-value"]').inner_text()
        restore_val = await page.locator('[data-testid="backup-restore-value"]').inner_text()
        print(f"Owner backup values: {status_label} | {daily_val} | {offserver_val} | {restore_val}")

        await page.click('[data-testid="backup-refresh-button"]', force=True)
        await page.wait_for_timeout(1500)
        print("Backup refresh clicked")

        destructive_texts = ["run backup", "restore", "cleanup", "wipe", "factory reset"]
        body_text = (await page.locator("body").inner_text()).lower()
        found_destructive = any(t in body_text for t in destructive_texts)
        print(f"Destructive control text found: {found_destructive}")

        await page.screenshot(path="/app/test_reports/artifacts_iter107/ui_preview/automation_output/20261025_185723_4a934c6b468d/backup_owner_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1000)
        await page.wait_for_timeout(900)
        print("Viewport switched to mobile and settled")
        await page.screenshot(path="/app/test_reports/artifacts_iter107/ui_preview/automation_output/20261025_185723_4a934c6b468d/backup_owner_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        if await page.locator('[data-testid="mobile-menu-btn"]').count() > 0:
            await page.click('[data-testid="mobile-menu-btn"]', force=True)
            await page.wait_for_timeout(500)
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Owner logout successful")

        before_auditor_hits = tracker["backup_api_hits"]
        auditor_ok = await ui_login("JO2026", "9000000208", "Auditor")
        if not auditor_ok:
            raise Exception("Auditor login failed")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/backups")
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="backup-access-denied"]', timeout=15000)
        denial_text = await page.locator('[data-testid="backup-access-denied"]').inner_text()
        after_auditor_hits = tracker["backup_api_hits"]
        print(f"Auditor denial text: {denial_text}")
        print(f"Backup API hits during auditor backup page: {after_auditor_hits - before_auditor_hits}")

        bad_hosts = [u for u in tracker["request_urls"] if ("/api" in u) and ("sitepe.app" in u and "sitepe-ultimate.preview.emergentagent.com" not in u)]
        print(f"Total captured requests: {len(tracker['request_urls'])}")
        print(f"Old/live host API requests found: {len(bad_hosts)}")

        if await page.locator('[data-testid="mobile-menu-btn"]').count() > 0:
            await page.click('[data-testid="mobile-menu-btn"]', force=True)
            await page.wait_for_timeout(500)
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Auditor logout successful")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Preview UI regression failed: {str(e)}")

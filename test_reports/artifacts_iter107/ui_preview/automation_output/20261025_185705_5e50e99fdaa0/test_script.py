async def run_test(page, output_dir, page_url):
    request_urls = []
    backup_api_hits = 0

    def _on_request(req):
        global backup_api_hits
        u = req.url
        request_urls.append(u)
        if "/api/admin/backups" in u:
            backup_api_hits += 1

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

        # Owner flow
        owner_ok = await ui_login("JO2026", "9000000201", "Owner")
        if not owner_ok:
            raise Exception("Owner login failed")

        await page.wait_for_timeout(1500)
        await page.get_by_role("link", name="Backup & Restore", exact=True).click(force=True)
        await page.wait_for_timeout(1200)
        await page.wait_for_selector('[data-testid="backup-page"]', timeout=15000)
        print("Backup page opened for owner")

        status_label = await page.locator('[data-testid="backup-status-label"]').inner_text()
        daily_val = await page.locator('[data-testid="backup-daily-value"]').inner_text()
        offserver_val = await page.locator('[data-testid="backup-off-server-value"]').inner_text()
        restore_val = await page.locator('[data-testid="backup-restore-value"]').inner_text()
        print(f"Owner backup values: {status_label} | {daily_val} | {offserver_val} | {restore_val}")

        await page.click('[data-testid="backup-refresh-button"]', force=True)
        await page.wait_for_timeout(1500)
        print("Backup refresh clicked")

        destructive_controls = [
            page.get_by_role("button", name="Run backup", exact=False),
            page.get_by_role("button", name="Restore", exact=False),
            page.get_by_role("button", name="Cleanup", exact=False),
            page.get_by_role("button", name="Wipe", exact=False),
            page.get_by_role("button", name="Factory reset", exact=False),
        ]
        found_destructive = False
        for loc in destructive_controls:
            if await loc.count() > 0:
                found_destructive = True
                break
        print(f"Destructive controls visible: {found_destructive}")

        await page.screenshot(path="/app/test_reports/artifacts_iter107/ui_preview/automation_output/20261025_185705_5e50e99fdaa0/backup_owner_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        # Resize to mobile and ensure settled state before screenshot
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(1000)
        await page.wait_for_timeout(900)
        print("Viewport switched to mobile and settled")
        await page.screenshot(path="/app/test_reports/artifacts_iter107/ui_preview/automation_output/20261025_185705_5e50e99fdaa0/backup_owner_mobile.jpeg", type="jpeg", quality=40, full_page=False)

        # Logout owner
        if await page.locator('[data-testid="mobile-menu-btn"]').count() > 0:
            await page.click('[data-testid="mobile-menu-btn"]', force=True)
            await page.wait_for_timeout(500)
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("Owner logout successful")

        # Auditor flow and backup access denial without backup API calls
        before_auditor_hits = backup_api_hits
        auditor_ok = await ui_login("JO2026", "9000000208", "Auditor")
        if not auditor_ok:
            raise Exception("Auditor login failed")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/backups")
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="backup-access-denied"]', timeout=15000)
        denial_text = await page.locator('[data-testid="backup-access-denied"]').inner_text()
        after_auditor_hits = backup_api_hits
        print(f"Auditor denial text: {denial_text}")
        print(f"Backup API hits during auditor backup page: {after_auditor_hits - before_auditor_hits}")

        # Verify host routing sanity
        bad_hosts = [u for u in request_urls if ("api/" in u or "/api" in u) and ("sitepe.app" in u and "sitepe-ultimate.preview.emergentagent.com" not in u)]
        print(f"Total captured requests: {len(request_urls)}")
        print(f"Old/live host API requests found: {len(bad_hosts)}")

        # Logout auditor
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

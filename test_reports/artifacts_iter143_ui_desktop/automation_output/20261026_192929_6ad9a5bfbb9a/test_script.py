async def run_test(page, output_dir, page_url):
    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    emp_phone = "9000000126"
    site_a = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
    site_b = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"

    snapshot = None
    emp_id = None
    emp_designation_id = None

    async def api_login(code, phone):
        r = await page.request.post(f"{base_url}/api/auth/login", data={"company_code": code, "phone": phone})
        if r.status != 200:
            raise Exception(f"login failed {code}/{phone}: {r.status} {await r.text()}")
        data = await r.json()
        return data.get("token")

    async def api_get(path, token, params=None):
        return await page.request.get(f"{base_url}{path}", headers={"Authorization": f"Bearer {token}"}, params=params)

    async def api_put(path, token, payload):
        return await page.request.put(f"{base_url}{path}", headers={"Authorization": f"Bearer {token}"}, data=payload)

    async def api_post(path, token, payload):
        return await page.request.post(f"{base_url}{path}", headers={"Authorization": f"Bearer {token}"}, data=payload)

    async def set_access(owner_token, role_ids, direct_keys):
        global snapshot, emp_id
        for _ in range(3):
            current = await api_get(f"/api/access-control/users/{emp_id}", owner_token)
            current_json = await current.json()
            payload = {
                "role_ids": role_ids,
                "direct_permission_keys": sorted(list(set(direct_keys))),
                "expected_revision": current_json.get("access_revision"),
                "confirm_super_admin": False,
            }
            saved = await api_put(f"/api/access-control/users/{emp_id}", owner_token, payload)
            if saved.status == 200:
                return True
        return False

    async def set_sites(owner_token, site_ids):
        users_r = await api_get("/api/users", owner_token)
        users_j = await users_r.json()
        row = next((u for u in users_j.get("users", []) if str(u.get("phone")) == emp_phone), None)
        if not row:
            raise Exception("employee row missing for set_sites")
        payload = {
            "user_id": row.get("id"),
            "designation_id": row.get("designation_id"),
            "assigned_site_ids": site_ids,
        }
        ap = await api_post("/api/users/approve", owner_token, payload)
        if ap.status != 200:
            raise Exception(f"set_sites failed: {ap.status} {await ap.text()}")

    async def ui_login_employee():
        await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await page.wait_for_timeout(400)
        await page.fill('[data-testid="login-company-code"]', owner_code)
        await page.fill('[data-testid="login-phone"]', emp_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1800)

    issues = []

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Desktop viewport set")

        owner_token = await api_login(owner_code, owner_phone)
        _ = await api_login(owner_code, emp_phone)

        users_r = await api_get('/api/users', owner_token)
        users_j = await users_r.json()
        emp_row = next((u for u in users_j.get('users', []) if str(u.get('phone')) == emp_phone), None)
        if not emp_row:
            raise Exception("RBAC employee not found")
        emp_id = emp_row.get('id')
        emp_designation_id = emp_row.get('designation_id')

        access_r = await api_get(f"/api/access-control/users/{emp_id}", owner_token)
        access_j = await access_r.json()
        snapshot = {
            "role_ids": access_j.get("role_ids", []),
            "direct_permission_keys": access_j.get("direct_permission_keys", []),
            "assigned_site_ids": emp_row.get("assigned_site_ids", []),
            "designation_id": emp_designation_id,
        }
        print("Snapshot captured")

        await set_sites(owner_token, [site_a, site_b])

        # BG: view+create no edit => close hidden
        print("Testing BG close hidden without edit")
        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.fd_bg.view", "finance.fd_bg.create"])
        if not ok:
            issues.append("Failed to set BG view/create grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/bg", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        if await page.locator('[data-testid="page-access-denied"]').count() > 0:
            issues.append("/bg denied under finance.fd_bg.view+create")
        else:
            if await page.locator('[data-testid^="bg-row-"]').count() > 0:
                row_btns = page.locator('[data-testid="bg-row-0"] button')
                if await row_btns.count() >= 2:
                    await row_btns.nth(1).click(force=True)
                    await page.wait_for_timeout(700)
                    close_count = await page.locator('[data-testid="bg-close-btn"]').count()
                    if close_count != 0:
                        issues.append("bg-close-btn visible without finance.fd_bg.edit")
                else:
                    issues.append("BG row action buttons unavailable for detail open")
            else:
                issues.append("No BG rows available to validate bg-close-btn")

        # BG: view+edit no create => close visible, add-charge hidden
        print("Testing BG edit-only visibility")
        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.fd_bg.view", "finance.fd_bg.edit"])
        if not ok:
            issues.append("Failed to set BG view/edit grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/bg", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0 and await page.locator('[data-testid^="bg-row-"]').count() > 0:
            row_btns2 = page.locator('[data-testid="bg-row-0"] button')
            if await row_btns2.count() >= 2:
                await row_btns2.nth(1).click(force=True)
                await page.wait_for_timeout(700)
                if await page.locator('[data-testid="bg-close-btn"]').count() == 0:
                    issues.append("bg-close-btn hidden with finance.fd_bg.edit")
                if await page.locator('[data-testid="bg-add-charge-btn"]').count() > 0:
                    issues.append("bg-add-charge-btn visible with edit-only (no create)")
            if await page.locator('[data-testid^="add-charge-"]').count() > 0:
                issues.append("row-level add-charge visible with edit-only (no create)")

        await page.screenshot(path='/app/test_reports/artifacts_iter143_ui_desktop/automation_output/20261026_192929_6ad9a5bfbb9a/desktop_bg_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # Wallet toggle permission
        print("Testing wallet toggle permission")
        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.roznamcha.view", "finance.roznamcha.create"])
        if not ok:
            issues.append("Failed to set roznamcha no-edit grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/roznamcha/wallets", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0:
          no_edit_toggle_count = await page.locator('[data-testid^="toggle-wallet-"]').count()
          if no_edit_toggle_count != 0:
              issues.append("toggle-wallet visible without finance.roznamcha.edit")
        else:
          issues.append("/roznamcha/wallets denied under view/create")

        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.roznamcha.view", "finance.roznamcha.create", "finance.roznamcha.edit"])
        if not ok:
            issues.append("Failed to set roznamcha edit grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/roznamcha/wallets", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0:
          edit_toggle_count = await page.locator('[data-testid^="toggle-wallet-"]').count()
          if edit_toggle_count == 0:
              issues.append("toggle-wallet hidden with finance.roznamcha.edit")

        # Saved filters: no create
        print("Testing saved filters create/delete guards")
        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.bill.view", "operations.saved_filters.view"])
        if not ok:
            issues.append("Failed to set saved-filters view grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/bills", wait_until="domcontentloaded")
        await page.wait_for_timeout(1600)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0:
            if await page.locator('[data-testid="toggle-advanced-filters"]').count() > 0:
                await page.click('[data-testid="toggle-advanced-filters"]', force=True)
                await page.wait_for_timeout(300)
                await page.fill('[data-testid="filter-from-date"]', '2029-01-01')
                await page.wait_for_timeout(300)
            if await page.locator('[data-testid="save-filter-btn"]').count() > 0:
                issues.append("save-filter-btn visible without operations.saved_filters.create")

        # Saved filters: create+delete full journey
        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.bill.view", "operations.saved_filters.view", "operations.saved_filters.create", "operations.saved_filters.delete"])
        if not ok:
            issues.append("Failed to set saved-filters create/delete grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/bills", wait_until="domcontentloaded")
        await page.wait_for_timeout(1600)
        if await page.locator('[data-testid="toggle-advanced-filters"]').count() > 0:
            await page.click('[data-testid="toggle-advanced-filters"]', force=True)
            await page.wait_for_timeout(300)
            await page.fill('[data-testid="filter-from-date"]', '2029-01-01')
            await page.wait_for_timeout(300)
        if await page.locator('[data-testid="save-filter-btn"]').count() == 0:
            issues.append("save-filter-btn hidden with operations.saved_filters.create")
        else:
            await page.click('[data-testid="save-filter-btn"]', force=True)
            await page.wait_for_timeout(300)
            if await page.locator('[data-testid="filter-name-input"]').count() > 0:
                await page.fill('[data-testid="filter-name-input"]', 'PERSONAL_T1_ITER143')
                await page.press('[data-testid="filter-name-input"]', 'Enter')
                await page.wait_for_timeout(1000)
            if await page.locator('[data-testid="load-filter-btn"]').count() > 0:
                await page.click('[data-testid="load-filter-btn"]', force=True)
                await page.wait_for_timeout(400)
                if await page.locator('[data-testid^="apply-filter-"]').count() > 0:
                    await page.locator('[data-testid^="apply-filter-"]').first.click(force=True)
                    await page.wait_for_timeout(400)
                await page.click('[data-testid="load-filter-btn"]', force=True)
                await page.wait_for_timeout(400)
                if await page.locator('[data-testid^="delete-filter-"]').count() > 0:
                    await page.locator('[data-testid^="delete-filter-"]').first.click(force=True)
                    await page.wait_for_timeout(800)

        # Salary nav and date inputs
        print("Testing salary view/create nav")
        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.salary.view"])
        if not ok:
            issues.append("Failed to set salary view grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0:
            if await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0:
                issues.append("salary-nav-payroll-run visible in salary view-only")
            date_inputs = page.locator('input[type="date"]')
            if await date_inputs.count() >= 2:
                await date_inputs.nth(0).fill('2029-01-01')
                await date_inputs.nth(1).fill('2029-03-31')

        ok = await set_access(owner_token, snapshot["role_ids"], ["finance.salary.view", "finance.salary.create"])
        if not ok:
            issues.append("Failed to set salary create grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        if await page.locator('[data-testid="salary-nav-payroll-run"]').count() == 0:
            issues.append("salary-nav-payroll-run hidden with finance.salary.create")

        # Budget view-only
        print("Testing budget view-only inline controls")
        ok = await set_access(owner_token, snapshot["role_ids"], ["operations.budget.view"])
        if not ok:
            issues.append("Failed to set budget view grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/budget", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0:
            if await page.get_by_text('Recalculate', exact=True).count() > 0:
                issues.append("Recalculate control visible in operations.budget.view-only")
            if await page.get_by_text('Add Category', exact=True).count() > 0:
                issues.append("Add Category visible in operations.budget.view-only")
            if await page.locator('[data-testid="budget-site-filter"]').count() > 0:
                await page.fill('[data-testid="budget-site-filter"]', 'site')
                await page.wait_for_timeout(200)

        # Source report quick smoke
        print("Testing source report loan-interest apply/export")
        ok = await set_access(owner_token, snapshot["role_ids"], ["reports.loan_interest.view", "reports.loan_interest.export"])
        if not ok:
            issues.append("Failed to set loan-interest view/export grants")
        await ui_login_employee()
        await page.goto(f"{base_url}/reports/loan-interest", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        if await page.locator('[data-testid="page-access-denied"]').count() == 0:
            await page.fill('[data-testid="source-report-from"]', '2029-01-01')
            await page.fill('[data-testid="source-report-to"]', '2029-03-31')
            await page.click('[data-testid="source-report-apply"]', force=True)
            await page.wait_for_timeout(2200)
            if await page.locator('[data-testid="source-report-applied-period"]').count() == 0:
                issues.append("source-report-apply did not render applied period")
            if await page.locator('[data-testid="source-report-period_interest_cost"]').count() > 0:
                txt = await page.locator('[data-testid="source-report-period_interest_cost"]').first.text_content()
                if txt and ('38.50' not in txt):
                    issues.append(f"loan-interest period_interest_cost mismatch expected ~38.50 got {txt.strip()}")
            if await page.locator('[data-testid="source-report-export"]').count() == 0:
                issues.append("source-report-export hidden with reports.loan_interest.export")

        await page.screenshot(path='/app/test_reports/artifacts_iter143_ui_desktop/automation_output/20261026_192929_6ad9a5bfbb9a/desktop_controls_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        if issues:
            print("ISSUES_FOUND_START")
            for it in issues:
                print(it)
            print("ISSUES_FOUND_END")
        else:
            print("All targeted desktop checks passed")

    except Exception as e:
        print(f"Desktop targeted run failed: {str(e)}")

    finally:
        try:
            if snapshot and emp_id and emp_designation_id is not None:
                owner_token_restore = await api_login(owner_code, owner_phone)
                _ = await set_access(owner_token_restore, snapshot.get("role_ids", []), snapshot.get("direct_permission_keys", []))
                await set_sites(owner_token_restore, snapshot.get("assigned_site_ids", []))
                print("Restored employee grants/sites snapshot")
        except Exception as re:
            print(f"Restore failed: {str(re)}")

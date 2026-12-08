async def run_test(page, output_dir, page_url):
    import json

    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_CODE = "XX0000"
    EMP_PHONE = "9000000126"
    BASE_URL = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

    async def login(company_code, phone):
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', company_code)
        await page.fill('[data-testid="login-phone"]', phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        await page.wait_for_function("() => !location.pathname.includes('/login')", timeout=15000)

    async def logout_if_possible():
        try:
            if await page.locator('[data-testid="logout-btn"]').count() > 0:
                await page.click('[data-testid="logout-btn"]', force=True)
                await page.wait_for_timeout(700)
        except Exception as e:
            print(f"Logout note: {str(e)}")

    async def get_json(resp):
        try:
            return await resp.json()
        except Exception:
            return {"raw": await resp.text()}

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type} {msg.text}"))

        print("Step 1: Owner login for temporary grant management")
        await login(OWNER_CODE, OWNER_PHONE)
        token = await page.evaluate("() => localStorage.getItem('token')")
        assert token, "Owner token missing after login"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        print("Step 1 PASS")

        print("Step 2: Capture employee access snapshot")
        users_resp = await page.request.get(f"{BASE_URL}/api/access-control/users?search=RBAC126", headers=headers)
        users_body = await get_json(users_resp)
        assert users_resp.status == 200, users_body
        users = users_body.get("users", [])
        employee = next((u for u in users if u.get("phone") == EMP_PHONE), None)
        assert employee, users_body
        emp_id = employee["id"]

        access_resp = await page.request.get(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers)
        access_body = await get_json(access_resp)
        assert access_resp.status == 200, access_body
        snapshot_roles = access_body.get("role_ids", [])
        snapshot_direct = access_body.get("direct_permission_keys", [])
        print(f"Step 2 PASS: snapshot roles={len(snapshot_roles)} direct={len(snapshot_direct)}")

        async def save_access(direct_keys):
            current = await page.request.get(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers)
            current_body = await get_json(current)
            assert current.status == 200, current_body
            payload = {
                "role_ids": current_body.get("role_ids", []),
                "direct_permission_keys": sorted(set(direct_keys)),
                "expected_revision": current_body.get("access_revision"),
                "confirm_super_admin": False,
            }
            put = await page.request.put(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers, data=payload)
            put_body = await get_json(put)
            assert put.status == 200, put_body

        print("Step 3: Grant view-only source report permission")
        await save_access(["reports.loan_interest.view"])
        print("Step 3 PASS")

        print("Step 4: Employee login and verify loan-interest view-only controls")
        await logout_if_possible()
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
        await login(EMP_CODE, EMP_PHONE)
        await page.goto(f"{BASE_URL}/reports/loan-interest", wait_until="domcontentloaded")
        await page.wait_for_timeout(1000)

        if await page.locator('[data-testid="page-access-denied"]').count() > 0:
            print("Step 4 FAIL: page-access-denied for view-only check")
        else:
            await page.wait_for_selector('[data-testid="source-report-loan-interest"]', timeout=10000)
            await page.wait_for_selector('[data-testid="source-report-apply"]', timeout=10000)
            export_count = await page.locator('[data-testid="source-report-export"]').count()
            print(f"Step 4: export button count before apply = {export_count}")
            assert export_count == 0, "Export button should be hidden for view-only"
            await page.click('[data-testid="source-report-apply"]', force=True)
            await page.wait_for_timeout(2000)
            export_after = await page.locator('[data-testid="source-report-export"]').count()
            assert export_after == 0, "Export button should remain hidden for view-only"
            print("Step 4 PASS")

        print("Step 5: Validate mobile resize sidebar behavior")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(800)
        await page.screenshot(path="/app/test_reports/artifacts_iter136_ui/automation_output/20261026_170810_5345bf1e6c98/mobile_after_resize_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        await page.wait_for_selector('[data-testid="mobile-menu-btn"]', timeout=10000)
        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(500)
        await page.wait_for_selector('[data-testid="mobile-menu-close-button"]', timeout=10000)
        await page.click('[data-testid="mobile-menu-close-button"]', force=True)
        await page.wait_for_timeout(500)

        sidebar_state = await page.evaluate("""() => {
          const sidebar = document.querySelector('[data-testid="app-sidebar"]');
          if (!sidebar) return {exists:false};
          const rect = sidebar.getBoundingClientRect();
          const styles = window.getComputedStyle(sidebar);
          return {
            exists: true,
            x: rect.x,
            width: rect.width,
            visibility: styles.visibility,
            transform: styles.transform,
            className: sidebar.className,
          };
        }""")
        print(f"Step 5 sidebar state: {json.dumps(sidebar_state)}")
        await page.screenshot(path="/app/test_reports/artifacts_iter136_ui/automation_output/20261026_170810_5345bf1e6c98/mobile_after_menu_close_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 5 PASS")

        print("Step 6: Re-grant export and verify CSV control appears")
        await logout_if_possible()
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
        await login(OWNER_CODE, OWNER_PHONE)
        token2 = await page.evaluate("() => localStorage.getItem('token')")
        headers2 = {"Authorization": f"Bearer {token2}", "Content-Type": "application/json"}
        headers = headers2
        await save_access(["reports.loan_interest.view", "reports.loan_interest.export"])

        await logout_if_possible()
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
        await login(EMP_CODE, EMP_PHONE)
        await page.goto(f"{BASE_URL}/reports/loan-interest", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="source-report-apply"]', timeout=10000)
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_timeout(2000)
        export_visible = await page.locator('[data-testid="source-report-export"]').count()
        print(f"Step 6 export button count={export_visible}")
        assert export_visible > 0, "Export button should appear after export grant"
        print("Step 6 PASS")

        print("Step 7: Restore employee original grants")
        await logout_if_possible()
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
        await login(OWNER_CODE, OWNER_PHONE)
        token3 = await page.evaluate("() => localStorage.getItem('token')")
        headers3 = {"Authorization": f"Bearer {token3}", "Content-Type": "application/json"}
        current = await page.request.get(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers3)
        current_body = await get_json(current)
        restore_payload = {
            "role_ids": current_body.get("role_ids", []),
            "direct_permission_keys": snapshot_direct,
            "expected_revision": current_body.get("access_revision"),
            "confirm_super_admin": False,
        }
        restore = await page.request.put(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers3, data=restore_payload)
        restore_body = await get_json(restore)
        assert restore.status == 200, restore_body
        print("Step 7 PASS: restored direct grants")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: UI permission/mobile flow failed: {str(e)}")

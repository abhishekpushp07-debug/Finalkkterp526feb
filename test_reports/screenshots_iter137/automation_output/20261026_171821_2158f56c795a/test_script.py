async def run_test(page, output_dir, page_url):
    import json

    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_PHONE = "9000000126"

    owner_headers = {}
    emp_headers = {}
    emp_id = None
    emp_designation_id = None
    snapshot_direct = []
    snapshot_roles = []
    snapshot_sites = []
    snapshot_revision = 0
    active_loan_id = None

    async def api_json(method, path, headers=None, data=None, params=None):
        req = page.request
        kwargs = {}
        if headers:
            kwargs["headers"] = headers
        if data is not None:
            kwargs["data"] = data
        if params:
            from urllib.parse import urlencode
            query = urlencode(params, doseq=True)
            path = f"{path}?{query}"
        resp = await req.fetch(f"{BASE}{path}", method=method, **kwargs)
        txt = await resp.text()
        body = None
        try:
            body = json.loads(txt)
        except Exception:
            body = {"raw": txt[:500]}
        return resp.status, body, resp.headers

    async def login_api(code, phone):
        status, body, _ = await api_json("POST", "/api/auth/login", data={"company_code": code, "phone": phone})
        if status != 200:
            raise Exception(f"Login API failed {status}: {body}")
        token = body.get("token")
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    async def get_emp_access():
        global snapshot_revision, snapshot_direct, snapshot_roles
        status, body, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
        if status != 200:
            raise Exception(f"access read failed {status}: {body}")
        snapshot_revision = body.get("access_revision", 0)
        snapshot_direct = body.get("direct_permission_keys", [])
        snapshot_roles = body.get("role_ids", [])
        return body

    async def save_access(keys):
        global snapshot_revision
        status, body, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
        if status != 200:
            raise Exception(f"access refresh failed {status}: {body}")
        rev = body.get("access_revision", 0)
        role_ids = body.get("role_ids", [])
        payload = {
            "role_ids": role_ids,
            "direct_permission_keys": sorted(list(set(keys))),
            "expected_revision": rev,
            "confirm_super_admin": False,
        }
        status2, body2, _ = await api_json("PUT", f"/api/access-control/users/{emp_id}", headers=owner_headers, data=payload)
        if status2 != 200:
            raise Exception(f"save access failed {status2}: {body2}")

    async def set_sites(site_ids):
        payload = {"user_id": emp_id, "designation_id": emp_designation_id, "assigned_site_ids": site_ids}
        status, body, _ = await api_json("POST", "/api/users/approve", headers=owner_headers, data=payload)
        if status != 200:
            raise Exception(f"set sites failed {status}: {body}")

    async def ui_login(code, phone):
        await page.goto(BASE)
        await page.wait_for_timeout(800)
        await page.locator('[data-testid="login-company-code"]').first.fill(code)
        await page.wait_for_timeout(150)
        await page.locator('[data-testid="login-phone"]').first.fill(phone)
        await page.wait_for_timeout(150)
        await page.locator('[data-testid="login-submit"]').first.click(force=True)
        await page.wait_for_timeout(2200)

    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("Step 1: API auth and snapshot")
        owner_headers = await login_api(OWNER_CODE, OWNER_PHONE)
        emp_headers = await login_api(OWNER_CODE, EMP_PHONE)

        st_users, body_users, _ = await api_json("GET", "/api/users", headers=owner_headers)
        if st_users != 200:
            raise Exception(f"users list failed {st_users}: {body_users}")
        rows = body_users.get("users", [])
        emp = next((u for u in rows if u.get("phone") == EMP_PHONE), None)
        if not emp:
            raise Exception("RBAC126 employee not found")
        emp_id = emp.get("id")
        emp_designation_id = emp.get("designation_id")
        snapshot_sites = list(emp.get("assigned_site_ids", []))
        await get_emp_access()
        print("Employee snapshot captured")

        st_loan, body_loan, _ = await api_json("GET", "/api/loans-v2", headers=owner_headers, params={"status": "active", "limit": 50})
        if st_loan == 200:
            for row in body_loan.get("loans", []):
                if row.get("status") == "active":
                    active_loan_id = row.get("id")
                    break
        print(f"Active loan for UI check: {active_loan_id}")

        print("Step 2: Unknown route desktop and back")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{BASE}/this-route-does-not-exist")
        await page.wait_for_selector('[data-testid="unknown-route-denied"]', timeout=15000)
        await page.screenshot(path="/app/test_reports/screenshots_iter137/automation_output/20261026_171821_2158f56c795a/unknown_route_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        await page.locator('[data-testid="unknown-route-back"]').first.click(force=True)
        await page.wait_for_timeout(800)

        print("Step 3: Unknown route mobile and back")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{BASE}/still-unknown-route")
        await page.wait_for_selector('[data-testid="unknown-route-denied"]', timeout=15000)
        await page.screenshot(path="/app/test_reports/screenshots_iter137/automation_output/20261026_171821_2158f56c795a/unknown_route_mobile.jpeg", type="jpeg", quality=40, full_page=False)
        await page.locator('[data-testid="unknown-route-back"]').first.click(force=True)
        await page.wait_for_timeout(700)

        print("Step 4: Regular login unaffected")
        await ui_login(OWNER_CODE, OWNER_PHONE)
        await page.wait_for_selector('[data-testid="logout-btn"]', timeout=15000)
        await page.locator('[data-testid="logout-btn"]').first.click(force=True)
        await page.wait_for_selector('[data-testid="login-submit"]', timeout=15000)
        print("Owner login+logout works")

        print("Step 5: finance.fd_bg.view and finance.salary.view matrix")
        await save_access([
            "finance.fd_bg.view",
            "finance.salary.view",
            "finance.loan.view",
            "finance.loan.create",
        ])
        await set_sites([])

        await ui_login(OWNER_CODE, EMP_PHONE)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)

        await page.goto(f"{BASE}/fd")
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=15000)
        new_fd_count = await page.locator('[data-testid="new-fd-btn"]').count()
        close_fd_count = await page.locator('[data-testid^="close-fd-"]').count()
        print(f"FD controls visible? new={new_fd_count}, close={close_fd_count}")

        await page.goto(f"{BASE}/salary/slips")
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=15000)
        pay_controls = await page.locator('[data-testid^="pay-btn-"]').count()
        mobile_pay_controls = await page.locator('[data-testid^="mobile-pay-btn-"]').count()
        print(f"Salary pay controls count: desktop={pay_controls}, mobile={mobile_pay_controls}")

        await page.goto(f"{BASE}/salary/staff")
        await page.wait_for_selector('[data-testid="staff-master-page"]', timeout=15000)
        edit_staff = await page.locator('[data-testid^="edit-staff-"]').count()
        delete_staff = await page.locator('[data-testid^="delete-staff-"]').count()
        print(f"Salary staff controls count: edit={edit_staff}, delete={delete_staff}")

        print("Step 6: loan view+create action set")
        await page.goto(f"{BASE}/loans")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=15000)
        new_loan_btn = await page.locator('[data-testid="new-loan-btn"]').count()
        print(f"New loan button count (view+create): {new_loan_btn}")

        if active_loan_id:
            card = page.locator(f'[data-testid="loan-card-{active_loan_id}"]').first
            if await card.count() > 0:
                await card.click(force=True)
            else:
                any_card = page.locator('[data-testid^="loan-card-"]').first
                await any_card.click(force=True)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
            create_actions = {
                "drawdown": await page.locator('[data-testid="loan-open-drawdown"]').count(),
                "payment": await page.locator('[data-testid="loan-open-payment"]').count(),
                "refund": await page.locator('[data-testid="loan-open-refund"]').count(),
            }
            edit_actions_hidden = {
                "rate": await page.locator('[data-testid="loan-open-rate"]').count(),
                "override": await page.locator('[data-testid="loan-open-override"]').count(),
                "close": await page.locator('[data-testid="loan-open-close"]').count(),
            }
            print(f"Loan create-action visibility: {create_actions}")
            print(f"Loan edit-action visibility while create-only: {edit_actions_hidden}")

        print("Step 7: loan view+edit action set")
        await save_access(["finance.loan.view", "finance.loan.edit", "finance.salary.view", "finance.fd_bg.view"])
        await page.goto(f"{BASE}/loans")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=15000)
        new_loan_btn_edit = await page.locator('[data-testid="new-loan-btn"]').count()
        print(f"New loan button count (view+edit): {new_loan_btn_edit}")

        if active_loan_id:
            card2 = page.locator(f'[data-testid="loan-card-{active_loan_id}"]').first
            if await card2.count() > 0:
                await card2.click(force=True)
            else:
                await page.locator('[data-testid^="loan-card-"]').first.click(force=True)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
            edit_actions = {
                "rate": await page.locator('[data-testid="loan-open-rate"]').count(),
                "override": await page.locator('[data-testid="loan-open-override"]').count(),
                "close": await page.locator('[data-testid="loan-open-close"]').count(),
            }
            create_actions_hidden = {
                "drawdown": await page.locator('[data-testid="loan-open-drawdown"]').count(),
                "payment": await page.locator('[data-testid="loan-open-payment"]').count(),
                "refund": await page.locator('[data-testid="loan-open-refund"]').count(),
            }
            print(f"Loan edit-action visibility: {edit_actions}")
            print(f"Loan create-action visibility while edit-only: {create_actions_hidden}")

            if edit_actions.get("rate", 0) > 0:
                await page.locator('[data-testid="loan-open-rate"]').first.click(force=True)
                await page.wait_for_timeout(400)
                dlg_count = await page.locator('[data-testid="loan-action-dialog"]').count()
                save_btn_count = await page.locator('[data-testid="loan-action-save"]').count()
                print(f"Loan edit modal visible: dialog={dlg_count}, save_btn={save_btn_count}")
                if await page.locator('[data-testid="loan-action-cancel"]').count() > 0:
                    await page.locator('[data-testid="loan-action-cancel"]').first.click(force=True)
                    await page.wait_for_timeout(300)

        print("Step 8: mobile sidebar overlay stability after resize")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{BASE}/reports/loan-interest")
        await page.wait_for_timeout(600)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(900)

        closed_state = await page.evaluate("""() => {
          const sidebar = document.querySelector('[data-testid="app-sidebar"]');
          if (!sidebar) return {present:false};
          const cls = sidebar.className || '';
          const rect = sidebar.getBoundingClientRect();
          const hiddenByClass = cls.includes('-translate-x-full') || cls.includes('invisible');
          return {present:true, hiddenByClass, cls, left: rect.left, right: rect.right};
        }""")
        print(f"Sidebar closed state after resize: {closed_state}")

        await page.locator('[data-testid="mobile-menu-btn"]').first.click(force=True)
        await page.wait_for_timeout(400)
        overlay_count = await page.locator('[data-testid="mobile-menu-overlay"]').count()
        print(f"Overlay after open: {overlay_count}")

        if overlay_count > 0:
            await page.locator('[data-testid="mobile-menu-overlay"]').first.click(force=True)
            await page.wait_for_timeout(450)

        await page.locator('[data-testid="mobile-menu-btn"]').first.click(force=True)
        await page.wait_for_timeout(250)
        await page.locator('[data-testid="mobile-menu-close-button"]').first.click(force=True)
        await page.wait_for_timeout(450)

        post_close = await page.evaluate("""() => {
          const sidebar = document.querySelector('[data-testid="app-sidebar"]');
          if (!sidebar) return {present:false};
          const cls = sidebar.className || '';
          return {present:true, hiddenByClass: cls.includes('-translate-x-full') || cls.includes('invisible'), cls};
        }""")
        print(f"Sidebar final closed state: {post_close}")

        await page.screenshot(path="/app/test_reports/screenshots_iter137/automation_output/20261026_171821_2158f56c795a/mobile_sidebar_state.jpeg", type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI matrix execution completed")

    except Exception as e:
        print(f"UI matrix failed: {str(e)}")

    finally:
        try:
            if owner_headers and emp_id:
                # restore original access
                status_cur, body_cur, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
                if status_cur == 200:
                    rev = body_cur.get("access_revision", 0)
                    payload = {
                        "role_ids": snapshot_roles,
                        "direct_permission_keys": snapshot_direct,
                        "expected_revision": rev,
                        "confirm_super_admin": False,
                    }
                    await api_json("PUT", f"/api/access-control/users/{emp_id}", headers=owner_headers, data=payload)
                if emp_designation_id:
                    await api_json("POST", "/api/users/approve", headers=owner_headers, data={
                        "user_id": emp_id,
                        "designation_id": emp_designation_id,
                        "assigned_site_ids": snapshot_sites,
                    })
                print("Employee grants/sites restored")
        except Exception as re:
            print(f"Restore failed: {str(re)}")

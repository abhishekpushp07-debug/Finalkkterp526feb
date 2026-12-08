async def run_test(page, output_dir, page_url):
    import json
    from urllib.parse import urlencode

    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_PHONE = "9000000126"

    owner_headers = {}
    emp_id = None
    emp_designation_id = None
    snapshot_direct = []
    snapshot_roles = []
    snapshot_sites = []
    active_loan_id = None

    async def api_json(method, path, headers=None, data=None, params=None):
        kwargs = {}
        if headers:
            kwargs["headers"] = headers
        if data is not None:
            kwargs["data"] = data
        if params:
            path = f"{path}?{urlencode(params, doseq=True)}"
        resp = await page.request.fetch(f"{BASE}{path}", method=method, **kwargs)
        txt = await resp.text()
        try:
            body = json.loads(txt)
        except Exception:
            body = {"raw": txt[:500]}
        return resp.status, body, resp.headers

    async def login_api(code, phone):
        status, body, _ = await api_json("POST", "/api/auth/login", data={"company_code": code, "phone": phone})
        if status != 200:
            raise Exception(f"Login API failed {status}: {body}")
        return {"Authorization": f"Bearer {body.get('token')}", "Content-Type": "application/json"}

    async def save_access(keys):
        st, body, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
        if st != 200:
            raise Exception(f"read access failed {st}: {body}")
        payload = {
            "role_ids": body.get("role_ids", []),
            "direct_permission_keys": sorted(list(set(keys))),
            "expected_revision": body.get("access_revision", 0),
            "confirm_super_admin": False,
        }
        st2, body2, _ = await api_json("PUT", f"/api/access-control/users/{emp_id}", headers=owner_headers, data=payload)
        if st2 != 200:
            raise Exception(f"save access failed {st2}: {body2}")

    async def set_sites(site_ids):
        payload = {"user_id": emp_id, "designation_id": emp_designation_id, "assigned_site_ids": site_ids}
        st, body, _ = await api_json("POST", "/api/users/approve", headers=owner_headers, data=payload)
        if st != 200:
            raise Exception(f"set sites failed {st}: {body}")

    async def ui_login(code, phone):
        await page.goto(f"{BASE}/login")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.locator('[data-testid="login-company-code"]').first.fill(code)
        await page.wait_for_timeout(150)
        await page.locator('[data-testid="login-phone"]').first.fill(phone)
        await page.wait_for_timeout(150)
        await page.locator('[data-testid="login-submit"]').first.click(force=True)
        await page.wait_for_timeout(2500)

    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("Step 1: API snapshot")
        owner_headers = await login_api(OWNER_CODE, OWNER_PHONE)
        st_users, users_body, _ = await api_json("GET", "/api/users", headers=owner_headers)
        if st_users != 200:
            raise Exception(f"users list failed {st_users}: {users_body}")
        emp = next((u for u in users_body.get("users", []) if u.get("phone") == EMP_PHONE), None)
        if not emp:
            raise Exception("RBAC126 employee not found")
        emp_id = emp.get("id")
        emp_designation_id = emp.get("designation_id")
        snapshot_sites = list(emp.get("assigned_site_ids", []))

        st_ac, ac_body, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
        if st_ac != 200:
            raise Exception(f"access snapshot failed {st_ac}: {ac_body}")
        snapshot_direct = ac_body.get("direct_permission_keys", [])
        snapshot_roles = ac_body.get("role_ids", [])

        st_loan, loan_body, _ = await api_json("GET", "/api/loans-v2", headers=owner_headers, params={"status": "active", "limit": 50})
        if st_loan == 200:
            active = [l for l in loan_body.get("loans", []) if l.get("status") == "active"]
            if active:
                active_loan_id = active[0].get("id")
        print(f"Active loan id: {active_loan_id}")

        print("Step 2: regular owner login unaffected")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await ui_login(OWNER_CODE, OWNER_PHONE)
        current_url = page.url
        print(f"Owner post-login URL: {current_url}")
        if "/dashboard" not in current_url:
            raise Exception(f"Owner login did not route to dashboard: {current_url}")

        await page.evaluate("""() => { localStorage.clear(); sessionStorage.clear(); }""")
        await page.goto(f"{BASE}/login")
        await page.wait_for_selector('[data-testid="login-submit"]', timeout=15000)

        print("Step 3: employee permission set A (fd view + salary view + loan view/create)")
        await save_access(["finance.fd_bg.view", "finance.salary.view", "finance.loan.view", "finance.loan.create"])
        await set_sites([])

        await ui_login(OWNER_CODE, EMP_PHONE)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)

        await page.goto(f"{BASE}/fd")
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=15000)
        new_fd = await page.locator('[data-testid="new-fd-btn"]').count()
        close_fd = await page.locator('[data-testid^="close-fd-"]').count()
        print(f"FD control counts: new={new_fd}, close={close_fd}")

        await page.goto(f"{BASE}/salary/slips")
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=15000)
        pay_desktop = await page.locator('[data-testid^="pay-btn-"]').count()
        pay_mobile = await page.locator('[data-testid^="mobile-pay-btn-"]').count()
        print(f"Salary pay controls counts: desktop={pay_desktop}, mobile={pay_mobile}")

        await page.goto(f"{BASE}/salary/staff")
        await page.wait_for_selector('[data-testid="staff-master-page"]', timeout=15000)
        edit_staff = await page.locator('[data-testid^="edit-staff-"]').count()
        del_staff = await page.locator('[data-testid^="delete-staff-"]').count()
        print(f"Salary staff action counts: edit={edit_staff}, delete={del_staff}")

        await page.goto(f"{BASE}/loans")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=15000)
        new_loan_create = await page.locator('[data-testid="new-loan-btn"]').count()
        print(f"Loan new button with create grant: {new_loan_create}")

        if active_loan_id:
            loan_card = page.locator(f'[data-testid="loan-card-{active_loan_id}"]').first
            if await loan_card.count() == 0:
                loan_card = page.locator('[data-testid^="loan-card-"]').first
            await loan_card.click(force=True)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
            create_actions = {
                "drawdown": await page.locator('[data-testid="loan-open-drawdown"]').count(),
                "payment": await page.locator('[data-testid="loan-open-payment"]').count(),
                "refund": await page.locator('[data-testid="loan-open-refund"]').count(),
            }
            edit_actions = {
                "rate": await page.locator('[data-testid="loan-open-rate"]').count(),
                "override": await page.locator('[data-testid="loan-open-override"]').count(),
                "close": await page.locator('[data-testid="loan-open-close"]').count(),
            }
            print(f"Loan action matrix (view+create): create={create_actions}, edit={edit_actions}")

        print("Step 4: employee permission set B (loan view+edit)")
        await save_access(["finance.loan.view", "finance.loan.edit", "finance.salary.view", "finance.fd_bg.view"])

        await page.goto(f"{BASE}/loans")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=15000)
        new_loan_edit = await page.locator('[data-testid="new-loan-btn"]').count()
        print(f"Loan new button with edit-only: {new_loan_edit}")

        if active_loan_id:
            loan_card2 = page.locator(f'[data-testid="loan-card-{active_loan_id}"]').first
            if await loan_card2.count() == 0:
                loan_card2 = page.locator('[data-testid^="loan-card-"]').first
            await loan_card2.click(force=True)
            await page.wait_for_selector('[data-testid="loan-lifecycle-detail"]', timeout=15000)
            create_actions2 = {
                "drawdown": await page.locator('[data-testid="loan-open-drawdown"]').count(),
                "payment": await page.locator('[data-testid="loan-open-payment"]').count(),
                "refund": await page.locator('[data-testid="loan-open-refund"]').count(),
            }
            edit_actions2 = {
                "rate": await page.locator('[data-testid="loan-open-rate"]').count(),
                "override": await page.locator('[data-testid="loan-open-override"]').count(),
                "close": await page.locator('[data-testid="loan-open-close"]').count(),
            }
            print(f"Loan action matrix (view+edit): create={create_actions2}, edit={edit_actions2}")

            if edit_actions2.get("rate", 0) > 0:
                await page.locator('[data-testid="loan-open-rate"]').first.click(force=True)
                await page.wait_for_timeout(300)
                modal_count = await page.locator('[data-testid="loan-action-dialog"]').count()
                save_count = await page.locator('[data-testid="loan-action-save"]').count()
                print(f"Loan edit modal visibility: dialog={modal_count}, save_button={save_count}")
                if await page.locator('[data-testid="loan-action-cancel"]').count() > 0:
                    await page.locator('[data-testid="loan-action-cancel"]').first.click(force=True)
                    await page.wait_for_timeout(200)

        print("Step 5: mobile overlay check")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{BASE}/reports/loan-interest")
        await page.wait_for_timeout(500)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(900)

        closed = await page.evaluate("""() => {
          const side = document.querySelector('[data-testid="app-sidebar"]');
          if (!side) return {exists:false};
          const c = side.className || '';
          return {exists:true, hidden:(c.includes('-translate-x-full') || c.includes('invisible')), classes:c};
        }""")
        print(f"Sidebar closed state after resize: {closed}")

        await page.locator('[data-testid="mobile-menu-btn"]').first.click(force=True)
        await page.wait_for_timeout(300)
        overlay = await page.locator('[data-testid="mobile-menu-overlay"]').count()
        print(f"Overlay count when open: {overlay}")

        if overlay > 0:
            await page.locator('[data-testid="mobile-menu-overlay"]').first.click(force=True)
            await page.wait_for_timeout(350)

        await page.locator('[data-testid="mobile-menu-btn"]').first.click(force=True)
        await page.wait_for_timeout(250)
        await page.locator('[data-testid="mobile-menu-close-button"]').first.click(force=True)
        await page.wait_for_timeout(350)

        closed2 = await page.evaluate("""() => {
          const side = document.querySelector('[data-testid="app-sidebar"]');
          if (!side) return {exists:false};
          const c = side.className || '';
          return {exists:true, hidden:(c.includes('-translate-x-full') || c.includes('invisible')), classes:c};
        }""")
        print(f"Sidebar closed state final: {closed2}")
        await page.screenshot(path="/app/test_reports/screenshots_iter137/automation_output/20261026_171924_61fcc09618bc/mobile_sidebar_state.jpeg", type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI matrix completed")

    except Exception as e:
        print(f"UI matrix failed: {str(e)}")

    finally:
        try:
            if owner_headers and emp_id:
                st_now, now_body, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
                if st_now == 200:
                    payload = {
                        "role_ids": snapshot_roles,
                        "direct_permission_keys": snapshot_direct,
                        "expected_revision": now_body.get("access_revision", 0),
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

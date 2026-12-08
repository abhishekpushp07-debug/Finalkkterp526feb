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
    active_v2_loan_id = None
    active_v2_loan_name = None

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
        st, body, _ = await api_json("POST", "/api/auth/login", data={"company_code": code, "phone": phone})
        if st != 200:
            raise Exception(f"login api failed {st}: {body}")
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
        await page.locator('[data-testid="login-phone"]').first.fill(phone)
        await page.locator('[data-testid="login-submit"]').first.click(force=True)
        await page.wait_for_timeout(2400)

    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        print("Step 1: snapshot")
        owner_headers = await login_api(OWNER_CODE, OWNER_PHONE)
        st_users, users_body, _ = await api_json("GET", "/api/users", headers=owner_headers)
        if st_users != 200:
            raise Exception(f"users failed {st_users}: {users_body}")
        emp = next((u for u in users_body.get("users", []) if u.get("phone") == EMP_PHONE), None)
        if not emp:
            raise Exception("employee not found")
        emp_id = emp.get("id")
        emp_designation_id = emp.get("designation_id")
        snapshot_sites = list(emp.get("assigned_site_ids", []))

        st_a, body_a, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", headers=owner_headers)
        if st_a != 200:
            raise Exception(f"access read failed {st_a}: {body_a}")
        snapshot_direct = body_a.get("direct_permission_keys", [])
        snapshot_roles = body_a.get("role_ids", [])

        st_loan, loan_body, _ = await api_json("GET", "/api/loans-v2", headers=owner_headers, params={"status": "active", "limit": 100})
        if st_loan == 200:
            for row in loan_body.get("loans", []):
                lid = row.get("id")
                if not lid:
                    continue
                st_detail, detail, _ = await api_json("GET", f"/api/loans-v2/{lid}", headers=owner_headers)
                if st_detail == 200 and detail.get("status") == "active" and detail.get("interest_contract_version") == 2:
                    active_v2_loan_id = lid
                    active_v2_loan_name = detail.get("loan_name")
                    break
        print(f"Active V2 loan selected: {active_v2_loan_id} / {active_v2_loan_name}")

        print("Step 2: owner login unaffected")
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await ui_login(OWNER_CODE, OWNER_PHONE)
        print(f"Owner login URL: {page.url}")
        await page.evaluate("""() => { localStorage.clear(); sessionStorage.clear(); }""")

        print("Step 3: set A permissions and run FD/Salary checks")
        await save_access(["finance.fd_bg.view", "finance.salary.view", "finance.loan.view", "finance.loan.create"])
        await set_sites([])

        await ui_login(OWNER_CODE, EMP_PHONE)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=15000)

        await page.goto(f"{BASE}/fd")
        await page.wait_for_selector('[data-testid="fd-page"]', timeout=15000)
        fd_new = await page.locator('[data-testid="new-fd-btn"]').count()
        fd_close = await page.locator('[data-testid^="close-fd-"]').count()
        print(f"FD controls: new={fd_new}, close={fd_close}")

        await page.goto(f"{BASE}/salary/slips")
        await page.wait_for_selector('[data-testid="salary-slips-page"]', timeout=15000)
        pay1 = await page.locator('[data-testid^="pay-btn-"]').count()
        pay2 = await page.locator('[data-testid^="mobile-pay-btn-"]').count()
        print(f"Salary pay controls: desktop={pay1}, mobile={pay2}")

        await page.goto(f"{BASE}/salary/staff")
        await page.wait_for_selector('[data-testid="staff-master-page"]', timeout=15000)
        st_edit = await page.locator('[data-testid^="edit-staff-"]').count()
        st_del = await page.locator('[data-testid^="delete-staff-"]').count()
        print(f"Staff controls: edit={st_edit}, delete={st_del}")

        print("Step 4: loan matrix set A create")
        await page.goto(f"{BASE}/loans")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=15000)
        new_btn_a = await page.locator('[data-testid="new-loan-btn"]').count()
        print(f"New loan button setA: {new_btn_a}")

        if active_v2_loan_id:
            if active_v2_loan_name:
                await page.locator('[data-testid="loan-search"]').first.fill(active_v2_loan_name)
                await page.wait_for_timeout(700)
            card = page.locator(f'[data-testid="loan-card-{active_v2_loan_id}"]').first
            if await card.count() > 0:
                await card.click(force=True)
                await page.wait_for_timeout(1200)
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
                print(f"Loan actions setA create={create_actions}, edit={edit_actions}")
            else:
                print("Active V2 loan card not visible in current page/filter")
        else:
            print("No active V2 loan found; create/edit action matrix remains pending")

        print("Step 5: loan matrix set B edit")
        await save_access(["finance.loan.view", "finance.loan.edit", "finance.salary.view", "finance.fd_bg.view"])
        await page.goto(f"{BASE}/loans")
        await page.wait_for_selector('[data-testid="loans-page"]', timeout=15000)
        new_btn_b = await page.locator('[data-testid="new-loan-btn"]').count()
        print(f"New loan button setB(edit): {new_btn_b}")

        if active_v2_loan_id:
            if active_v2_loan_name:
                await page.locator('[data-testid="loan-search"]').first.fill(active_v2_loan_name)
                await page.wait_for_timeout(700)
            card2 = page.locator(f'[data-testid="loan-card-{active_v2_loan_id}"]').first
            if await card2.count() > 0:
                await card2.click(force=True)
                await page.wait_for_timeout(1200)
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
                print(f"Loan actions setB create={create_actions2}, edit={edit_actions2}")
                if edit_actions2.get("rate", 0) > 0:
                    await page.locator('[data-testid="loan-open-rate"]').first.click(force=True)
                    await page.wait_for_timeout(300)
                    dlg = await page.locator('[data-testid="loan-action-dialog"]').count()
                    save_btn = await page.locator('[data-testid="loan-action-save"]').count()
                    print(f"Rate modal visibility: dialog={dlg}, save={save_btn}")
                    if await page.locator('[data-testid="loan-action-cancel"]').count() > 0:
                        await page.locator('[data-testid="loan-action-cancel"]').first.click(force=True)
                        await page.wait_for_timeout(200)

        print("Step 6: mobile overlay transition check")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{BASE}/reports/loan-interest")
        await page.wait_for_timeout(600)
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(900)

        state1 = await page.evaluate("""() => {
          const side = document.querySelector('[data-testid="app-sidebar"]');
          if (!side) return {exists:false};
          const c = side.className || '';
          return {exists:true, hidden:(c.includes('-translate-x-full') || c.includes('invisible')), cls:c};
        }""")
        print(f"Sidebar after resize: {state1}")

        await page.locator('[data-testid="mobile-menu-btn"]').first.click(force=True)
        await page.wait_for_timeout(300)
        ov = await page.locator('[data-testid="mobile-menu-overlay"]').count()
        print(f"Overlay when open: {ov}")
        if ov > 0:
            await page.locator('[data-testid="mobile-menu-overlay"]').first.click(force=True)
            await page.wait_for_timeout(350)

        await page.locator('[data-testid="mobile-menu-btn"]').first.click(force=True)
        await page.wait_for_timeout(250)
        await page.locator('[data-testid="mobile-menu-close-button"]').first.click(force=True)
        await page.wait_for_timeout(350)

        state2 = await page.evaluate("""() => {
          const side = document.querySelector('[data-testid="app-sidebar"]');
          if (!side) return {exists:false};
          const c = side.className || '';
          return {exists:true, hidden:(c.includes('-translate-x-full') || c.includes('invisible')), cls:c};
        }""")
        print(f"Sidebar final closed state: {state2}")
        await page.screenshot(path="/app/test_reports/screenshots_iter137/automation_output/20261026_172043_bec134414cd0/mobile_sidebar_state.jpeg", type="jpeg", quality=40, full_page=False)

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI targeted run completed")

    except Exception as e:
        print(f"UI targeted run failed: {str(e)}")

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

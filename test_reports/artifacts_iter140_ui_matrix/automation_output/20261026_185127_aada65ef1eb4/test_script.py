async def run_test(page, output_dir, page_url):
    import re

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    emp_phone = "9000000126"

    owner_token = None
    emp_snapshot = {}

    async def api_json(resp):
        try:
            return await resp.json()
        except Exception:
            txt = await resp.text()
            return {"raw": txt[:500]}

    async def owner_login_api():
        global owner_token
        resp = await page.request.post(f"{base_url}/api/auth/login", data={"company_code": owner_code, "phone": owner_phone})
        body = await api_json(resp)
        if resp.status != 200:
            raise Exception(f"Owner login failed: {resp.status} {body}")
        owner_token = body.get("token")
        if not owner_token:
            raise Exception("Owner token missing")
        print("API STEP: owner login success")

    async def owner_req(method, path, data=None):
        headers = {"Authorization": f"Bearer {owner_token}", "Content-Type": "application/json"}
        url = f"{base_url}{path}"
        if method == "GET":
            r = await page.request.get(url, headers=headers)
        elif method == "POST":
            r = await page.request.post(url, headers=headers, data=data)
        elif method == "PUT":
            r = await page.request.put(url, headers=headers, data=data)
        else:
            raise Exception(f"Unsupported method {method}")
        return r

    async def setup_employee_snapshot_and_reset():
        global emp_snapshot
        users_resp = await owner_req("GET", "/api/users")
        users_body = await api_json(users_resp)
        users = users_body.get("users", [])
        emp = next((u for u in users if u.get("phone") == emp_phone), None)
        if not emp:
            raise Exception("Employee 9000000126 not found")

        access_resp = await owner_req("GET", f"/api/access-control/users/{emp['id']}")
        access = await api_json(access_resp)
        if access_resp.status != 200:
            raise Exception(f"Access get failed {access_resp.status} {access}")

        emp_snapshot = {
            "id": emp["id"],
            "designation_id": emp.get("designation_id"),
            "assigned_site_ids": list(emp.get("assigned_site_ids", [])),
            "role_ids": list(access.get("role_ids", [])),
            "direct_permission_keys": list(access.get("direct_permission_keys", [])),
            "access_revision": access.get("access_revision"),
        }

        put_resp = await owner_req("PUT", f"/api/access-control/users/{emp_snapshot['id']}", data={
            "role_ids": [],
            "direct_permission_keys": [],
            "expected_revision": emp_snapshot["access_revision"],
            "confirm_super_admin": False,
        })
        put_body = await api_json(put_resp)
        if put_resp.status != 200:
            raise Exception(f"Reset grants failed {put_resp.status} {put_body}")

        sites_resp = await owner_req("GET", "/api/sites")
        sites_body = await api_json(sites_resp)
        sites = sites_body.get("sites", [])
        if len(sites) < 2:
            raise Exception("Need at least 2 sites")
        site_a = sites[0].get("id")
        site_b = sites[1].get("id")

        approve_resp = await owner_req("POST", "/api/users/approve", data={
            "user_id": emp_snapshot["id"],
            "designation_id": emp_snapshot["designation_id"],
            "assigned_site_ids": [site_a],
        })
        approve_body = await api_json(approve_resp)
        if approve_resp.status != 200:
            raise Exception(f"Set assigned site failed {approve_resp.status} {approve_body}")

        print(f"API STEP: employee snapshot saved; assigned site_a={site_a} site_b={site_b}")
        return site_a, site_b

    async def set_direct_permissions(keys):
        access_resp = await owner_req("GET", f"/api/access-control/users/{emp_snapshot['id']}")
        access = await api_json(access_resp)
        if access_resp.status != 200:
            raise Exception(f"Refresh access failed {access_resp.status} {access}")
        put_resp = await owner_req("PUT", f"/api/access-control/users/{emp_snapshot['id']}", data={
            "role_ids": access.get("role_ids", []),
            "direct_permission_keys": sorted(list(set(keys))),
            "expected_revision": access.get("access_revision"),
            "confirm_super_admin": False,
        })
        put_body = await api_json(put_resp)
        if put_resp.status != 200:
            raise Exception(f"Set permissions failed {put_resp.status} {put_body}")
        print(f"API STEP: set {len(keys)} direct permissions")

    async def restore_employee():
        try:
            access_resp = await owner_req("GET", f"/api/access-control/users/{emp_snapshot['id']}")
            access = await api_json(access_resp)
            if access_resp.status == 200:
                put_resp = await owner_req("PUT", f"/api/access-control/users/{emp_snapshot['id']}", data={
                    "role_ids": emp_snapshot.get("role_ids", []),
                    "direct_permission_keys": emp_snapshot.get("direct_permission_keys", []),
                    "expected_revision": access.get("access_revision"),
                    "confirm_super_admin": False,
                })
                print(f"CLEANUP: restore grants status={put_resp.status}")

            if emp_snapshot.get("designation_id"):
                approve_resp = await owner_req("POST", "/api/users/approve", data={
                    "user_id": emp_snapshot["id"],
                    "designation_id": emp_snapshot.get("designation_id"),
                    "assigned_site_ids": emp_snapshot.get("assigned_site_ids", []),
                })
                print(f"CLEANUP: restore sites status={approve_resp.status}")
        except Exception as cleanup_err:
            print(f"CLEANUP ERROR: {cleanup_err}")

    async def ui_login_employee():
        await page.goto(base_url, wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(600)
        await page.locator('[data-testid="login-company-code"]').fill(owner_code)
        await page.locator('[data-testid="login-phone"]').fill(emp_phone)
        await page.locator('[data-testid="login-submit"]').click(force=True)
        await page.wait_for_timeout(2500)
        print(f"UI STEP: employee login URL={page.url}")

    async def ui_logout_if_present():
        try:
            if await page.locator('[data-testid="logout-btn"]').count() > 0:
                await page.locator('[data-testid="logout-btn"]').click(force=True)
                await page.wait_for_timeout(1200)
        except Exception:
            pass

    async def gather_permissions():
        catalog_resp = await owner_req("GET", "/api/access-control/catalog")
        catalog_body = await api_json(catalog_resp)
        perms = [p.get("key") for p in catalog_body.get("permissions", []) if p.get("key")]
        return perms

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await owner_login_api()
        site_a, site_b = await setup_employee_snapshot_and_reset()
        perms = await gather_permissions()
        print(f"API STEP: catalog permission keys={len(perms)}")

        # Scenario 1: Salary view-only + FD view + P2 view/create + Units create(view), Vehicle view only
        s1 = []
        s1 += [k for k in perms if k.startswith("finance.salary.") and k.endswith(".view")]
        s1 += [k for k in perms if k.startswith("finance.fd_bg.") and k.endswith(".view")]
        s1 += [k for k in perms if k.startswith("finance.p2.") and (k.endswith(".view") or k.endswith(".create"))]
        s1 += [k for k in perms if k.startswith("masters.units.") and (k.endswith(".view") or k.endswith(".create"))]
        s1 += [k for k in perms if k.startswith("masters.vehicles.") and k.endswith(".view")]
        s1 += [k for k in perms if k.startswith("reports.") and k.endswith(".view")]
        await set_direct_permissions(sorted(set(s1)))

        await ui_login_employee()

        # salary page checks
        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        salary_home = await page.locator('[data-testid="salary-home"]').count()
        run_nav = await page.locator('[data-testid="salary-nav-payroll-run"]').count()
        print(f"CHECK salary-home visible={salary_home>0}, payroll-run-nav visible={run_nav>0}")

        # FD checks: view only should hide create/close
        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        fd_new = await page.locator('[data-testid="new-fd-btn"]').count()
        close_text_btn = await page.get_by_role("button", name="Close", exact=True).count()
        print(f"CHECK FD view-only new-fd-btn visible={fd_new>0}, close-button visible={close_text_btn>0}")

        # P2 checks
        await page.goto(f"{base_url}/p2", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        p2_new = await page.locator('[data-testid="new-deal-btn"]').count()
        cancel_btn = await page.get_by_role("button", name=re.compile("cancel", re.I)).count()
        apply_filters = await page.locator('[data-testid="apply-filters-btn"]').count()
        print(f"CHECK P2 create new-deal-btn visible={p2_new>0}, apply-filters visible={apply_filters>0}, cancel-visible={cancel_btn>0}")

        # Shared masters units/vehicles
        await page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        unit_new = await page.locator('[data-testid="new-unit-btn"]').count()
        tab_vehicles = await page.locator('[data-testid="tab-vehicles"]').count()
        vehicle_new = await page.locator('[data-testid="new-vehicle-btn"]').count()
        vehicle_edit = await page.locator('[data-testid^="edit-vehicle-"]').count()
        print(f"CHECK Masters units create visible={unit_new>0}, tab-vehicles visible={tab_vehicles>0}, new-vehicle visible={vehicle_new>0}, edit-vehicle visible={vehicle_edit>0}")

        # Reports with view-only should not expose export controls
        await page.goto(f"{base_url}/reports", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1600)
        report_testids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el=>el.getAttribute('data-testid'))""")
        export_testids = [t for t in report_testids if t and 'export' in t.lower()]
        print(f"CHECK reports view-only export testids={export_testids[:20]}")

        # Scenario 2: add explicit reports.export.export and verify export controls appear where available
        s2 = sorted(set(s1 + (["reports.export.export"] if "reports.export.export" in perms else [])))
        await set_direct_permissions(s2)
        await page.goto(f"{base_url}/reports", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1600)
        report_testids2 = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el=>el.getAttribute('data-testid'))""")
        export_testids2 = [t for t in report_testids2 if t and 'export' in t.lower()]
        print(f"CHECK reports with export grant export testids={export_testids2[:20]}")

        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix/automation_output/20261026_185127_aada65ef1eb4/desktop_matrix_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)

        # Mobile check on same grants
        await ui_logout_if_present()
        await page.set_viewport_size({"width": 390, "height": 844})
        await ui_login_employee()

        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        m_fd_new = await page.locator('[data-testid="new-fd-btn"]').count()

        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        m_run_nav = await page.locator('[data-testid="salary-nav-payroll-run"]').count()

        print(f"MOBILE CHECK fd-new visible={m_fd_new>0}, salary-payroll-run-nav visible={m_run_nav>0}")
        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix/automation_output/20261026_185127_aada65ef1eb4/mobile_matrix_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI MATRIX RESULT: SUCCESS")
    except Exception as e:
        print(f"UI MATRIX RESULT: FAILURE - {str(e)}")
    finally:
        try:
            await restore_employee()
        except Exception as final_err:
            print(f"FINAL CLEANUP FAILURE: {final_err}")

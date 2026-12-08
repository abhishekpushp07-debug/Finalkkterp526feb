async def run_test(page, output_dir, page_url):
    import re

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    emp_phone = "9000000126"

    owner_token = None
    emp_snapshot = None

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
        print("API owner login ok")

    async def owner_req(method, path, data=None):
        headers = {"Authorization": f"Bearer {owner_token}", "Content-Type": "application/json"}
        url = f"{base_url}{path}"
        if method == "GET":
            return await page.request.get(url, headers=headers)
        if method == "POST":
            return await page.request.post(url, headers=headers, data=data)
        if method == "PUT":
            return await page.request.put(url, headers=headers, data=data)
        raise Exception("bad method")

    async def get_employee_row():
        users_resp = await owner_req("GET", "/api/users")
        users_body = await api_json(users_resp)
        users = users_body.get("users", [])
        print(f"users returned={len(users)}")
        emp = next((u for u in users if str(u.get("phone")) == emp_phone), None)
        return emp

    async def setup_snapshot():
        global emp_snapshot
        emp = await get_employee_row()
        if not emp:
            raise Exception("employee not found in /api/users")
        access_resp = await owner_req("GET", f"/api/access-control/users/{emp['id']}")
        access = await api_json(access_resp)
        if access_resp.status != 200:
            raise Exception(f"get access failed {access_resp.status} {access}")

        emp_snapshot = {
            "id": emp["id"],
            "designation_id": emp.get("designation_id"),
            "assigned_site_ids": list(emp.get("assigned_site_ids", [])),
            "role_ids": list(access.get("role_ids", [])),
            "direct_permission_keys": list(access.get("direct_permission_keys", [])),
            "access_revision": access.get("access_revision"),
        }

        reset_resp = await owner_req("PUT", f"/api/access-control/users/{emp_snapshot['id']}", data={
            "role_ids": [],
            "direct_permission_keys": [],
            "expected_revision": emp_snapshot["access_revision"],
            "confirm_super_admin": False,
        })
        reset_body = await api_json(reset_resp)
        if reset_resp.status != 200:
            raise Exception(f"reset grants failed {reset_resp.status} {reset_body}")

        sites_resp = await owner_req("GET", "/api/sites")
        sites_body = await api_json(sites_resp)
        sites = sites_body.get("sites", [])
        site_a = sites[0]["id"]

        ap_resp = await owner_req("POST", "/api/users/approve", data={
            "user_id": emp_snapshot["id"],
            "designation_id": emp_snapshot["designation_id"],
            "assigned_site_ids": [site_a],
        })
        ap_body = await api_json(ap_resp)
        if ap_resp.status != 200:
            raise Exception(f"assign site failed {ap_resp.status} {ap_body}")

        print(f"snapshot ready site_a={site_a}")

    async def set_permissions(keys):
        access_resp = await owner_req("GET", f"/api/access-control/users/{emp_snapshot['id']}")
        access = await api_json(access_resp)
        put_resp = await owner_req("PUT", f"/api/access-control/users/{emp_snapshot['id']}", data={
            "role_ids": access.get("role_ids", []),
            "direct_permission_keys": sorted(list(set(keys))),
            "expected_revision": access.get("access_revision"),
            "confirm_super_admin": False,
        })
        put_body = await api_json(put_resp)
        if put_resp.status != 200:
            raise Exception(f"set permissions failed {put_resp.status} {put_body}")
        print(f"permissions set count={len(set(keys))}")

    async def restore_state():
        if not emp_snapshot:
            return
        try:
            access_resp = await owner_req("GET", f"/api/access-control/users/{emp_snapshot['id']}")
            access = await api_json(access_resp)
            if access_resp.status == 200:
                await owner_req("PUT", f"/api/access-control/users/{emp_snapshot['id']}", data={
                    "role_ids": emp_snapshot["role_ids"],
                    "direct_permission_keys": emp_snapshot["direct_permission_keys"],
                    "expected_revision": access.get("access_revision"),
                    "confirm_super_admin": False,
                })
            await owner_req("POST", "/api/users/approve", data={
                "user_id": emp_snapshot["id"],
                "designation_id": emp_snapshot["designation_id"],
                "assigned_site_ids": emp_snapshot["assigned_site_ids"],
            })
            print("cleanup restored")
        except Exception as e:
            print(f"cleanup failed {e}")

    async def login_emp_ui():
        await page.goto(base_url, wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(600)
        await page.locator('[data-testid="login-company-code"]').fill(owner_code)
        await page.locator('[data-testid="login-phone"]').fill(emp_phone)
        await page.locator('[data-testid="login-submit"]').click(force=True)
        await page.wait_for_timeout(2500)
        print(f"employee login url={page.url}")

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await owner_login_api()
        await setup_snapshot()

        cat_resp = await owner_req("GET", "/api/access-control/catalog")
        cat = await api_json(cat_resp)
        keys = [p.get("key") for p in cat.get("permissions", []) if p.get("key")]

        s1 = []
        s1 += [k for k in keys if k.startswith("finance.salary.") and k.endswith(".view")]
        s1 += [k for k in keys if k.startswith("finance.fd_bg.") and k.endswith(".view")]
        s1 += [k for k in keys if k.startswith("finance.p2.") and (k.endswith(".view") or k.endswith(".create"))]
        s1 += [k for k in keys if k.startswith("masters.units.") and (k.endswith(".view") or k.endswith(".create"))]
        s1 += [k for k in keys if k.startswith("masters.vehicles.") and k.endswith(".view")]
        s1 += [k for k in keys if k.startswith("reports.") and k.endswith(".view")]

        await set_permissions(s1)
        await login_emp_ui()

        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        salary_home = await page.locator('[data-testid="salary-home"]').count() > 0
        salary_run = await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0
        print(f"salary_home={salary_home} salary_nav_run={salary_run}")

        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        fd_new = await page.locator('[data-testid="new-fd-btn"]').count() > 0
        print(f"fd_new_visible={fd_new}")

        await page.goto(f"{base_url}/p2", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        p2_new = await page.locator('[data-testid="new-deal-btn"]').count() > 0
        p2_apply = await page.locator('[data-testid="apply-filters-btn"]').count() > 0
        p2_cancel = await page.get_by_role("button", name=re.compile("cancel", re.I)).count() > 0
        print(f"p2_new_visible={p2_new} p2_apply_visible={p2_apply} p2_cancel_visible={p2_cancel}")

        await page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        unit_new = await page.locator('[data-testid="new-unit-btn"]').count() > 0
        vehicle_new = await page.locator('[data-testid="new-vehicle-btn"]').count() > 0
        vehicle_edit = await page.locator('[data-testid^="edit-vehicle-"]').count() > 0
        print(f"unit_new_visible={unit_new} vehicle_new_visible={vehicle_new} vehicle_edit_visible={vehicle_edit}")

        await page.goto(f"{base_url}/reports", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        tids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid'))""")
        export_before = [t for t in tids if t and 'export' in t.lower()]
        print(f"reports_export_testids_before={export_before[:10]}")

        if "reports.export.export" in keys:
            await set_permissions(s1 + ["reports.export.export"])
            await page.goto(f"{base_url}/reports", wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(1400)
            tids2 = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid'))""")
            export_after = [t for t in tids2 if t and 'export' in t.lower()]
            print(f"reports_export_testids_after={export_after[:10]}")

        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix_retry1/automation_output/20261026_185208_0eb0753b8991/desktop_matrix_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1600)
        m_fd_new = await page.locator('[data-testid="new-fd-btn"]').count() > 0
        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1600)
        m_salary_run = await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0
        print(f"mobile_fd_new_visible={m_fd_new} mobile_salary_nav_run={m_salary_run}")
        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix_retry1/automation_output/20261026_185208_0eb0753b8991/mobile_matrix_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI MATRIX RETRY1 SUCCESS")
    except Exception as e:
        print(f"UI MATRIX RETRY1 FAILURE: {str(e)}")
    finally:
        await restore_state()

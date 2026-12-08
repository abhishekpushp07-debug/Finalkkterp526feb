async def run_test(page, output_dir, page_url):
    import re

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    emp_phone = "9000000126"

    snapshot = None
    token = None

    async def j(resp):
        try:
            return await resp.json()
        except Exception:
            return {"raw": (await resp.text())[:400]}

    async def req(method, path, data=None):
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        url = f"{base_url}{path}"
        if method == "GET":
            return await page.request.get(url, headers=headers)
        if method == "POST":
            return await page.request.post(url, headers=headers, data=data)
        if method == "PUT":
            return await page.request.put(url, headers=headers, data=data)
        raise Exception("method")

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})

        login_resp = await page.request.post(f"{base_url}/api/auth/login", headers={"Content-Type": "application/json"}, data={"company_code": owner_code, "phone": owner_phone})
        login_body = await j(login_resp)
        print(f"owner_login_status={login_resp.status}")
        if login_resp.status != 200:
            raise Exception(f"owner login failed: {login_body}")
        token = login_body.get("token")
        if not token:
            raise Exception("owner token missing")

        users_resp = await req("GET", "/api/users")
        users_body = await j(users_resp)
        users = users_body.get("users", [])
        print(f"users_status={users_resp.status} users_len={len(users)}")
        if users_resp.status != 200:
            raise Exception(f"users failed {users_body}")

        emp = next((u for u in users if str(u.get("phone")) == emp_phone), None)
        if not emp:
            raise Exception(f"employee {emp_phone} not found")

        access_resp = await req("GET", f"/api/access-control/users/{emp['id']}")
        access = await j(access_resp)
        if access_resp.status != 200:
            raise Exception(f"access get failed {access}")

        snapshot = {
            "id": emp["id"],
            "designation_id": emp.get("designation_id"),
            "assigned_site_ids": list(emp.get("assigned_site_ids", [])),
            "role_ids": list(access.get("role_ids", [])),
            "direct_permission_keys": list(access.get("direct_permission_keys", [])),
            "access_revision": access.get("access_revision"),
        }

        reset_resp = await req("PUT", f"/api/access-control/users/{snapshot['id']}", data={
            "role_ids": [],
            "direct_permission_keys": [],
            "expected_revision": snapshot["access_revision"],
            "confirm_super_admin": False,
        })
        print(f"reset_status={reset_resp.status}")
        if reset_resp.status != 200:
            raise Exception(f"reset failed {(await j(reset_resp))}")

        sites_resp = await req("GET", "/api/sites")
        sites_body = await j(sites_resp)
        sites = sites_body.get("sites", [])
        site_a = sites[0]["id"] if sites else None
        if not site_a:
            raise Exception("site_a missing")

        ap_resp = await req("POST", "/api/users/approve", data={
            "user_id": snapshot["id"],
            "designation_id": snapshot["designation_id"],
            "assigned_site_ids": [site_a],
        })
        print(f"assign_site_status={ap_resp.status}")
        if ap_resp.status != 200:
            raise Exception(f"assign site failed {(await j(ap_resp))}")

        cat_resp = await req("GET", "/api/access-control/catalog")
        cat = await j(cat_resp)
        keys = [p.get("key") for p in cat.get("permissions", []) if p.get("key")]
        print(f"catalog_keys={len(keys)}")

        matrix_keys = []
        matrix_keys += [k for k in keys if k.startswith("finance.salary.") and k.endswith(".view")]
        matrix_keys += [k for k in keys if k.startswith("finance.fd_bg.") and k.endswith(".view")]
        matrix_keys += [k for k in keys if k.startswith("finance.p2.") and (k.endswith(".view") or k.endswith(".create"))]
        matrix_keys += [k for k in keys if k.startswith("masters.units.") and (k.endswith(".view") or k.endswith(".create"))]
        matrix_keys += [k for k in keys if k.startswith("masters.vehicles.") and k.endswith(".view")]
        matrix_keys += [k for k in keys if k.startswith("reports.") and k.endswith(".view")]

        access2 = await j(await req("GET", f"/api/access-control/users/{snapshot['id']}"))
        put_resp = await req("PUT", f"/api/access-control/users/{snapshot['id']}", data={
            "role_ids": access2.get("role_ids", []),
            "direct_permission_keys": sorted(list(set(matrix_keys))),
            "expected_revision": access2.get("access_revision"),
            "confirm_super_admin": False,
        })
        print(f"set_matrix_grants_status={put_resp.status} grants_count={len(set(matrix_keys))}")
        if put_resp.status != 200:
            raise Exception(f"set grants failed {(await j(put_resp))}")

        # UI login employee
        await page.goto(base_url, wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(700)
        await page.locator('[data-testid="login-company-code"]').fill(owner_code)
        await page.locator('[data-testid="login-phone"]').fill(emp_phone)
        await page.locator('[data-testid="login-submit"]').click(force=True)
        await page.wait_for_timeout(2600)
        print(f"employee_login_url={page.url}")

        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        sal_home = await page.locator('[data-testid="salary-home"]').count() > 0
        sal_run_nav = await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0
        print(f"MATRIX salary_home={sal_home} salary_run_nav={sal_run_nav}")

        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        fd_new = await page.locator('[data-testid="new-fd-btn"]').count() > 0
        print(f"MATRIX fd_new_visible={fd_new}")

        await page.goto(f"{base_url}/p2", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        p2_new = await page.locator('[data-testid="new-deal-btn"]').count() > 0
        p2_apply = await page.locator('[data-testid="apply-filters-btn"]').count() > 0
        p2_cancel = await page.get_by_role("button", name=re.compile("cancel", re.I)).count() > 0
        print(f"MATRIX p2_new={p2_new} p2_apply={p2_apply} p2_cancel={p2_cancel}")

        await page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        unit_new = await page.locator('[data-testid="new-unit-btn"]').count() > 0
        vehicle_new = await page.locator('[data-testid="new-vehicle-btn"]').count() > 0
        vehicle_edit = await page.locator('[data-testid^="edit-vehicle-"]').count() > 0
        print(f"MATRIX units_new={unit_new} vehicle_new={vehicle_new} vehicle_edit={vehicle_edit}")

        await page.goto(f"{base_url}/reports", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        tids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el=>el.getAttribute('data-testid'))""")
        export_ids = [t for t in tids if t and 'export' in t.lower()]
        print(f"MATRIX reports_export_ids_before={export_ids[:8]}")

        if "reports.export.export" in keys:
            access3 = await j(await req("GET", f"/api/access-control/users/{snapshot['id']}"))
            put2 = await req("PUT", f"/api/access-control/users/{snapshot['id']}", data={
                "role_ids": access3.get("role_ids", []),
                "direct_permission_keys": sorted(list(set(matrix_keys + ["reports.export.export"]))),
                "expected_revision": access3.get("access_revision"),
                "confirm_super_admin": False,
            })
            print(f"set_export_grant_status={put2.status}")
            await page.goto(f"{base_url}/reports", wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(1500)
            tids2 = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el=>el.getAttribute('data-testid'))""")
            export_ids2 = [t for t in tids2 if t and 'export' in t.lower()]
            print(f"MATRIX reports_export_ids_after={export_ids2[:8]}")

        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix_final/automation_output/20261026_185304_821a6de1c230/desktop_matrix_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        m_fd_new = await page.locator('[data-testid="new-fd-btn"]').count() > 0
        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        m_sal_run = await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0
        print(f"MOBILE_MATRIX fd_new={m_fd_new} salary_run_nav={m_sal_run}")
        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix_final/automation_output/20261026_185304_821a6de1c230/mobile_matrix_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI_MATRIX_FINAL_SUCCESS")
    except Exception as e:
        print(f"UI_MATRIX_FINAL_FAILURE: {str(e)}")
    finally:
        try:
            if snapshot and token:
                acc = await j(await req("GET", f"/api/access-control/users/{snapshot['id']}"))
                await req("PUT", f"/api/access-control/users/{snapshot['id']}", data={
                    "role_ids": snapshot["role_ids"],
                    "direct_permission_keys": snapshot["direct_permission_keys"],
                    "expected_revision": acc.get("access_revision"),
                    "confirm_super_admin": False,
                })
                await req("POST", "/api/users/approve", data={
                    "user_id": snapshot["id"],
                    "designation_id": snapshot["designation_id"],
                    "assigned_site_ids": snapshot["assigned_site_ids"],
                })
                print("cleanup_restored_snapshot")
        except Exception as ce:
            print(f"cleanup_error={ce}")

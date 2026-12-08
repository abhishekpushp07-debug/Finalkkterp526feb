async def run_test(page, output_dir, page_url):
    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    emp_phone = "9000000126"

    token = None
    snap = None

    async def j(r):
        try:
            return await r.json()
        except Exception:
            return {"raw": (await r.text())[:500]}

    async def req(method, path, data=None):
        headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"}
        url=f"{base_url}{path}"
        if method=="GET": return await page.request.get(url, headers=headers)
        if method=="PUT": return await page.request.put(url, headers=headers, data=data)
        if method=="POST": return await page.request.post(url, headers=headers, data=data)
        raise Exception("method")

    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})

        lr = await page.request.post(f"{base_url}/api/auth/login", headers={"Content-Type":"application/json"}, data={"company_code":owner_code,"phone":owner_phone})
        lb = await j(lr)
        token = lb.get("token")
        print(f"login_status={lr.status} token={bool(token)}")
        if lr.status!=200 or not token:
            raise Exception(f"owner login failed {lb}")

        users = (await j(await req("GET","/api/users"))).get("users",[])
        emp = next((u for u in users if str(u.get("phone"))==emp_phone), None)
        if not emp:
            raise Exception("emp missing")

        ac = await j(await req("GET", f"/api/access-control/users/{emp['id']}"))
        snap = {
            "id": emp["id"],
            "designation_id": emp.get("designation_id"),
            "assigned_site_ids": list(emp.get("assigned_site_ids", [])),
            "role_ids": list(ac.get("role_ids", [])),
            "direct_permission_keys": list(ac.get("direct_permission_keys", [])),
            "access_revision": ac.get("access_revision"),
        }

        # reset and set deterministic grants
        rr = await req("PUT", f"/api/access-control/users/{snap['id']}", data={
          "role_ids": [], "direct_permission_keys": [], "expected_revision": snap["access_revision"], "confirm_super_admin": False
        })
        print(f"reset_status={rr.status}")

        sites = (await j(await req("GET","/api/sites"))).get("sites",[])
        site_a = sites[0]["id"] if sites else None
        if site_a:
            ar = await req("POST", "/api/users/approve", data={"user_id":snap["id"],"designation_id":snap["designation_id"],"assigned_site_ids":[site_a]})
            print(f"assign_status={ar.status}")

        keys = [p.get("key") for p in (await j(await req("GET","/api/access-control/catalog"))).get("permissions",[]) if p.get("key")]

        grants = []
        grants += [k for k in keys if k in ["finance.salary.view","finance.fd_bg.view","finance.p2.view","finance.p2.create","masters.unit.view","masters.unit.create","masters.vehicle.view","reports.catalog.view"]]

        ac2 = await j(await req("GET", f"/api/access-control/users/{snap['id']}"))
        sr = await req("PUT", f"/api/access-control/users/{snap['id']}", data={
          "role_ids": ac2.get("role_ids", []), "direct_permission_keys": sorted(list(set(grants))), "expected_revision": ac2.get("access_revision"), "confirm_super_admin": False
        })
        print(f"set_grants_status={sr.status} grants={sorted(set(grants))}")

        await page.goto(base_url, wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(500)
        await page.locator('[data-testid="login-company-code"]').fill(owner_code)
        await page.locator('[data-testid="login-phone"]').fill(emp_phone)
        await page.locator('[data-testid="login-submit"]').click(force=True)
        await page.wait_for_timeout(2500)

        await page.goto(f"{base_url}/salary", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        run_nav = await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0
        staff_nav = await page.locator('[data-testid="salary-nav-staff-master"]').count() > 0
        print(f"salary_run_nav={run_nav} salary_staff_nav={staff_nav}")

        await page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        unit_new = await page.locator('[data-testid="new-unit-btn"]').count() > 0
        await page.locator('[data-testid="tab-vehicles"]').click(force=True)
        await page.wait_for_timeout(900)
        vehicle_new = await page.locator('[data-testid="new-vehicle-btn"]').count() > 0
        print(f"unit_new={unit_new} vehicle_new={vehicle_new}")

        await page.goto(f"{base_url}/fd", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        fd_new = await page.locator('[data-testid="new-fd-btn"]').count() > 0
        print(f"fd_new={fd_new}")

        await page.goto(f"{base_url}/p2", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        p2_new = await page.locator('[data-testid="new-deal-btn"]').count() > 0
        p2_cancel = await page.locator('button:has-text("Cancel")').count() > 0
        print(f"p2_new={p2_new} p2_cancel={p2_cancel}")

        await page.screenshot(path="/app/test_reports/artifacts_iter140_ui_matrix_targeted/automation_output/20261026_185438_b620a2162dfb/desktop_targeted_1920x1080.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("TARGETED_MATRIX_SUCCESS")
    except Exception as e:
        print(f"TARGETED_MATRIX_FAILURE: {str(e)}")
    finally:
        try:
            if snap and token:
                acc = await j(await req("GET", f"/api/access-control/users/{snap['id']}"))
                await req("PUT", f"/api/access-control/users/{snap['id']}", data={
                    "role_ids": snap["role_ids"],
                    "direct_permission_keys": snap["direct_permission_keys"],
                    "expected_revision": acc.get("access_revision"),
                    "confirm_super_admin": False,
                })
                await req("POST", "/api/users/approve", data={
                    "user_id": snap["id"],
                    "designation_id": snap["designation_id"],
                    "assigned_site_ids": snap["assigned_site_ids"],
                })
                print("cleanup_done")
        except Exception as ce:
            print(f"cleanup_failed {ce}")

async def run_test(page, output_dir, page_url):
    import json

    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    base_url = page_url.rstrip('/')
    owner_code = "XX0000"
    owner_phone = "1"
    employee_phone = "9000000126"
    role_name = "RBAC128_UI_VIEW"

    owner_token = None
    employee_token = None
    employee_id = None
    restored = False
    artifacts = {
        "screenshots": {},
        "checks": {}
    }

    async def get_overflow_state(p):
        return await p.evaluate("""() => ({
            inner_width: window.innerWidth,
            scroll_width: document.documentElement.scrollWidth,
            has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")

    async def collect_focus_ids(p, tabs=25):
        focus_ids = []
        await p.locator('body').click(force=True)
        for _ in range(tabs):
            await p.keyboard.press('Tab')
            await p.wait_for_timeout(80)
            focused = await p.evaluate("""() => {
                const el = document.activeElement;
                if (!el) return "";
                const tid = el.getAttribute('data-testid') || '';
                const aria = el.getAttribute('aria-label') || '';
                return tid || aria || el.tagName || '';
            }""")
            focus_ids.append(focused)
        return focus_ids

    try:
        print("STEP 1: Owner login")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', owner_code)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url("**/dashboard", timeout=30000)
        owner_token = await page.evaluate("() => localStorage.getItem('token')")
        assert owner_token, "Owner token missing after login"
        print("PASS: Owner logged in")

        print("STEP 2: Resolve employee + role via API and assign temporary role")
        resolved = await page.evaluate("""async ({baseUrl, token, empPhone, roleName}) => {
            const h = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };

            const uResp = await fetch(`${baseUrl}/api/access-control/users?search=RBAC126`, { headers: h });
            const uBody = await uResp.json();
            const users = uBody.users || [];
            const emp = users.find(u => u.phone === empPhone) || null;
            if (!emp) return { ok:false, step:'resolve_user', status:uResp.status, body:uBody };

            const roleResp = await fetch(`${baseUrl}/api/access-control/roles`, { headers: h });
            const roleBody = await roleResp.json();
            const roles = roleBody.roles || [];
            let role = roles.find(r => r.name === roleName) || null;

            const expectedPerms = ['masters.project.view','masters.unit.view'];

            if (!role) {
                const createResp = await fetch(`${baseUrl}/api/access-control/roles`, {
                    method: 'POST',
                    headers: h,
                    body: JSON.stringify({ name: roleName, permission_keys: expectedPerms })
                });
                const createBody = await createResp.json();
                if (!createResp.ok) return { ok:false, step:'create_role', status:createResp.status, body:createBody };
                role = { id: createBody.id, name: roleName, permission_keys: expectedPerms, revision: 1 };
            } else {
                const currentPerms = role.permission_keys || [];
                const hasProjectView = currentPerms.includes('masters.project.view');
                const hasUnitView = currentPerms.includes('masters.unit.view');
                if (!hasProjectView || !hasUnitView) {
                    const updResp = await fetch(`${baseUrl}/api/access-control/roles/${role.id}`, {
                        method: 'PUT',
                        headers: h,
                        body: JSON.stringify({
                            name: role.name,
                            permission_keys: Array.from(new Set([...currentPerms, ...expectedPerms])),
                            expected_revision: role.revision || 1
                        })
                    });
                    const updBody = await updResp.json();
                    if (!updResp.ok) return { ok:false, step:'update_role', status:updResp.status, body:updBody };
                }
            }

            const detailResp = await fetch(`${baseUrl}/api/access-control/users/${emp.id}`, { headers: h });
            const detail = await detailResp.json();
            if (!detailResp.ok) return { ok:false, step:'user_detail_before_assign', status:detailResp.status, body:detail };

            const assignResp = await fetch(`${baseUrl}/api/access-control/users/${emp.id}`, {
                method: 'PUT',
                headers: h,
                body: JSON.stringify({
                    role_ids: [role.id],
                    direct_permission_keys: [],
                    expected_revision: detail.access_revision,
                    confirm_super_admin: false
                })
            });
            const assignBody = await assignResp.json();
            if (!assignResp.ok) return { ok:false, step:'assign_role', status:assignResp.status, body:assignBody };

            const verifyResp = await fetch(`${baseUrl}/api/access-control/users/${emp.id}`, { headers: h });
            const verify = await verifyResp.json();

            return {
                ok:true,
                employee_id: emp.id,
                role_id: role.id,
                assigned_role_ids: verify.role_ids || [],
                assigned_direct_permission_keys: verify.direct_permission_keys || []
            };
        }""", {"baseUrl": base_url, "token": owner_token, "empPhone": employee_phone, "roleName": role_name})

        print(f"INFO: setup result => {json.dumps(resolved)}")
        assert resolved.get("ok") is True, f"Setup failed: {resolved}"
        employee_id = resolved["employee_id"]
        print("PASS: Employee resolved and role assigned")

        print("STEP 3: Employee login in isolated desktop session")
        browser = page.context.browser
        employee_context = await browser.new_context(viewport={"width": 1920, "height": 800})
        employee_page = await employee_context.new_page()
        employee_page.on("console", lambda msg: print(f"EMP_CONSOLE: {msg.text}"))

        await employee_page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await employee_page.fill('[data-testid="login-company-code"]', owner_code)
        await employee_page.fill('[data-testid="login-phone"]', employee_phone)
        await employee_page.click('[data-testid="login-submit"]', force=True)
        await employee_page.wait_for_url("**/dashboard", timeout=30000)
        employee_token = await employee_page.evaluate("() => localStorage.getItem('token')")
        assert employee_token, "Employee token missing"
        print("PASS: Employee logged in")

        print("STEP 4: Desktop /settings/projects visibility + focus checks")
        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="projects-sites-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)

        projects_page_visible = await employee_page.locator('[data-testid="projects-sites-page"]').is_visible()
        new_project_visible = await employee_page.locator('[data-testid="new-project-btn"]').is_visible()
        first_edit_project_visible = await employee_page.locator('[data-testid^="edit-project-"]').first.is_visible()
        project_cards_count = await employee_page.locator('[data-testid^="project-"]').count()
        empty_state_visible = await employee_page.get_by_text('No Projects Yet', exact=True).is_visible()

        focus_projects = await collect_focus_ids(employee_page, tabs=30)
        focus_project_forbidden = [f for f in focus_projects if (f == 'new-project-btn' or str(f).startswith('edit-project-'))]

        overflow_projects_desktop = await get_overflow_state(employee_page)
        print(f"INFO: desktop projects overflow => {json.dumps(overflow_projects_desktop)}")
        print(f"INFO: projects visibility => page:{projects_page_visible} new:{new_project_visible} edit_first:{first_edit_project_visible} cards:{project_cards_count} empty:{empty_state_visible}")
        print(f"INFO: projects focus trail => {focus_projects}")

        artifacts["checks"]["projects_desktop"] = {
            "page_visible": projects_page_visible,
            "new_project_visible": new_project_visible,
            "first_edit_project_visible": first_edit_project_visible,
            "project_cards_count": project_cards_count,
            "empty_state_visible": empty_state_visible,
            "focus_forbidden_hits": focus_project_forbidden,
            "overflow": overflow_projects_desktop,
        }

        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_projects_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        artifacts["screenshots"]["projects_desktop"] = "/app/test_reports/screenshots/iteration129/employee_projects_desktop_1920x800.jpeg"

        print("STEP 5: Desktop /settings/masters visibility + focus checks")
        await employee_page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="masters-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)

        masters_page_visible = await employee_page.locator('[data-testid="masters-page"]').is_visible()
        tab_units_visible = await employee_page.locator('[data-testid="tab-units"]').is_visible()
        tab_item_categories_visible = await employee_page.locator('[data-testid="tab-item-categories"]').is_visible()
        tab_expense_categories_visible = await employee_page.locator('[data-testid="tab-expense-categories"]').is_visible()
        tab_vehicles_visible = await employee_page.locator('[data-testid="tab-vehicles"]').is_visible()
        tab_labour_visible = await employee_page.locator('[data-testid="tab-labour"]').is_visible()
        tab_equipment_visible = await employee_page.locator('[data-testid="tab-equipment"]').is_visible()
        tab_hsn_visible = await employee_page.locator('[data-testid="tab-hsn"]').is_visible()

        new_unit_visible = await employee_page.locator('[data-testid="new-unit-btn"]').is_visible()
        first_edit_unit_visible = await employee_page.locator('[data-testid^="edit-unit-"]').first.is_visible()

        focus_masters = await collect_focus_ids(employee_page, tabs=30)
        focus_masters_forbidden = [f for f in focus_masters if (f == 'new-unit-btn' or str(f).startswith('edit-unit-') or f in ['tab-item-categories','tab-expense-categories','tab-vehicles','tab-labour','tab-equipment','tab-hsn'])]

        overflow_masters_desktop = await get_overflow_state(employee_page)
        print(f"INFO: desktop masters overflow => {json.dumps(overflow_masters_desktop)}")
        print(f"INFO: masters visibility => page:{masters_page_visible}, units:{tab_units_visible}, item:{tab_item_categories_visible}, expense:{tab_expense_categories_visible}, vehicles:{tab_vehicles_visible}, labour:{tab_labour_visible}, equipment:{tab_equipment_visible}, hsn:{tab_hsn_visible}, new_unit:{new_unit_visible}, edit_unit_first:{first_edit_unit_visible}")
        print(f"INFO: masters focus trail => {focus_masters}")

        artifacts["checks"]["masters_desktop"] = {
            "page_visible": masters_page_visible,
            "tab_units_visible": tab_units_visible,
            "tab_item_categories_visible": tab_item_categories_visible,
            "tab_expense_categories_visible": tab_expense_categories_visible,
            "tab_vehicles_visible": tab_vehicles_visible,
            "tab_labour_visible": tab_labour_visible,
            "tab_equipment_visible": tab_equipment_visible,
            "tab_hsn_visible": tab_hsn_visible,
            "new_unit_visible": new_unit_visible,
            "first_edit_unit_visible": first_edit_unit_visible,
            "focus_forbidden_hits": focus_masters_forbidden,
            "overflow": overflow_masters_desktop,
        }

        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_masters_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        artifacts["screenshots"]["masters_desktop"] = "/app/test_reports/screenshots/iteration129/employee_masters_desktop_1920x800.jpeg"

        print("STEP 6: Mobile screenshots + overflow checks on actual employee pages")
        await employee_page.set_viewport_size({"width": 390, "height": 844})

        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="projects-sites-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)
        overflow_projects_mobile = await get_overflow_state(employee_page)
        print(f"INFO: mobile projects overflow => {json.dumps(overflow_projects_mobile)}")
        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_projects_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        artifacts["screenshots"]["projects_mobile"] = "/app/test_reports/screenshots/iteration129/employee_projects_mobile_390x844.jpeg"

        await employee_page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="masters-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)
        overflow_masters_mobile = await get_overflow_state(employee_page)
        print(f"INFO: mobile masters overflow => {json.dumps(overflow_masters_mobile)}")
        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_masters_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        artifacts["screenshots"]["masters_mobile"] = "/app/test_reports/screenshots/iteration129/employee_masters_mobile_390x844.jpeg"

        artifacts["checks"]["projects_mobile_overflow"] = overflow_projects_mobile
        artifacts["checks"]["masters_mobile_overflow"] = overflow_masters_mobile

        print("STEP 7: Page error scan")
        error_text = await employee_page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await employee_context.close()
        print("PASS: Main verification flow complete")

    except Exception as e:
        print(f"FAIL: UI verification error: {str(e)}")

    finally:
        print("STEP F1: Cleanup employee access back to zero grants")
        try:
            if owner_token and employee_id:
                cleanup = await page.evaluate("""async ({baseUrl, token, empId, staleEmployeeToken}) => {
                    const h = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };

                    const beforeResp = await fetch(`${baseUrl}/api/access-control/users/${empId}`, { headers: h });
                    const before = await beforeResp.json();
                    if (!beforeResp.ok) return { ok:false, step:'detail_before_cleanup', status:beforeResp.status, body:before };

                    const resetResp = await fetch(`${baseUrl}/api/access-control/users/${empId}`, {
                        method: 'PUT',
                        headers: h,
                        body: JSON.stringify({
                            role_ids: [],
                            direct_permission_keys: [],
                            expected_revision: before.access_revision,
                            confirm_super_admin: false
                        })
                    });
                    const resetBody = await resetResp.json();
                    if (!resetResp.ok) return { ok:false, step:'reset_access', status:resetResp.status, body:resetBody };

                    const afterResp = await fetch(`${baseUrl}/api/access-control/users/${empId}`, { headers: h });
                    const after = await afterResp.json();
                    if (!afterResp.ok) return { ok:false, step:'detail_after_cleanup', status:afterResp.status, body:after };

                    let sameJwtProjectsStatus = null;
                    if (staleEmployeeToken) {
                        const pResp = await fetch(`${baseUrl}/api/projects`, { headers: { Authorization: `Bearer ${staleEmployeeToken}` } });
                        sameJwtProjectsStatus = pResp.status;
                    }

                    return {
                        ok:true,
                        role_ids: after.role_ids || [],
                        direct_permission_keys: after.direct_permission_keys || [],
                        same_jwt_projects_status: sameJwtProjectsStatus
                    };
                }""", {"baseUrl": base_url, "token": owner_token, "empId": employee_id, "staleEmployeeToken": employee_token})

                print(f"INFO: cleanup result => {json.dumps(cleanup)}")
                artifacts["checks"]["cleanup"] = cleanup
                restored = bool(cleanup.get("ok") and cleanup.get("role_ids") == [] and cleanup.get("direct_permission_keys") == [] and cleanup.get("same_jwt_projects_status") == 403)
                print(f"PASS: cleanup restored_zero_access={restored}")
            else:
                print("WARN: Cleanup skipped due to missing owner token or employee id")
        except Exception as ce:
            print(f"FAIL: Cleanup exception: {str(ce)}")

        print(f"FINAL_ARTIFACTS: {json.dumps(artifacts)}")

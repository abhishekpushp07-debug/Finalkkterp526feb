async def run_test(page, output_dir, page_url):
    import json

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    employee_phone = "9000000126"
    role_name = "RBAC128_UI_VIEW"

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP 1: Owner login")
        await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', owner_code)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url("**/dashboard", timeout=20000)
        print("PASS: Owner logged in")

        print("STEP 2: Open access control and resolve employee id")
        await page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="access-control-page"]', timeout=20000)
        owner_token = await page.evaluate("() => localStorage.getItem('token')")
        emp_lookup = await page.evaluate("""async ({baseUrl, token, phone}) => {
          const r = await fetch(`${baseUrl}/api/access-control/users?search=RBAC126`, { headers: { Authorization: `Bearer ${token}` } });
          const data = await r.json();
          const users = data.users || [];
          const row = users.find(u => u.phone === phone) || users[0] || null;
          return { status: r.status, row };
        }""", {"baseUrl": base_url, "token": owner_token, "phone": employee_phone})
        print(f"INFO: employee lookup => {json.dumps(emp_lookup)}")
        assert emp_lookup.get("status") == 200 and emp_lookup.get("row"), "Employee lookup failed"
        emp_id = emp_lookup["row"]["id"]

        await page.fill('[data-testid="access-user-search"]', "RBAC126")
        await page.wait_for_timeout(1000)
        await page.click(f'[data-testid="access-user-{emp_id}"]', force=True)
        await page.wait_for_selector('[data-testid="access-selected-name"]', timeout=10000)
        print("PASS: Employee selected")

        print("STEP 3: Create/reuse role with project/unit view")
        role_name_locator = page.locator("span", has_text=role_name).first
        if await role_name_locator.count() == 0:
            await page.click('[data-testid="access-create-role"]', force=True)
            await page.wait_for_selector('[data-testid="role-editor-dialog"]', timeout=12000)
            await page.fill('[data-testid="role-name"]', role_name)

            await page.fill('[data-testid="role-permissions-search"]', 'masters project view')
            await page.wait_for_timeout(300)
            proj_cb = page.locator('[data-testid="role-permissions-masters-project-view"]')
            proj_state = await proj_cb.get_attribute('data-state')
            if proj_state != 'checked':
                await proj_cb.click(force=True)

            await page.fill('[data-testid="role-permissions-search"]', 'masters unit view')
            await page.wait_for_timeout(300)
            unit_cb = page.locator('[data-testid="role-permissions-masters-unit-view"]')
            unit_state = await unit_cb.get_attribute('data-state')
            if unit_state != 'checked':
                await unit_cb.click(force=True)

            await page.click('[data-testid="role-save"]', force=True)
            await page.wait_for_selector('[data-testid="role-editor-dialog"]', state='hidden', timeout=12000)
            await page.wait_for_timeout(800)
            print("PASS: Role created")
        else:
            print("PASS: Role reused")

        print("STEP 4: Assign role to employee and save")
        await page.fill('[data-testid="access-user-search"]', "RBAC126")
        await page.wait_for_timeout(800)
        await page.click(f'[data-testid="access-user-{emp_id}"]', force=True)
        await page.wait_for_timeout(700)

        target_row = page.locator('div.flex.gap-2.items-center.justify-between', has_text=role_name).first
        role_checkbox = target_row.locator('[role="checkbox"]').first
        role_state = await role_checkbox.get_attribute('data-state')
        if role_state != 'checked':
            await role_checkbox.click(force=True)
            await page.wait_for_timeout(300)

        await page.click('[data-testid="access-save"]', force=True)
        await page.wait_for_selector('[data-testid="access-saved"]', timeout=12000)
        await page.screenshot(path="/app/test_reports/screenshots/iteration128/automation_output/20261026_145625_df3a805e008c/desktop_access_assigned_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("PASS: Role assigned + desktop screenshot captured")

        print("STEP 5: Employee second session login")
        browser = page.context.browser
        employee_context = await browser.new_context(viewport={"width": 1920, "height": 800})
        employee_page = await employee_context.new_page()
        await employee_page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await employee_page.fill('[data-testid="login-company-code"]', owner_code)
        await employee_page.fill('[data-testid="login-phone"]', employee_phone)
        await employee_page.click('[data-testid="login-submit"]', force=True)
        await employee_page.wait_for_url("**/dashboard", timeout=20000)
        print("PASS: Employee logged in")

        print("STEP 6: Employee projects page checks")
        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_timeout(1200)
        denied_page_projects = await employee_page.locator('[data-testid="page-access-denied"]').count()
        projects_loaded = await employee_page.locator('[data-testid="projects-sites-page"]').count()
        new_project_btn = await employee_page.locator('[data-testid="new-project-btn"]').count()
        edit_project_btns = await employee_page.locator('[data-testid^="edit-project-"]').count()
        export_count = await employee_page.get_by_role('button', name='Export', exact=True).count()
        print(f"INFO: /settings/projects denied={denied_page_projects}, loaded={projects_loaded}, new_btn={new_project_btn}, edit_btns={edit_project_btns}, export_btn={export_count}")

        print("STEP 7: Employee masters page checks")
        await employee_page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded")
        await employee_page.wait_for_timeout(1200)
        denied_page_masters = await employee_page.locator('[data-testid="page-access-denied"]').count()
        masters_loaded = await employee_page.locator('[data-testid="masters-page"]').count()
        tab_units = await employee_page.locator('[data-testid="tab-units"]').count()
        tab_item_categories = await employee_page.locator('[data-testid="tab-item-categories"]').count()
        tab_expense_categories = await employee_page.locator('[data-testid="tab-expense-categories"]').count()
        tab_vehicles = await employee_page.locator('[data-testid="tab-vehicles"]').count()
        edit_units = await employee_page.locator('[data-testid^="edit-unit-"]').count()
        print(f"INFO: /settings/masters denied={denied_page_masters}, loaded={masters_loaded}, units_tab={tab_units}, item_tab={tab_item_categories}, expense_tab={tab_expense_categories}, vehicles_tab={tab_vehicles}, edit_units={edit_units}")

        print("STEP 8: Employee API POST/PUT deny checks")
        employee_token = await employee_page.evaluate("() => localStorage.getItem('token')")
        api_check = await employee_page.evaluate("""async ({baseUrl, token}) => {
          const h = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };
          const getR = await fetch(`${baseUrl}/api/projects`, { headers: h });
          let putStatus = null;
          let existing = null;
          if (getR.ok) {
            const data = await getR.json();
            existing = (data.projects || [])[0]?.id || null;
          }
          const postR = await fetch(`${baseUrl}/api/projects`, { method:'POST', headers:h, body: JSON.stringify({name:'RBAC128_UI_TMP', code:'R128TMP'}) });
          if (existing) {
            const putR = await fetch(`${baseUrl}/api/projects/${existing}`, { method:'PUT', headers:h, body: JSON.stringify({name:'RBAC128_UI_EDIT', code:'R128TMP'}) });
            putStatus = putR.status;
          }
          return {get_status:getR.status, post_status:postR.status, put_status:putStatus, existing_id:existing};
        }""", {"baseUrl": base_url, "token": employee_token})
        print(f"INFO: employee api before revoke => {json.dumps(api_check)}")

        print("STEP 9: Employee admin access-control denied")
        await employee_page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await employee_page.wait_for_timeout(900)
        denied_direct = await employee_page.locator('[data-testid="access-control-denied"]').count()
        denied_boundary = await employee_page.locator('[data-testid="page-access-denied"]').count()
        print(f"INFO: employee /admin/access-control denied direct={denied_direct}, boundary={denied_boundary}")

        print("STEP 10: Owner mobile revoke role + save")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="access-control-page"]', timeout=20000)
        await page.fill('[data-testid="access-user-search"]', "RBAC126")
        await page.wait_for_timeout(900)
        await page.click(f'[data-testid="access-user-{emp_id}"]', force=True)
        await page.wait_for_timeout(900)

        target_row_mobile = page.locator('div.flex.gap-2.items-center.justify-between', has_text=role_name).first
        role_checkbox_mobile = target_row_mobile.locator('[role="checkbox"]').first
        mobile_state = await role_checkbox_mobile.get_attribute('data-state')
        if mobile_state == 'checked':
            await role_checkbox_mobile.click(force=True)
            await page.wait_for_timeout(300)

        await page.click('[data-testid="access-save"]')
        await page.wait_for_selector('[data-testid="access-saved"]', timeout=12000)
        await page.screenshot(path="/app/test_reports/screenshots/iteration128/automation_output/20261026_145625_df3a805e008c/mobile_access_revoked_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        mobile_overflow = await page.evaluate("""() => ({
          inner_width: window.innerWidth,
          scroll_width: document.documentElement.scrollWidth,
          has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"INFO: mobile overflow => {json.dumps(mobile_overflow)}")

        print("STEP 11: Existing employee JWT should now be denied")
        denied_after = await employee_page.evaluate("""async ({baseUrl, token}) => {
          const r = await fetch(`${baseUrl}/api/projects`, { headers: { Authorization: `Bearer ${token}` } });
          return { status: r.status };
        }""", {"baseUrl": base_url, "token": employee_token})
        print(f"INFO: employee GET /api/projects after revoke => {json.dumps(denied_after)}")

        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_timeout(1200)
        denied_after_nav = await employee_page.locator('[data-testid="page-access-denied"]').count()
        print(f"INFO: employee denied page after revoke navigation => {denied_after_nav}")

        print("STEP 12: Owner audit logs filter + expand diff")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/admin/audit-logs", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="global-audit-page"]', timeout=20000)

        await page.fill('[data-testid="audit-filter-module"]', 'users')
        await page.click('[data-testid="audit-apply-filters"]', force=True)
        await page.wait_for_timeout(1800)
        events = await page.locator('[data-testid^="audit-event-"]').count()
        if events == 0:
            await page.fill('[data-testid="audit-filter-module"]', 'user_has_roles')
            await page.click('[data-testid="audit-apply-filters"]', force=True)
            await page.wait_for_timeout(1800)
            events = await page.locator('[data-testid^="audit-event-"]').count()

        print(f"INFO: audit events count => {events}")
        if events > 0:
            await page.locator('[data-testid^="audit-expand-"]').first.click(force=True)
            await page.wait_for_timeout(500)

        print("STEP 13: Open one source History/Log dialog")
        await page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="access-control-page"]', timeout=20000)
        await page.fill('[data-testid="access-user-search"]', "RBAC126")
        await page.wait_for_timeout(900)
        await page.click(f'[data-testid="access-user-{emp_id}"]', force=True)
        await page.wait_for_timeout(900)
        await page.click('[data-testid="global-record-history"]', force=True)
        await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=12000)
        await page.keyboard.press('Escape')
        await page.screenshot(path="/app/test_reports/screenshots/iteration128/automation_output/20261026_145625_df3a805e008c/desktop_audit_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        desktop_overflow = await page.evaluate("""() => ({
          inner_width: window.innerWidth,
          scroll_width: document.documentElement.scrollWidth,
          has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"INFO: desktop overflow => {json.dumps(desktop_overflow)}")

        final_state = await page.evaluate("""async ({baseUrl, token, empId}) => {
          const r = await fetch(`${baseUrl}/api/access-control/users/${empId}`, { headers: { Authorization: `Bearer ${token}` } });
          const body = await r.json();
          return { status: r.status, role_ids: body.role_ids || [], direct_permission_keys: body.direct_permission_keys || [] };
        }""", {"baseUrl": base_url, "token": owner_token, "empId": emp_id})
        print(f"INFO: final employee access => {json.dumps(final_state)}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        await employee_context.close()
        print("PASS: UI acceptance flow completed")

    except Exception as e:
        print(f"FAIL: UI acceptance flow error: {str(e)}")
        try:
            error_text = await page.evaluate("""() => {
            const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
            return errorElements.map(el => el.textContent).join(', ');
            }""")
            if error_text:
                print(f"Found error message: {error_text}")
            else:
                print("No error messages found on the page")
        except Exception:
            pass


async def run_test(page, output_dir, page_url):
    import json

    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    employee_phone = "9000000126"
    role_name = "RBAC128_UI_VIEW"

    try:
        # Desktop owner session
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("STEP 1: Owner login page load")
        await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        print("PASS: Owner login form loaded")

        print("STEP 2: Owner login")
        await page.fill('[data-testid="login-company-code"]', owner_code)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        await page.wait_for_url("**/dashboard", timeout=20000)
        print("PASS: Owner logged in")

        print("STEP 3: Access control open + employee select")
        await page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="access-control-page"]', timeout=20000)
        await page.fill('[data-testid="access-user-search"]', employee_phone)
        await page.wait_for_timeout(800)
        employee_btn = page.locator('button[data-testid^="access-user-"]', has_text="RBAC126 Employee").first
        await employee_btn.click(force=True)
        await page.wait_for_selector('[data-testid="access-selected-name"]', timeout=10000)
        print("PASS: Employee selected")

        print("STEP 4: Create/reuse UI role and grant permissions")
        role_row = page.locator("div", has_text=role_name).first
        role_exists = await role_row.count() > 0

        if not role_exists:
            await page.click('[data-testid="access-create-role"]', force=True)
            await page.wait_for_selector('[data-testid="role-editor-dialog"]', timeout=10000)
            await page.fill('[data-testid="role-name"]', role_name)
            await page.fill('[data-testid="role-permissions-search"]', 'masters project view')
            await page.wait_for_timeout(200)
            await page.click('[data-testid="role-permissions-masters-project-view"]', force=True)
            await page.fill('[data-testid="role-permissions-search"]', 'masters unit view')
            await page.wait_for_timeout(200)
            await page.click('[data-testid="role-permissions-masters-unit-view"]', force=True)
            await page.click('[data-testid="role-save"]', force=True)
            await page.wait_for_selector('[data-testid="role-editor-dialog"]', state='hidden', timeout=12000)
            await page.wait_for_timeout(600)
            print("PASS: Role created via UI")
        else:
            print("PASS: Role already exists")

        await page.fill('[data-testid="access-user-search"]', employee_phone)
        await page.wait_for_timeout(600)
        await employee_btn.click(force=True)
        await page.wait_for_timeout(600)

        role_label = page.locator("label", has_text=role_name).first
        role_checkbox = role_label.locator('[role="checkbox"]').first
        state = await role_checkbox.get_attribute("data-state")
        if state != "checked":
            await role_checkbox.click(force=True)
            await page.wait_for_timeout(250)

        await page.click('[data-testid="access-save"]', force=True)
        await page.wait_for_selector('[data-testid="access-saved"]', timeout=12000)
        print("PASS: Role assigned and access saved")

        print("STEP 5: Desktop evidence screenshot 1920x800")
        await page.screenshot(path="/app/test_reports/screenshots/iteration128/automation_output/20261026_145501_7178b2fe29ff/desktop_access_assigned_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        print("PASS: Desktop screenshot captured")

        print("STEP 6: Employee second browser session login")
        browser = page.context.browser
        employee_context = await browser.new_context(viewport={"width": 1920, "height": 800})
        employee_page = await employee_context.new_page()
        await employee_page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await employee_page.fill('[data-testid="login-company-code"]', owner_code)
        await employee_page.fill('[data-testid="login-phone"]', employee_phone)
        await employee_page.click('[data-testid="login-submit"]', force=True)
        await employee_page.wait_for_timeout(1200)
        await employee_page.wait_for_url("**/dashboard", timeout=20000)
        print("PASS: Employee logged in")

        print("STEP 7: Employee /settings/projects visibility checks")
        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="projects-sites-page"]', timeout=20000)
        new_project_visible = await employee_page.locator('[data-testid="new-project-btn"]').is_visible()
        edit_project_count = await employee_page.locator('[data-testid^="edit-project-"]').count()
        export_btn_count = await employee_page.get_by_role("button", name="Export", exact=True).count()
        print(f"INFO: new_project_visible={new_project_visible}, edit_project_count={edit_project_count}, export_btn_count={export_btn_count}")

        print("STEP 8: Employee /settings/masters visibility checks")
        await employee_page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="masters-page"]', timeout=20000)
        tab_units = await employee_page.locator('[data-testid="tab-units"]').count()
        tab_item_categories = await employee_page.locator('[data-testid="tab-item-categories"]').count()
        tab_vehicles = await employee_page.locator('[data-testid="tab-vehicles"]').count()
        unit_edit_icons = await employee_page.locator('[data-testid^="edit-unit-"]').count()
        print(f"INFO: tabs units={tab_units}, item_categories={tab_item_categories}, vehicles={tab_vehicles}, unit_edit_icons={unit_edit_icons}")

        print("STEP 9: Employee API mutation denies with same JWT")
        token = await employee_page.evaluate("() => localStorage.getItem('token')")
        api_results = await employee_page.evaluate("""async ({baseUrl, token}) => {
          const h = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };
          let existingId = null;
          const getResp = await fetch(`${baseUrl}/api/projects`, { headers: h });
          if (getResp.ok) {
            const data = await getResp.json();
            existingId = (data.projects && data.projects[0] && data.projects[0].id) || null;
          }
          const postResp = await fetch(`${baseUrl}/api/projects`, { method: 'POST', headers: h, body: JSON.stringify({ name: 'RBAC128_UI_TMP', code: 'R128TMP' }) });
          let putStatus = null;
          if (existingId) {
            const putResp = await fetch(`${baseUrl}/api/projects/${existingId}`, { method: 'PUT', headers: h, body: JSON.stringify({ name: 'RBAC128_EDIT_TRY', code: 'R128TMP' }) });
            putStatus = putResp.status;
          }
          return { get_status: getResp.status, post_status: postResp.status, put_status: putStatus, existing_id: existingId };
        }""", {"baseUrl": base_url, "token": token})
        print(f"INFO: employee API statuses before revoke: {json.dumps(api_results)}")

        print("STEP 10: Employee /admin/access-control denied check")
        await employee_page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        denied1 = await employee_page.locator('[data-testid="access-control-denied"]').count()
        denied2 = await employee_page.locator('[data-testid="page-access-denied"]').count()
        print(f"INFO: access-control denied markers => direct:{denied1}, boundary:{denied2}")

        print("STEP 11: Owner mobile revoke role and save")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="access-control-page"]', timeout=20000)
        await page.fill('[data-testid="access-user-search"]', employee_phone)
        await page.wait_for_timeout(800)
        await employee_btn.click(force=True)
        await page.wait_for_timeout(800)

        role_label_mobile = page.locator("label", has_text=role_name).first
        role_checkbox_mobile = role_label_mobile.locator('[role="checkbox"]').first
        state_mobile = await role_checkbox_mobile.get_attribute("data-state")
        if state_mobile == "checked":
            await role_checkbox_mobile.click(force=True)
            await page.wait_for_timeout(250)

        await page.click('[data-testid="access-save"]', force=True)
        await page.wait_for_selector('[data-testid="access-saved"]', timeout=12000)
        await page.screenshot(path="/app/test_reports/screenshots/iteration128/automation_output/20261026_145501_7178b2fe29ff/mobile_access_revoked_390x844.jpeg", type="jpeg", quality=40, full_page=False)
        overflow = await page.evaluate("""() => ({
            width: window.innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"INFO: mobile overflow check: {json.dumps(overflow)}")
        print("PASS: Owner revoked role on mobile and captured screenshot")

        print("STEP 12: Existing employee JWT now denied + denied page")
        post_revoke = await employee_page.evaluate("""async ({baseUrl, token}) => {
          const h = { 'Authorization': `Bearer ${token}` };
          const r = await fetch(`${baseUrl}/api/projects`, { headers: h });
          return { status: r.status };
        }""", {"baseUrl": base_url, "token": token})
        print(f"INFO: employee GET /api/projects after revoke => {json.dumps(post_revoke)}")
        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        denied_projects = await employee_page.locator('[data-testid="page-access-denied"]').count()
        print(f"INFO: denied page markers on /settings/projects => {denied_projects}")

        print("STEP 13: Owner audit logs filter + expand diff")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/admin/audit-logs", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="global-audit-page"]', timeout=20000)

        await page.fill('[data-testid="audit-filter-module"]', 'users')
        await page.click('[data-testid="audit-apply-filters"]', force=True)
        await page.wait_for_timeout(1500)
        events_count = await page.locator('[data-testid^="audit-event-"]').count()
        if events_count == 0:
            await page.fill('[data-testid="audit-filter-module"]', 'user_has_roles')
            await page.click('[data-testid="audit-apply-filters"]', force=True)
            await page.wait_for_timeout(1500)
            events_count = await page.locator('[data-testid^="audit-event-"]').count()
        print(f"INFO: audit event count for users/user_has_roles => {events_count}")

        if events_count > 0:
            await page.locator('[data-testid^="audit-expand-"]').first.click(force=True)
            await page.wait_for_timeout(400)

        print("STEP 14: Open one source History/Log dialog")
        await page.goto(f"{base_url}/admin/access-control", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="access-control-page"]', timeout=20000)
        await page.fill('[data-testid="access-user-search"]', employee_phone)
        await page.wait_for_timeout(700)
        await employee_btn.click(force=True)
        await page.wait_for_timeout(700)
        history_btn = page.locator('[data-testid="global-record-history"]').first
        if await history_btn.count() > 0:
            await history_btn.click(force=True)
            await page.wait_for_selector('[data-testid="global-history-dialog"]', timeout=12000)
            await page.keyboard.press('Escape')
            print("PASS: Source History/Log dialog opened")
        else:
            print("WARN: Source History/Log button not found")

        await page.screenshot(path="/app/test_reports/screenshots/iteration128/automation_output/20261026_145501_7178b2fe29ff/desktop_audit_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
        overflow_desktop = await page.evaluate("""() => ({
            width: window.innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            hasOverflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"INFO: desktop overflow check: {json.dumps(overflow_desktop)}")

        # Required error scan
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        # Final role/direct grants state
        final_token_owner = await page.evaluate("() => localStorage.getItem('token')")
        final_state = await page.evaluate("""async ({baseUrl, token, phone}) => {
          const h = { 'Authorization': `Bearer ${token}` };
          const list = await fetch(`${baseUrl}/api/access-control/users?search=${encodeURIComponent(phone)}`, { headers: h });
          const listData = await list.json();
          const row = (listData.users || [])[0];
          if (!row) return { found: false };
          const detail = await fetch(`${baseUrl}/api/access-control/users/${row.id}`, { headers: h });
          const body = await detail.json();
          return { found: true, user_id: row.id, role_ids: body.role_ids || [], direct_permission_keys: body.direct_permission_keys || [] };
        }""", {"baseUrl": base_url, "token": final_token_owner, "phone": employee_phone})
        print(f"INFO: final employee access state => {json.dumps(final_state)}")

        await employee_context.close()
        print("UI acceptance test completed")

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


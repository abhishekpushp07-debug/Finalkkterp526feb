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
    artifacts = {"screenshots": {}, "checks": {}}

    async def parse_json_safe(resp):
        txt = await resp.text()
        try:
            return json.loads(txt), txt[:300]
        except Exception:
            return None, txt[:300]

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

        ls_dump = await page.evaluate("""() => {
            const out = {};
            for (let i=0; i<localStorage.length; i++) {
              const k = localStorage.key(i);
              out[k] = localStorage.getItem(k);
            }
            return out;
        }""")
        print(f"INFO: localStorage keys => {list(ls_dump.keys())}")

        owner_token = ls_dump.get("token") or ls_dump.get("access_token")
        assert owner_token, "Owner token missing in localStorage"
        print("PASS: Owner logged in")

        print("STEP 2: Resolve employee + role via API and assign")
        setup = await page.evaluate("""async ({baseUrl, token, empPhone, roleName}) => {
          const h = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };

          const result = { debug: {} };

          const uResp = await fetch(`${baseUrl}/api/access-control/users?search=RBAC126`, { headers: h });
          const uText = await uResp.text();
          result.debug.users_status = uResp.status;
          result.debug.users_preview = uText.slice(0, 200);
          let uBody = null;
          try { uBody = JSON.parse(uText); } catch (e) { return { ok:false, step:'users_non_json', debug: result.debug }; }

          const users = uBody.users || [];
          const emp = users.find(u => u.phone === empPhone) || null;
          if (!emp) return { ok:false, step:'employee_not_found', users_count: users.length, debug: result.debug };

          const roleResp = await fetch(`${baseUrl}/api/access-control/roles`, { headers: h });
          const roleText = await roleResp.text();
          result.debug.roles_status = roleResp.status;
          result.debug.roles_preview = roleText.slice(0, 200);
          let roleBody = null;
          try { roleBody = JSON.parse(roleText); } catch (e) { return { ok:false, step:'roles_non_json', debug: result.debug }; }

          const roles = roleBody.roles || [];
          let role = roles.find(r => r.name === roleName) || null;
          const expectedPerms = ['masters.project.view','masters.unit.view'];

          if (!role) {
            const createResp = await fetch(`${baseUrl}/api/access-control/roles`, {
              method: 'POST', headers: h,
              body: JSON.stringify({ name: roleName, permission_keys: expectedPerms })
            });
            const cText = await createResp.text();
            result.debug.create_role_status = createResp.status;
            result.debug.create_role_preview = cText.slice(0, 200);
            let cBody = null;
            try { cBody = JSON.parse(cText); } catch (e) { return { ok:false, step:'create_role_non_json', debug: result.debug }; }
            if (!createResp.ok) return { ok:false, step:'create_role_failed', body:cBody, debug:result.debug };
            role = { id: cBody.id, name: roleName, permission_keys: expectedPerms, revision: 1 };
          }

          const detailResp = await fetch(`${baseUrl}/api/access-control/users/${emp.id}`, { headers: h });
          const dText = await detailResp.text();
          result.debug.detail_status = detailResp.status;
          let detail = null;
          try { detail = JSON.parse(dText); } catch (e) { return { ok:false, step:'detail_non_json', debug: result.debug }; }
          if (!detailResp.ok) return { ok:false, step:'detail_failed', body: detail, debug: result.debug };

          const assignResp = await fetch(`${baseUrl}/api/access-control/users/${emp.id}`, {
            method: 'PUT', headers: h,
            body: JSON.stringify({
              role_ids: [role.id],
              direct_permission_keys: [],
              expected_revision: detail.access_revision,
              confirm_super_admin: false
            })
          });
          const aText = await assignResp.text();
          result.debug.assign_status = assignResp.status;
          result.debug.assign_preview = aText.slice(0, 200);
          let aBody = null;
          try { aBody = JSON.parse(aText); } catch (e) { return { ok:false, step:'assign_non_json', debug: result.debug }; }
          if (!assignResp.ok) return { ok:false, step:'assign_failed', body: aBody, debug: result.debug };

          const verifyResp = await fetch(`${baseUrl}/api/access-control/users/${emp.id}`, { headers: h });
          const vText = await verifyResp.text();
          let verify = null;
          try { verify = JSON.parse(vText); } catch (e) { return { ok:false, step:'verify_non_json', debug: result.debug }; }

          return {
            ok: true,
            employee_id: emp.id,
            role_id: role.id,
            role_ids: verify.role_ids || [],
            direct_permission_keys: verify.direct_permission_keys || [],
            debug: result.debug,
          };
        }""", {"baseUrl": base_url, "token": owner_token, "empPhone": employee_phone, "roleName": role_name})

        print(f"INFO: setup => {json.dumps(setup)}")
        assert setup.get("ok") is True, f"Setup failed: {setup}"
        employee_id = setup["employee_id"]

        print("STEP 3: Employee login desktop")
        browser = page.context.browser
        employee_context = await browser.new_context(viewport={"width": 1920, "height": 800})
        employee_page = await employee_context.new_page()

        await employee_page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await employee_page.fill('[data-testid="login-company-code"]', owner_code)
        await employee_page.fill('[data-testid="login-phone"]', employee_phone)
        await employee_page.click('[data-testid="login-submit"]', force=True)
        await employee_page.wait_for_url("**/dashboard", timeout=30000)
        employee_token = await employee_page.evaluate("() => localStorage.getItem('token') || localStorage.getItem('access_token')")

        print("STEP 4: Projects page checks")
        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="projects-sites-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)

        projects_page_visible = await employee_page.locator('[data-testid="projects-sites-page"]').is_visible()
        new_project_visible = await employee_page.locator('[data-testid="new-project-btn"]').is_visible()
        edit_project_visible = await employee_page.locator('[data-testid^="edit-project-"]').first.is_visible()
        project_cards_count = await employee_page.locator('[data-testid^="project-"]').count()

        focus_projects = await collect_focus_ids(employee_page, tabs=30)
        focus_projects_forbidden = [f for f in focus_projects if (f == 'new-project-btn' or str(f).startswith('edit-project-'))]

        overflow_projects_desktop = await get_overflow_state(employee_page)
        print(f"INFO: desktop projects overflow => {json.dumps(overflow_projects_desktop)}")
        print(f"INFO: projects page={projects_page_visible}, new={new_project_visible}, edit={edit_project_visible}, cards={project_cards_count}, forbidden_focus_hits={focus_projects_forbidden}")

        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_projects_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        print("STEP 5: Masters page checks")
        await employee_page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="masters-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)

        tab_units_visible = await employee_page.locator('[data-testid="tab-units"]').is_visible()
        tab_item_categories_visible = await employee_page.locator('[data-testid="tab-item-categories"]').is_visible()
        tab_expense_categories_visible = await employee_page.locator('[data-testid="tab-expense-categories"]').is_visible()
        tab_vehicles_visible = await employee_page.locator('[data-testid="tab-vehicles"]').is_visible()
        tab_labour_visible = await employee_page.locator('[data-testid="tab-labour"]').is_visible()
        tab_equipment_visible = await employee_page.locator('[data-testid="tab-equipment"]').is_visible()
        tab_hsn_visible = await employee_page.locator('[data-testid="tab-hsn"]').is_visible()

        new_unit_visible = await employee_page.locator('[data-testid="new-unit-btn"]').is_visible()
        edit_unit_visible = await employee_page.locator('[data-testid^="edit-unit-"]').first.is_visible()

        focus_masters = await collect_focus_ids(employee_page, tabs=30)
        forbidden_tabs = {'tab-item-categories','tab-expense-categories','tab-vehicles','tab-labour','tab-equipment','tab-hsn'}
        focus_masters_forbidden = [f for f in focus_masters if (f == 'new-unit-btn' or str(f).startswith('edit-unit-') or f in forbidden_tabs)]

        overflow_masters_desktop = await get_overflow_state(employee_page)
        print(f"INFO: desktop masters overflow => {json.dumps(overflow_masters_desktop)}")
        print(f"INFO: masters tabs units={tab_units_visible}, item={tab_item_categories_visible}, expense={tab_expense_categories_visible}, vehicles={tab_vehicles_visible}, labour={tab_labour_visible}, equipment={tab_equipment_visible}, hsn={tab_hsn_visible}, new_unit={new_unit_visible}, edit_unit={edit_unit_visible}, forbidden_focus_hits={focus_masters_forbidden}")

        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_masters_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        print("STEP 6: Mobile screenshots + overflow")
        await employee_page.set_viewport_size({"width": 390, "height": 844})

        await employee_page.goto(f"{base_url}/settings/projects", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="projects-sites-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)
        overflow_projects_mobile = await get_overflow_state(employee_page)
        print(f"INFO: mobile projects overflow => {json.dumps(overflow_projects_mobile)}")
        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_projects_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        await employee_page.goto(f"{base_url}/settings/masters", wait_until="domcontentloaded")
        await employee_page.wait_for_selector('[data-testid="masters-page"]', timeout=20000)
        await employee_page.wait_for_timeout(1200)
        overflow_masters_mobile = await get_overflow_state(employee_page)
        print(f"INFO: mobile masters overflow => {json.dumps(overflow_masters_mobile)}")
        await employee_page.screenshot(path="/app/test_reports/screenshots/iteration129/employee_masters_mobile_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await employee_page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        artifacts["checks"] = {
            "projects_desktop": {
                "page_visible": projects_page_visible,
                "new_project_visible": new_project_visible,
                "edit_project_visible": edit_project_visible,
                "project_cards_count": project_cards_count,
                "forbidden_focus_hits": focus_projects_forbidden,
                "overflow": overflow_projects_desktop,
            },
            "masters_desktop": {
                "tab_units_visible": tab_units_visible,
                "tab_item_categories_visible": tab_item_categories_visible,
                "tab_expense_categories_visible": tab_expense_categories_visible,
                "tab_vehicles_visible": tab_vehicles_visible,
                "tab_labour_visible": tab_labour_visible,
                "tab_equipment_visible": tab_equipment_visible,
                "tab_hsn_visible": tab_hsn_visible,
                "new_unit_visible": new_unit_visible,
                "edit_unit_visible": edit_unit_visible,
                "forbidden_focus_hits": focus_masters_forbidden,
                "overflow": overflow_masters_desktop,
            },
            "mobile_overflow": {
                "projects": overflow_projects_mobile,
                "masters": overflow_masters_mobile,
            }
        }

        artifacts["screenshots"] = {
            "projects_desktop": "/app/test_reports/screenshots/iteration129/employee_projects_desktop_1920x800.jpeg",
            "masters_desktop": "/app/test_reports/screenshots/iteration129/employee_masters_desktop_1920x800.jpeg",
            "projects_mobile": "/app/test_reports/screenshots/iteration129/employee_projects_mobile_390x844.jpeg",
            "masters_mobile": "/app/test_reports/screenshots/iteration129/employee_masters_mobile_390x844.jpeg",
        }

        await employee_context.close()

    except Exception as e:
        print(f"FAIL: UI verification error: {str(e)}")

    finally:
        print("STEP F1: Cleanup to zero roles/direct grants + stale JWT check")
        try:
            if owner_token and employee_id:
                cleanup = await page.evaluate("""async ({baseUrl, token, empId, staleToken}) => {
                  const h = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };

                  const dResp = await fetch(`${baseUrl}/api/access-control/users/${empId}`, { headers: h });
                  const dText = await dResp.text();
                  let detail = null;
                  try { detail = JSON.parse(dText); } catch (e) { return { ok:false, step:'detail_non_json', preview:dText.slice(0,200) }; }
                  if (!dResp.ok) return { ok:false, step:'detail_failed', status:dResp.status, body:detail };

                  const rResp = await fetch(`${baseUrl}/api/access-control/users/${empId}`, {
                    method: 'PUT', headers: h,
                    body: JSON.stringify({
                      role_ids: [],
                      direct_permission_keys: [],
                      expected_revision: detail.access_revision,
                      confirm_super_admin: false
                    })
                  });
                  const rText = await rResp.text();
                  let reset = null;
                  try { reset = JSON.parse(rText); } catch (e) { return { ok:false, step:'reset_non_json', preview:rText.slice(0,200) }; }
                  if (!rResp.ok) return { ok:false, step:'reset_failed', status:rResp.status, body:reset };

                  const vResp = await fetch(`${baseUrl}/api/access-control/users/${empId}`, { headers: h });
                  const vText = await vResp.text();
                  let verify = null;
                  try { verify = JSON.parse(vText); } catch (e) { return { ok:false, step:'verify_non_json', preview:vText.slice(0,200) }; }

                  let staleStatus = null;
                  if (staleToken) {
                    const pResp = await fetch(`${baseUrl}/api/projects`, { headers: { Authorization: `Bearer ${staleToken}` } });
                    staleStatus = pResp.status;
                  }

                  return {
                    ok: true,
                    role_ids: verify.role_ids || [],
                    direct_permission_keys: verify.direct_permission_keys || [],
                    stale_jwt_projects_status: staleStatus
                  };
                }""", {"baseUrl": base_url, "token": owner_token, "empId": employee_id, "staleToken": employee_token})

                print(f"INFO: cleanup => {json.dumps(cleanup)}")
                artifacts["checks"]["cleanup"] = cleanup
            else:
                print("WARN: cleanup skipped (missing owner token/employee id)")
        except Exception as ce:
            print(f"FAIL: cleanup exception: {str(ce)}")

        print(f"FINAL_ARTIFACTS: {json.dumps(artifacts)}")

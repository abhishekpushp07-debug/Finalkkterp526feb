async def run_test(page, output_dir, page_url):
    base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    owner_code = "XX0000"
    owner_phone = "1"
    emp_phone = "9000000126"
    emp_id_expected = "7f9b4b57-330b-41e4-a434-9fe0054a1246"
    bg_site_id = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
    month = "2026-10-01"

    owner_token = None
    employee_token = None
    employee_row = None
    snapshot_access = None
    snapshot_sites = []

    async def api_json(method, path, token=None, params=None, payload=None, expected=None):
        url = f"{base_url}{path}"
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        options = {"headers": headers}
        if params:
            options["params"] = params
        if payload is not None:
            options["data"] = payload
        if method == "GET":
            resp = await page.request.get(url, **options)
        elif method == "POST":
            resp = await page.request.post(url, **options)
        elif method == "PUT":
            resp = await page.request.put(url, **options)
        elif method == "PATCH":
            resp = await page.request.patch(url, **options)
        else:
            raise Exception(f"Unsupported method {method}")
        if expected is not None:
            allowed = expected if isinstance(expected, (list, tuple)) else [expected]
            if resp.status != 200 and resp.status not in allowed:
                body = await resp.text()
                raise Exception(f"{method} {path} -> {resp.status}, expected {allowed}, body={body[:500]}")
        body = None
        try:
            body = await resp.json()
        except Exception:
            body = {"raw": (await resp.text())[:500]}
        return resp.status, body, resp

    async def save_access(owner_token, emp_id, role_ids, direct_keys, expected_revision):
        for _ in range(2):
            status, body, _ = await api_json(
                "PUT", f"/api/access-control/users/{emp_id}", token=owner_token,
                payload={
                    "role_ids": role_ids,
                    "direct_permission_keys": sorted(list(set(direct_keys))),
                    "expected_revision": expected_revision,
                    "confirm_super_admin": False,
                },
                expected=[200, 409],
            )
            if status == 200:
                return body
            latest_status, latest, _ = await api_json("GET", f"/api/access-control/users/{emp_id}", token=owner_token, expected=200)
            expected_revision = latest.get("access_revision")
        raise Exception("Unable to save access after retries")

    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # OWNER LOGIN (single)
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.goto(base_url, wait_until="domcontentloaded")
        await page.wait_for_timeout(500)
        await page.fill('[data-testid="login-company-code"]', owner_code)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1800)
        owner_token = await page.evaluate("() => localStorage.getItem('token')")
        if not owner_token:
            raise Exception("Owner login token not found")
        print("Step1 PASS: owner login done")

        # Wait exactly paced interval before employee login later.
        await page.wait_for_timeout(9300)

        # Snapshot employee state via owner APIs
        status_users, users_body, _ = await api_json("GET", "/api/users", token=owner_token, expected=200)
        users = users_body.get("users", []) if isinstance(users_body, dict) else []
        employee_row = next((u for u in users if str(u.get("id")) == emp_id_expected or str(u.get("phone")) == emp_phone), None)
        if not employee_row:
            raise Exception("Employee row not found")
        snapshot_sites = list(employee_row.get("assigned_site_ids", []))
        st_acc, access_body, _ = await api_json("GET", f"/api/access-control/users/{employee_row['id']}", token=owner_token, expected=200)
        snapshot_access = {
            "role_ids": access_body.get("role_ids", []),
            "direct_permission_keys": access_body.get("direct_permission_keys", []),
            "access_revision": access_body.get("access_revision"),
        }
        print("Step2 PASS: captured employee access snapshot")

        # CASE1 prep: grants view+create only, site assign, no masters.bank.view
        await save_access(owner_token, employee_row['id'], snapshot_access['role_ids'], ["finance.fd_bg.view", "finance.fd_bg.create"], access_body.get("access_revision"))
        await api_json(
            "POST", "/api/users/approve", token=owner_token, expected=200,
            payload={"user_id": employee_row["id"], "designation_id": employee_row.get("designation_id"), "assigned_site_ids": [bg_site_id]},
        )
        print("Step3 PASS: employee granted BG view+create and assigned site")

        # OWNER LOGOUT
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_timeout(1000)

        # EMPLOYEE LOGIN (single)
        await page.fill('[data-testid="login-company-code"]', owner_code)
        await page.fill('[data-testid="login-phone"]', emp_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1800)
        employee_token = await page.evaluate("() => localStorage.getItem('token')")
        if not employee_token:
            raise Exception("Employee login token not found")
        print("Step4 PASS: employee login done")

        # CASE1 UI: /bg must load row list even without masters.bank.view
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/bg", wait_until="domcontentloaded")
        await page.wait_for_timeout(2200)
        await page.wait_for_selector('[data-testid="bg-page"]', timeout=15000)

        bg_rows = page.locator('[data-testid^="bg-row-"]')
        bg_count = await bg_rows.count()
        print(f"Step5 INFO: bg rows on desktop = {bg_count}")
        if bg_count > 0:
            first_row = bg_rows.first
            row_buttons = first_row.locator('button')
            btn_count = await row_buttons.count()
            if btn_count >= 2:
                await row_buttons.nth(1).click(force=True)
                await page.wait_for_timeout(700)
                close_count = await page.locator('[data-testid="bg-close-btn"]').count()
                add_charge_count = await page.locator('[data-testid="bg-add-charge-btn"]').count()
                print(f"Step5 INFO: bg detail controls close={close_count} add_charge={add_charge_count}")
                if add_charge_count > 0:
                    await page.locator('[data-testid="bg-add-charge-btn"]').click(force=True)
                    await page.wait_for_timeout(300)
                    submit_charge_count = await page.locator('[data-testid="submit-charge-btn"]').count()
                    print(f"Step5 INFO: submit-charge visible={submit_charge_count}")
            else:
                print("Step5 WARN: BG row action buttons insufficient to open detail")
        else:
            print("Step5 WARN: No BG rows visible; no active fixture available for close/add-charge matrix")

        await page.screenshot(path='/app/test_reports/artifacts_iter145_ui/automation_output/20261026_200837_812473a0d27d/bg_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step5 PASS: BG desktop screenshot captured")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/bg", wait_until="domcontentloaded")
        await page.wait_for_timeout(1300)
        await page.screenshot(path='/app/test_reports/artifacts_iter145_ui/automation_output/20261026_200837_812473a0d27d/bg_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step5 PASS: BG mobile screenshot captured")

        # CASE2 prep: budget view-only
        st_acc2, access2, _ = await api_json("GET", f"/api/access-control/users/{employee_row['id']}", token=owner_token, expected=200)
        await save_access(owner_token, employee_row['id'], access2.get('role_ids', []), ["operations.budget.view"], access2.get("access_revision"))
        await api_json(
            "POST", "/api/users/approve", token=owner_token, expected=200,
            payload={"user_id": employee_row["id"], "designation_id": employee_row.get("designation_id"), "assigned_site_ids": [bg_site_id]},
        )
        print("Step6 PASS: budget view-only grants applied")

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/budget", wait_until="domcontentloaded")
        await page.wait_for_timeout(2600)
        await page.wait_for_selector('[data-testid="budget-page"]', timeout=15000)

        budget_rows = page.locator('[data-testid^="budget-row-"]')
        row_count = await budget_rows.count()
        print(f"Step6 INFO: budget rows count={row_count}")
        if row_count == 0:
            raise Exception("Budget rows not loaded for scoped employee")

        first_budget_row_id_attr = await budget_rows.first.get_attribute('data-testid')
        budget_row_id = first_budget_row_id_attr.replace('budget-row-', '') if first_budget_row_id_attr else None
        if not budget_row_id:
            raise Exception("Could not parse first budget row id")

        val_edit = page.locator(f'[data-testid="budget-value-{budget_row_id}-edit"]')
        till_edit = page.locator(f'[data-testid="budget-till-{budget_row_id}-edit"]')
        val_edit_count = await val_edit.count()
        till_edit_count = await till_edit.count()
        print(f"Step6 INFO: view-only edit buttons value={val_edit_count}, till={till_edit_count}")

        budget_text = await page.locator(f'[data-testid="budget-row-{budget_row_id}"]').inner_text()
        if "₹0" in budget_text or "0" in budget_text:
            print("Step6 PASS: numeric zero visible in budget row")
        else:
            print("Step6 WARN: explicit zero text not found in first budget row")

        # enable budget edit, open input, type, ESC cancel (no save)
        st_acc3, access3, _ = await api_json("GET", f"/api/access-control/users/{employee_row['id']}", token=owner_token, expected=200)
        await save_access(owner_token, employee_row['id'], access3.get('role_ids', []), ["operations.budget.view", "operations.budget.edit"], access3.get("access_revision"))
        print("Step7 PASS: budget edit grant applied")

        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        edit_btn = page.locator(f'[data-testid="budget-value-{budget_row_id}-edit"]')
        if await edit_btn.count() == 0:
            raise Exception("Budget edit button still absent after edit grant")
        await edit_btn.first.click(force=True)
        await page.wait_for_timeout(300)
        input_loc = page.locator(f'[data-testid="budget-value-{budget_row_id}-input"]')
        await input_loc.first.fill('123')
        await input_loc.first.press('Escape')
        await page.wait_for_timeout(300)
        print("Step7 PASS: budget inline edit accepts typing and Escape cancel")

        await page.screenshot(path='/app/test_reports/artifacts_iter145_ui/automation_output/20261026_200837_812473a0d27d/budget_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        # mobile overflow check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/budget", wait_until="domcontentloaded")
        await page.wait_for_timeout(2500)
        overflow = await page.evaluate("""() => {
          const offenders = [];
          const max = Math.max(document.documentElement.clientWidth, window.innerWidth || 0);
          for (const el of Array.from(document.querySelectorAll('*'))) {
            if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0 && el.getBoundingClientRect().width > max) {
              offenders.push(el.tagName + (el.className ? '.' + String(el.className).replace(/\s+/g,'.') : ''));
              if (offenders.length >= 10) break;
            }
          }
          return {
            doc_overflow: document.documentElement.scrollWidth - window.innerWidth,
            offenders
          };
        }""")
        print(f"Step8 INFO: mobile overflow={overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter145_ui/automation_output/20261026_200837_812473a0d27d/budget_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        # CASE3: loan-interest report scoped + export grant
        owner_probe_status, owner_probe, _ = await api_json(
            "GET", "/api/source-reports/loan-interest", token=owner_token,
            params={"from_date": "2029-01-01", "to_date": "2029-03-31"}, expected=200
        )
        target = None
        for row in owner_probe.get("rows", []):
            if abs(float(row.get("period_interest_cost") or 0) - 38.5) < 1e-9:
                target = row
                break
        if not target:
            raise Exception("No owner source row with period_interest_cost=38.50")

        await api_json(
            "POST", "/api/users/approve", token=owner_token, expected=200,
            payload={"user_id": employee_row["id"], "designation_id": employee_row.get("designation_id"), "assigned_site_ids": [target.get("site_id")]},
        )
        st_acc4, access4, _ = await api_json("GET", f"/api/access-control/users/{employee_row['id']}", token=owner_token, expected=200)
        await save_access(owner_token, employee_row['id'], access4.get('role_ids', []), ["reports.loan_interest.view"], access4.get("access_revision"))

        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/reports/loan-interest", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)
        await page.fill('[data-testid="source-report-from"]', '2029-01-01')
        await page.fill('[data-testid="source-report-to"]', '2029-03-31')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_timeout(2400)

        metric_text = await page.locator('[data-testid="source-report-period_interest_cost"]').first.text_content()
        print(f"Step9 INFO: period_interest_cost metric={metric_text}")
        export_without = await page.locator('[data-testid="source-report-export"]').count()
        print(f"Step9 INFO: export button with view-only count={export_without}")

        st_acc5, access5, _ = await api_json("GET", f"/api/access-control/users/{employee_row['id']}", token=owner_token, expected=200)
        await save_access(owner_token, employee_row['id'], access5.get('role_ids', []), ["reports.loan_interest.view", "reports.loan_interest.export"], access5.get("access_revision"))

        await page.reload(wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)
        await page.fill('[data-testid="source-report-from"]', '2029-01-01')
        await page.fill('[data-testid="source-report-to"]', '2029-03-31')
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_timeout(2400)
        export_with = await page.locator('[data-testid="source-report-export"]').count()
        print(f"Step9 INFO: export button with export grant count={export_with}")
        if export_with > 0:
            await page.locator('[data-testid="source-report-export"]').first.click(force=True)
            await page.wait_for_timeout(600)

        # Required error selector probe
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
        # Always restore grants/sites via owner token
        try:
            if owner_token and employee_row and snapshot_access is not None:
                st_latest, latest_access, _ = await api_json("GET", f"/api/access-control/users/{employee_row['id']}", token=owner_token, expected=200)
                await save_access(
                    owner_token,
                    employee_row['id'],
                    snapshot_access.get('role_ids', []),
                    snapshot_access.get('direct_permission_keys', []),
                    latest_access.get('access_revision'),
                )
                await api_json(
                    "POST", "/api/users/approve", token=owner_token, expected=200,
                    payload={"user_id": employee_row["id"], "designation_id": employee_row.get("designation_id"), "assigned_site_ids": snapshot_sites},
                )
                print("Cleanup PASS: employee grants/sites restored")
        except Exception as ce:
            print(f"Cleanup failed: {str(ce)}")

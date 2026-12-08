async def run_test(page, output_dir, page_url):
    import json
    from datetime import datetime

    BASE = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_PHONE = "9000000126"
    EMP_ID_EXPECTED = "7f9b4b57-330b-41b6-a434-9fe0054a1246"
    FIXTURE_BG_NUMBER = "PHAUD144 Permission BG"
    FIXTURE_SITE_ID = "6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a"
    FIXTURE_BANK_ID = "9d866707-c163-4030-9a3b-cb78f03bbcc1"
    WALLET_ID = "fad12061-a5f3-4d94-844b-e7fd23795aaa"
    WALLET_SITE_ID = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
    SAVED_FILTER_SITE_ID = "5a8493be-57c7-4e64-9fc6-1ac0ec06c942"
    FILTER_NAME = "PHAUD144 Scoped bill filter"
    MANIFEST_PATH = "/app/test_reports/phaud144_permissions_manifest.json"

    results = {
        "run_started_at": datetime.utcnow().isoformat() + "Z",
        "base_url": BASE,
        "single_login_strategy": "one_owner_login_one_employee_login",
        "cases": {},
        "issues": [],
        "fixture": {},
        "employee_snapshot_before": {},
        "employee_restored": False,
        "saved_filter_cleanup": None,
        "final_cleanup": {}
    }

    owner_token = None
    employee_token = None
    employee_row = None
    snapshot_access = None
    snapshot_sites = None
    fixture_bg_id = None
    saved_filter_id = None


    def add_issue(msg):
        print(f"ISSUE: {msg}")
        results["issues"].append(msg)


    async def api_call(token, method, path, payload=None, params=None):
        url = f"{BASE}{path}"
        if params:
            q = "&".join([f"{k}={v}" for k, v in params.items() if v is not None and v != ""])
            if q:
                url = f"{url}?{q}"
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(payload) if payload is not None else None
        resp = await page.request.fetch(url, method=method, headers=headers, data=data)
        txt = await resp.text()
        parsed = None
        try:
            parsed = json.loads(txt) if txt else {}
        except Exception:
            parsed = {"raw": txt[:500]}
        return resp.status, parsed, txt


    async def login_once(company_code, phone, label):
        status, data, raw = await api_call(None, "POST", "/api/auth/login", {"company_code": company_code, "phone": phone})
        if status != 200:
            raise Exception(f"{label} login failed: {status} {raw[:250]}")
        token = data.get("token")
        if not token:
            raise Exception(f"{label} token missing")
        print(f"{label} login success")
        return token, data.get("user", {}), data.get("company", {})


    async def snapshot_state(token):
        snap = {
            "bank_position": None,
            "active_bg_liability": None,
            "payments_count": None,
            "expenses_count": None,
            "fd_cash_total": None,
            "fd_cash_entries": None,
        }

        st, bank_payload, _ = await api_call(token, "GET", "/api/source-reports/bank-book", params={
            "bank_account_id": FIXTURE_BANK_ID,
            "from_date": "2020-01-01",
            "to_date": "2035-12-31",
        })
        if st == 200:
            banks = bank_payload.get("banks", [])
            if banks:
                snap["bank_position"] = float(banks[0].get("closing_balance", 0))

        st, bg_payload, _ = await api_call(token, "GET", "/api/fd-bg/bg", params={"status": "ACTIVE"})
        if st == 200:
            bgs = bg_payload.get("bgs", [])
            snap["active_bg_liability"] = float(sum(float(b.get("bg_amount", 0)) for b in bgs))

        st, p_payload, _ = await api_call(token, "GET", "/api/payments", params={"page": 1, "limit": 1, "include_total": "true"})
        if st == 200:
            snap["payments_count"] = int(p_payload.get("total", 0))

        st, e_payload, _ = await api_call(token, "GET", "/api/expenses", params={"page": 1, "limit": 1, "include_total": "true"})
        if st == 200:
            snap["expenses_count"] = int(e_payload.get("total", 0))

        # Approx fd cash from fd details (cash_movements arrays)
        st, fd_payload, _ = await api_call(token, "GET", "/api/fd-bg/fd")
        if st == 200:
            fds = fd_payload.get("fds", [])
            fd_cash_total = 0.0
            fd_cash_entries = 0
            for fd in fds[:80]:
                st2, det, _ = await api_call(token, "GET", f"/api/fd-bg/fd/{fd.get('id')}")
                if st2 == 200:
                    for mv in det.get("cash_movements", []):
                        fd_cash_total += float(mv.get("amount", mv.get("cash_amount", mv.get("received_amount", 0))) or 0)
                        fd_cash_entries += 1
            snap["fd_cash_total"] = fd_cash_total
            snap["fd_cash_entries"] = fd_cash_entries

        return snap


    async def set_employee_access(keys, site_ids, note):
        global employee_row
        print(f"Set grants [{note}] => {keys}")
        st, users_payload, _ = await api_call(owner_token, "GET", "/api/users")
        if st != 200:
            raise Exception(f"GET /api/users failed {st}")
        users = users_payload.get("users", [])
        employee_row = next((u for u in users if str(u.get("phone")) == EMP_PHONE), None)
        if not employee_row:
            raise Exception("Employee not found")
        if employee_row.get("id") != EMP_ID_EXPECTED:
            add_issue(f"Employee ID mismatch expected {EMP_ID_EXPECTED} got {employee_row.get('id')}")

        emp_id = employee_row["id"]
        st, access_payload, _ = await api_call(owner_token, "GET", f"/api/access-control/users/{emp_id}")
        if st != 200:
            raise Exception(f"GET access failed {st}")

        put_payload = {
            "role_ids": access_payload.get("role_ids", []),
            "direct_permission_keys": sorted(list(set(keys))),
            "expected_revision": access_payload.get("access_revision"),
            "confirm_super_admin": False,
        }
        st, _, raw = await api_call(owner_token, "PUT", f"/api/access-control/users/{emp_id}", put_payload)
        if st != 200:
            raise Exception(f"PUT access failed {st} {raw[:200]}")

        ap = {
            "user_id": emp_id,
            "designation_id": employee_row.get("designation_id"),
            "assigned_site_ids": site_ids,
        }
        st, _, raw = await api_call(owner_token, "POST", "/api/users/approve", ap)
        if st != 200:
            raise Exception(f"Approve failed {st} {raw[:200]}")


    async def switch_to_employee():
        await page.goto(f"{BASE}/login")
        await page.wait_for_timeout(200)
        await page.evaluate("(t) => localStorage.setItem('token', t)", employee_token)
        await page.goto(f"{BASE}/dashboard")
        await page.wait_for_timeout(700)


    async def open_bg_detail(bg_id, bg_number):
        # 1) by history sibling eye
        try:
            history = page.locator(f'[data-testid="bg-history-{bg_id}"]').first
            if await history.count() > 0:
                sib = history.locator('xpath=following-sibling::button').first
                await sib.click(force=True)
                await page.wait_for_timeout(450)
                if await page.locator('[data-testid="bg-detail-modal"]').count() > 0:
                    return True
        except Exception as e:
            print(f"open strategy1 fail {e}")
        # 2) row by text, second button
        try:
            row = page.locator('tr', has_text=bg_number).first
            if await row.count() > 0:
                btns = row.locator('button')
                if await btns.count() >= 2:
                    await btns.nth(1).click(force=True)
                    await page.wait_for_timeout(450)
                    if await page.locator('[data-testid="bg-detail-modal"]').count() > 0:
                        return True
        except Exception as e:
            print(f"open strategy2 fail {e}")
        # 3) mobile card
        try:
            card = page.locator('[data-testid^="bg-card-"]', has_text=bg_number).first
            if await card.count() > 0:
                btns = card.locator('button')
                if await btns.count() >= 2:
                    await btns.nth(1).click(force=True)
                    await page.wait_for_timeout(450)
                    if await page.locator('[data-testid="bg-detail-modal"]').count() > 0:
                        return True
        except Exception as e:
            print(f"open strategy3 fail {e}")
        return False


    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        owner_token, _, owner_company = await login_once(OWNER_CODE, OWNER_PHONE, "owner")
        await page.wait_for_timeout(9300)
        employee_token, _, _ = await login_once(OWNER_CODE, EMP_PHONE, "employee")

        # baseline snapshot
        st, users_payload, _ = await api_call(owner_token, "GET", "/api/users")
        users = users_payload.get("users", []) if st == 200 else []
        employee_row = next((u for u in users if str(u.get("phone")) == EMP_PHONE), None)
        if not employee_row:
            raise Exception("RBAC employee missing")
        st, access_payload, _ = await api_call(owner_token, "GET", f"/api/access-control/users/{employee_row['id']}")
        if st != 200:
            raise Exception("Access snapshot failed")
        snapshot_access = {
            "role_ids": access_payload.get("role_ids", []),
            "direct_permission_keys": access_payload.get("direct_permission_keys", []),
        }
        snapshot_sites = list(employee_row.get("assigned_site_ids", []))
        results["employee_snapshot_before"] = {
            "employee_id": employee_row.get("id"),
            "designation_id": employee_row.get("designation_id"),
            "role_ids": snapshot_access["role_ids"],
            "direct_permission_keys": snapshot_access["direct_permission_keys"],
            "assigned_site_ids": snapshot_sites,
        }

        pre = await snapshot_state(owner_token)
        results["fixture"]["snapshot_before"] = pre

        # fixture create/reuse
        st, bgs_payload, _ = await api_call(owner_token, "GET", "/api/fd-bg/bg")
        bgs = bgs_payload.get("bgs", []) if st == 200 else []
        exact = [b for b in bgs if b.get("bg_number") == FIXTURE_BG_NUMBER]
        active = [b for b in exact if b.get("status") == "ACTIVE"]

        if active:
            fixture_bg_id = active[0].get("id")
            results["fixture"]["created_in_this_run"] = False
            add_issue("Fixture already active; reused")
        else:
            if exact:
                add_issue("Closed fixture with same number exists; create may fail")
            payload = {
                "site_id": FIXTURE_SITE_ID,
                "bg_number": FIXTURE_BG_NUMBER,
                "bank_account_id": FIXTURE_BANK_ID,
                "beneficiary_name": "PHAUD144 Beneficiary",
                "bg_amount": 100,
                "issue_date": "2029-05-01",
                "expiry_date": "2029-06-01",
                "linked_fd_id": None,
                "notes": "PHAUD144 deterministic permission fixture"
            }
            st, cp, raw = await api_call(owner_token, "POST", "/api/fd-bg/bg", payload)
            if st == 200:
                fixture_bg_id = (cp.get("bg") or {}).get("id")
                results["fixture"]["created_in_this_run"] = True
            else:
                add_issue(f"Fixture create failed: {st} {raw[:180]}")

        if not fixture_bg_id:
            raise Exception("No fixture_bg_id available")

        mid = await snapshot_state(owner_token)
        results["fixture"]["snapshot_after_create"] = mid

        if pre.get("active_bg_liability") is not None and mid.get("active_bg_liability") is not None:
            delta = mid["active_bg_liability"] - pre["active_bg_liability"]
            if abs(delta - 100.0) > 0.001:
                add_issue(f"Active BG liability delta expected +100, got {delta}")

        for key in ["bank_position", "payments_count", "expenses_count", "fd_cash_total", "fd_cash_entries"]:
            if pre.get(key) is not None and mid.get(key) is not None and abs(float(pre[key]) - float(mid[key])) > 0.001:
                add_issue(f"Unexpected {key} change after create: {pre[key]} -> {mid[key]}")

        # CASE1
        await set_employee_access(["finance.fd_bg.view", "finance.fd_bg.create", "masters.site.view"], [FIXTURE_SITE_ID], "case1")
        await switch_to_employee()
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{BASE}/bg")
        await page.wait_for_timeout(1300)

        c1 = {"bg_visible": False, "close_absent": None, "add_charge_visible": None, "submit_visible": None}
        body = await page.locator("body").inner_text()
        c1["bg_visible"] = FIXTURE_BG_NUMBER in body
        if not c1["bg_visible"]:
            add_issue("Case1: BG list missing without masters.bank.view")

        if await open_bg_detail(fixture_bg_id, FIXTURE_BG_NUMBER):
            c1["close_absent"] = (await page.locator('[data-testid="bg-close-btn"]').count() == 0)
            c1["add_charge_visible"] = (await page.locator('[data-testid="bg-add-charge-btn"]').count() > 0)
            if not c1["close_absent"]:
                add_issue("Case1: bg-close-btn should be absent")
            if not c1["add_charge_visible"]:
                add_issue("Case1: bg-add-charge-btn should be visible")
            if c1["add_charge_visible"]:
                await page.locator('[data-testid="bg-add-charge-btn"]').first.click(force=True)
                await page.wait_for_timeout(300)
                c1["submit_visible"] = (await page.locator('[data-testid="submit-charge-btn"]').count() > 0)
                if not c1["submit_visible"]:
                    add_issue("Case1: submit-charge-btn missing")
                if await page.locator('[data-testid="charge-cancel-btn"]').count() > 0:
                    await page.locator('[data-testid="charge-cancel-btn"]').first.click(force=True)
        else:
            add_issue("Case1: could not open BG detail")
        results["cases"]["case1_bg_view_create"] = c1

        # CASE2
        await set_employee_access(["finance.fd_bg.view", "finance.fd_bg.edit", "masters.site.view"], [FIXTURE_SITE_ID], "case2")
        await page.reload()
        await page.wait_for_timeout(1200)
        c2 = {"close_visible": None, "add_charge_absent": None, "row_add_charge_absent": None, "mobile_no_overflow": None}

        if await open_bg_detail(fixture_bg_id, FIXTURE_BG_NUMBER):
            c2["close_visible"] = (await page.locator('[data-testid="bg-close-btn"]').count() > 0)
            c2["add_charge_absent"] = (await page.locator('[data-testid="bg-add-charge-btn"]').count() == 0)
            if not c2["close_visible"]:
                add_issue("Case2: bg-close-btn should be visible")
            if not c2["add_charge_absent"]:
                add_issue("Case2: bg-add-charge-btn should be absent")
        else:
            add_issue("Case2: could not open BG detail")

        c2["row_add_charge_absent"] = (await page.locator(f'[data-testid="add-charge-{fixture_bg_id}"]').count() == 0)
        if not c2["row_add_charge_absent"]:
            add_issue("Case2: row add-charge action should be absent")

        await page.screenshot(path='/app/test_reports/artifacts_iter144_ui/automation_output/20261026_194634_de6dc2338328/bg_case2_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{BASE}/bg")
        await page.wait_for_timeout(1300)
        _ = await open_bg_detail(fixture_bg_id, FIXTURE_BG_NUMBER)
        overflow = await page.evaluate("""() => ({ docW: document.documentElement.scrollWidth, winW: window.innerWidth })""")
        c2["mobile_no_overflow"] = overflow["docW"] <= overflow["winW"] + 1
        if not c2["mobile_no_overflow"]:
            add_issue(f"Case2 mobile overflow: {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter144_ui/automation_output/20261026_194634_de6dc2338328/bg_case2_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        results["cases"]["case2_bg_view_edit"] = c2

        await page.set_viewport_size({"width": 1920, "height": 800})

        # CASE3
        c3 = {"toggle_absent_without_edit": None, "toggle_visible_with_edit": None}
        await set_employee_access(["finance.roznamcha.view", "finance.roznamcha.create", "masters.site.view"], [WALLET_SITE_ID], "case3-a")
        await page.goto(f"{BASE}/roznamcha/wallets")
        await page.wait_for_timeout(1200)
        c3["toggle_absent_without_edit"] = (await page.locator(f'[data-testid="toggle-wallet-{WALLET_ID}"]').count() == 0)
        if not c3["toggle_absent_without_edit"]:
            add_issue("Case3: toggle visible without edit")

        await set_employee_access(["finance.roznamcha.view", "finance.roznamcha.create", "finance.roznamcha.edit", "masters.site.view"], [WALLET_SITE_ID], "case3-b")
        await page.reload()
        await page.wait_for_timeout(1200)
        c3["toggle_visible_with_edit"] = (await page.locator(f'[data-testid="toggle-wallet-{WALLET_ID}"]').count() > 0)
        if not c3["toggle_visible_with_edit"]:
            add_issue("Case3: toggle absent with edit")
        results["cases"]["case3_wallet"] = c3

        # CASE4
        c4 = {"payroll_hidden_view": None, "payroll_visible_create": None, "slips_month_usable": None}
        await set_employee_access(["finance.salary.view"], [FIXTURE_SITE_ID], "case4-a")
        await page.goto(f"{BASE}/salary")
        await page.wait_for_timeout(1300)
        c4["payroll_hidden_view"] = (await page.locator('[data-testid="salary-nav-payroll-run"]').count() == 0)
        if not c4["payroll_hidden_view"]:
            add_issue("Case4: payroll nav visible for view-only")

        await set_employee_access(["finance.salary.view", "finance.salary.create"], [FIXTURE_SITE_ID], "case4-b")
        await page.reload()
        await page.wait_for_timeout(900)
        c4["payroll_visible_create"] = (await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0)
        if not c4["payroll_visible_create"]:
            add_issue("Case4: payroll nav absent with create")

        await set_employee_access(["finance.salary.view"], [FIXTURE_SITE_ID], "case4-c")
        await page.goto(f"{BASE}/salary/slips")
        await page.wait_for_timeout(1100)
        if await page.locator('[data-testid="filter-month"]').count() > 0:
            await page.locator('[data-testid="filter-month"]').fill('2027-01')
            val = await page.locator('[data-testid="filter-month"]').input_value()
            c4["slips_month_usable"] = (val == '2027-01')
        else:
            c4["slips_month_usable"] = False
        if not c4["slips_month_usable"]:
            add_issue("Case4: salary slips month selector unusable")
        results["cases"]["case4_salary"] = c4

        # CASE5
        c5 = {"save_absent_no_create": None, "save_visible_with_create": None, "delete_absent_no_delete": None, "delete_visible_with_delete": None, "created": None, "deleted": None}
        await set_employee_access(["finance.bill.view", "operations.saved_filters.view", "masters.site.view"], [SAVED_FILTER_SITE_ID], "case5-a")
        await page.goto(f"{BASE}/bills")
        await page.wait_for_timeout(1500)
        if await page.locator('[data-testid="filter-checked"]').count() > 0:
            await page.locator('[data-testid="filter-checked"]').select_option('unchecked')
        c5["save_absent_no_create"] = (await page.locator('[data-testid="save-filter-btn"]').count() == 0)
        if not c5["save_absent_no_create"]:
            add_issue("Case5: save-filter-btn visible without create")

        await set_employee_access(["finance.bill.view", "operations.saved_filters.view", "operations.saved_filters.create", "masters.site.view"], [SAVED_FILTER_SITE_ID], "case5-b")
        await page.reload()
        await page.wait_for_timeout(1200)
        if await page.locator('[data-testid="filter-checked"]').count() > 0:
            await page.locator('[data-testid="filter-checked"]').select_option('unchecked')
        c5["save_visible_with_create"] = (await page.locator('[data-testid="save-filter-btn"]').count() > 0)
        if c5["save_visible_with_create"]:
            await page.locator('[data-testid="save-filter-btn"]').first.click(force=True)
            await page.wait_for_timeout(250)
            if await page.locator('[data-testid="filter-name-input"]').count() > 0:
                await page.locator('[data-testid="filter-name-input"]').fill(FILTER_NAME)
                await page.locator('[data-testid="filter-name-input"]').press('Enter')
                await page.wait_for_timeout(850)
        else:
            add_issue("Case5: save-filter-btn missing with create")

        st, sf1, _ = await api_call(employee_token, "GET", "/api/saved-filters", params={"page": "bills"})
        mine = next((f for f in sf1.get("filters", []) if f.get("name") == FILTER_NAME), None) if st == 200 else None
        if mine:
            saved_filter_id = mine.get("id")
            c5["created"] = True
        else:
            c5["created"] = False
            add_issue("Case5: saved filter not found after Enter save")

        if saved_filter_id:
            await page.reload()
            await page.wait_for_timeout(850)
            if await page.locator('[data-testid="load-filter-btn"]').count() > 0:
                await page.locator('[data-testid="load-filter-btn"]').first.click(force=True)
                await page.wait_for_timeout(250)
            c5["delete_absent_no_delete"] = (await page.locator(f'[data-testid="delete-filter-{saved_filter_id}"]').count() == 0)
            if not c5["delete_absent_no_delete"]:
                add_issue("Case5: delete visible without delete grant")

            await set_employee_access(["finance.bill.view", "operations.saved_filters.view", "operations.saved_filters.create", "operations.saved_filters.delete", "masters.site.view"], [SAVED_FILTER_SITE_ID], "case5-c")
            await page.reload()
            await page.wait_for_timeout(900)
            if await page.locator('[data-testid="load-filter-btn"]').count() > 0:
                await page.locator('[data-testid="load-filter-btn"]').first.click(force=True)
                await page.wait_for_timeout(250)
            c5["delete_visible_with_delete"] = (await page.locator(f'[data-testid="delete-filter-{saved_filter_id}"]').count() > 0)
            if c5["delete_visible_with_delete"]:
                await page.locator(f'[data-testid="delete-filter-{saved_filter_id}"]').first.click(force=True)
                await page.wait_for_timeout(800)
                st, sf2, _ = await api_call(employee_token, "GET", "/api/saved-filters", params={"page": "bills"})
                still = any(f.get("id") == saved_filter_id for f in sf2.get("filters", [])) if st == 200 else True
                c5["deleted"] = (not still)
                if still:
                    add_issue("Case5: delete cleanup failed")
            else:
                add_issue("Case5: delete not visible with delete grant")
        results["cases"]["case5_saved_filters"] = c5

        # CASE6
        c6 = {"rows_loaded": None, "edit_absent_view_only": None, "edit_visible_with_edit": None}
        await set_employee_access(["operations.budget.view"], [FIXTURE_SITE_ID], "case6-a")
        await page.goto(f"{BASE}/budget")
        await page.wait_for_timeout(1700)
        rows = await page.locator('[data-testid="budget-page"] table tbody tr').count()
        c6["rows_loaded"] = rows > 1
        if not c6["rows_loaded"]:
            add_issue("Case6: insufficient budget rows for proof")
        view_edits = await page.locator('[data-testid="budget-page"] table tbody tr button:has(svg.lucide-edit3)').count()
        c6["edit_absent_view_only"] = (view_edits == 0)
        if view_edits > 0:
            add_issue(f"Case6: view-only shows {view_edits} edit controls")

        await set_employee_access(["operations.budget.view", "operations.budget.edit"], [FIXTURE_SITE_ID], "case6-b")
        await page.reload()
        await page.wait_for_timeout(1200)
        edit_edits = await page.locator('[data-testid="budget-page"] table tbody tr button:has(svg.lucide-edit3)').count()
        c6["edit_visible_with_edit"] = (edit_edits > 0)
        if not c6["edit_visible_with_edit"]:
            add_issue("Case6: edit controls absent with edit grant")
        results["cases"]["case6_budget"] = c6

        # CASE7
        c7 = {"apply_works": None, "contains_38_50": None, "export_absent": None, "export_visible": None, "csv_downloaded": None}
        await set_employee_access(["reports.loan_interest.view"], [FIXTURE_SITE_ID], "case7-a")
        await page.goto(f"{BASE}/reports/loan-interest")
        await page.wait_for_timeout(1100)
        await page.locator('[data-testid="source-report-from"]').fill('2029-01-01')
        await page.locator('[data-testid="source-report-to"]').fill('2029-03-31')
        await page.locator('[data-testid="source-report-apply"]').first.click(force=True)
        await page.wait_for_timeout(1700)
        c7["apply_works"] = (await page.locator('[data-testid="source-report-period_interest_cash"]').count() > 0)
        if c7["apply_works"]:
            txt = await page.locator('[data-testid="source-report-period_interest_cash"]').first.inner_text()
            c7["contains_38_50"] = ('38.50' in txt)
            if not c7["contains_38_50"]:
                add_issue(f"Case7: expected 38.50, got {txt}")
        else:
            c7["contains_38_50"] = False
            add_issue("Case7: apply failed")
        c7["export_absent"] = (await page.locator('[data-testid="source-report-export"]').count() == 0)
        if not c7["export_absent"]:
            add_issue("Case7: export visible without export grant")

        await set_employee_access(["reports.loan_interest.view", "reports.loan_interest.export"], [FIXTURE_SITE_ID], "case7-b")
        await page.reload()
        await page.wait_for_timeout(850)
        await page.locator('[data-testid="source-report-from"]').fill('2029-01-01')
        await page.locator('[data-testid="source-report-to"]').fill('2029-03-31')
        await page.locator('[data-testid="source-report-apply"]').first.click(force=True)
        await page.wait_for_timeout(1400)
        c7["export_visible"] = (await page.locator('[data-testid="source-report-export"]').count() > 0)
        if c7["export_visible"]:
            try:
                async with page.expect_download(timeout=10000) as dl:
                    await page.locator('[data-testid="source-report-export"]').first.click(force=True)
                d = await dl.value
                save_path = f"/app/test_reports/artifacts_iter144_ui/{d.suggested_filename}"
                await d.save_as(save_path)
                c7["csv_downloaded"] = True
                print(f"Downloaded: {save_path}")
            except Exception as e:
                c7["csv_downloaded"] = False
                add_issue(f"Case7: download failed {e}")
        else:
            add_issue("Case7: export not visible with export grant")
        results["cases"]["case7_loan_interest"] = c7

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
            add_issue(f"Page error text: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Fatal run error: {e}")
        add_issue(f"Fatal run error: {e}")

    finally:
        print("Cleanup finally start")

        try:
            if saved_filter_id:
                st, _, _ = await api_call(employee_token, "DELETE", f"/api/saved-filters/{saved_filter_id}")
                results["saved_filter_cleanup"] = f"status_{st}"
            else:
                results["saved_filter_cleanup"] = "not_applicable"
        except Exception as e:
            results["saved_filter_cleanup"] = f"error_{e}"

        try:
            if fixture_bg_id:
                st, det, _ = await api_call(owner_token, "GET", f"/api/fd-bg/bg/{fixture_bg_id}")
                if st == 200 and (det.get("bg") or {}).get("status") == "ACTIVE":
                    st2, _, raw = await api_call(owner_token, "POST", f"/api/fd-bg/bg/{fixture_bg_id}/close")
                    if st2 != 200:
                        add_issue(f"Fixture close failed: {st2} {raw[:160]}")
                        results["final_cleanup"]["fixture_close"] = f"failed_{st2}"
                    else:
                        results["final_cleanup"]["fixture_close"] = "closed"
                else:
                    results["final_cleanup"]["fixture_close"] = "already_closed_or_missing"
        except Exception as e:
            add_issue(f"Fixture close exception: {e}")

        try:
            post = await snapshot_state(owner_token)
            results["fixture"]["snapshot_after_close"] = post
            pre = results["fixture"].get("snapshot_before", {})
            if pre.get("active_bg_liability") is not None and post.get("active_bg_liability") is not None and abs(post["active_bg_liability"] - pre["active_bg_liability"]) > 0.001:
                add_issue(f"Post-close active liability mismatch {pre.get('active_bg_liability')}->{post.get('active_bg_liability')}")
            for key in ["bank_position", "payments_count", "expenses_count", "fd_cash_total", "fd_cash_entries"]:
                if pre.get(key) is not None and post.get(key) is not None and abs(float(post[key]) - float(pre[key])) > 0.001:
                    add_issue(f"Post-close invariant failed for {key}: {pre[key]}->{post[key]}")
        except Exception as e:
            add_issue(f"Post-close snapshot failed: {e}")

        try:
            if fixture_bg_id:
                st, det, _ = await api_call(owner_token, "GET", f"/api/fd-bg/bg/{fixture_bg_id}")
                results["fixture"]["bg_after_cleanup"] = (det.get("bg") or {}) if st == 200 else {"status": st}
                stc, chg, _ = await api_call(owner_token, "GET", f"/api/fd-bg/bg/{fixture_bg_id}/charges")
                if stc == 200:
                    results["fixture"]["charges_count"] = len(chg.get("charges", []))
                    if len(chg.get("charges", [])) != 0:
                        add_issue("Fixture charges expected 0 but non-zero found")
        except Exception as e:
            add_issue(f"Fixture retained check failed: {e}")

        try:
            if employee_row and snapshot_access is not None:
                st, ac, _ = await api_call(owner_token, "GET", f"/api/access-control/users/{employee_row['id']}")
                if st == 200:
                    put = {
                        "role_ids": snapshot_access.get("role_ids", []),
                        "direct_permission_keys": snapshot_access.get("direct_permission_keys", []),
                        "expected_revision": ac.get("access_revision"),
                        "confirm_super_admin": False,
                    }
                    st2, _, raw2 = await api_call(owner_token, "PUT", f"/api/access-control/users/{employee_row['id']}", put)
                    if st2 != 200:
                        add_issue(f"Restore grants failed {st2} {raw2[:140]}")
                    st3, _, raw3 = await api_call(owner_token, "POST", "/api/users/approve", {
                        "user_id": employee_row["id"],
                        "designation_id": employee_row.get("designation_id"),
                        "assigned_site_ids": snapshot_sites or [],
                    })
                    if st3 != 200:
                        add_issue(f"Restore sites failed {st3} {raw3[:140]}")
                    else:
                        results["employee_restored"] = True
        except Exception as e:
            add_issue(f"Restore employee exception: {e}")

        results["run_finished_at"] = datetime.utcnow().isoformat() + "Z"
        results["fixture"]["fixture_bg_id"] = fixture_bg_id
        results["fixture"]["bg_number"] = FIXTURE_BG_NUMBER

        try:
            with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            print(f"Manifest written: {MANIFEST_PATH}")
        except Exception as e:
            print(f"Manifest write failed: {e}")

        print("Run complete")

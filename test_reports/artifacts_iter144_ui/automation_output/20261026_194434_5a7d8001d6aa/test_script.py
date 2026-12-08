async def run_test(page, output_dir, page_url):
    import os
    import json
    import asyncio
    from datetime import datetime
    from dotenv import dotenv_values
    import pymongo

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
    owner_user = None
    employee_user = None
    owner_company_id = None
    employee_row = None
    snapshot_access = None
    snapshot_sites = None
    fixture_bg_id = None
    fixture_created = False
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
            raise Exception(f"{label} login failed: {status} {raw[:300]}")
        token = data.get("token")
        user = data.get("user", {})
        if not token:
            raise Exception(f"{label} login missing token")
        print(f"{label} login success")
        return token, user, data.get("company", {})


    async def set_employee_access(keys, site_ids, note):
        global employee_row
        print(f"Applying grants for {note}: {keys}, sites={site_ids}")
        st, users_payload, _ = await api_call(owner_token, "GET", "/api/users")
        if st != 200:
            raise Exception(f"GET /api/users failed {st}")
        users = users_payload.get("users", [])
        employee_row = next((u for u in users if str(u.get("phone")) == EMP_PHONE), None)
        if not employee_row:
            raise Exception("Employee not found")
        if employee_row.get("id") != EMP_ID_EXPECTED:
            add_issue(f"Employee ID mismatch. expected={EMP_ID_EXPECTED} got={employee_row.get('id')}")

        emp_id = employee_row["id"]
        st, access_payload, _ = await api_call(owner_token, "GET", f"/api/access-control/users/{emp_id}")
        if st != 200:
            raise Exception(f"GET access-control failed {st}")
        put_payload = {
            "role_ids": access_payload.get("role_ids", []),
            "direct_permission_keys": sorted(list(set(keys))),
            "expected_revision": access_payload.get("access_revision"),
            "confirm_super_admin": False,
        }
        st, save_payload, raw = await api_call(owner_token, "PUT", f"/api/access-control/users/{emp_id}", put_payload)
        if st != 200:
            raise Exception(f"PUT access-control failed {st} {raw[:300]}")

        approve_payload = {
            "user_id": emp_id,
            "designation_id": employee_row.get("designation_id"),
            "assigned_site_ids": site_ids,
        }
        st, _, raw = await api_call(owner_token, "POST", "/api/users/approve", approve_payload)
        if st != 200:
            raise Exception(f"POST /api/users/approve failed {st} {raw[:300]}")


    async def switch_to_token(token):
        await page.goto(f"{BASE}/login")
        await page.wait_for_timeout(200)
        await page.evaluate("(t) => { localStorage.setItem('token', t); }", token)
        await page.goto(f"{BASE}/dashboard")
        await page.wait_for_timeout(600)


    async def open_bg_detail(bg_id, bg_number):
        # strategy 1: by history testid sibling eye button
        try:
            history = page.locator(f'[data-testid="bg-history-{bg_id}"]').first
            if await history.count() > 0:
                eye_btn = history.locator('xpath=following-sibling::button').first
                await eye_btn.click(force=True)
                await page.wait_for_timeout(500)
                if await page.locator('[data-testid="bg-detail-modal"]').count() > 0:
                    return True
        except Exception as e:
            print(f"open_bg_detail strategy1 failed: {e}")

        # strategy 2: desktop row by text, second button likely eye
        try:
            row = page.locator('tr', has_text=bg_number).first
            if await row.count() > 0:
                btns = row.locator('button')
                if await btns.count() >= 2:
                    await btns.nth(1).click(force=True)
                    await page.wait_for_timeout(500)
                    if await page.locator('[data-testid="bg-detail-modal"]').count() > 0:
                        return True
        except Exception as e:
            print(f"open_bg_detail strategy2 failed: {e}")

        # strategy 3: mobile card by text
        try:
            card = page.locator('[data-testid^="bg-card-"]', has_text=bg_number).first
            if await card.count() > 0:
                btns = card.locator('button')
                if await btns.count() >= 2:
                    await btns.nth(1).click(force=True)
                    await page.wait_for_timeout(500)
                    if await page.locator('[data-testid="bg-detail-modal"]').count() > 0:
                        return True
        except Exception as e:
            print(f"open_bg_detail strategy3 failed: {e}")

        return False


    def db_snapshot(company_id):
        env = dotenv_values('/app/backend/.env')
        client = pymongo.MongoClient(env['MONGO_URL'])
        db = client[env['DB_NAME']]

        bank = db.bank_accounts.find_one({"company_id": company_id, "id": FIXTURE_BANK_ID}, {"_id": 0}) or {}

        active_bg = list(db.bg_master.aggregate([
            {"$match": {"company_id": company_id, "status": "ACTIVE"}},
            {"$group": {"_id": None, "total": {"$sum": "$bg_amount"}, "count": {"$sum": 1}}}
        ]))

        pay = list(db.payments.aggregate([
            {"$match": {"company_id": company_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))

        exp = list(db.expenses.aggregate([
            {"$match": {"company_id": company_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))

        fd_cash_docs = list(db.fd_cash_movements.find({"company_id": company_id}, {"_id": 0, "amount": 1, "cash_amount": 1, "received_amount": 1}))
        fd_cash_total = 0.0
        for d in fd_cash_docs:
            fd_cash_total += float(d.get("amount") or d.get("cash_amount") or d.get("received_amount") or 0)

        bg_expense = list(db.bg_expenses.aggregate([
            {"$match": {"company_id": company_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))

        snap = {
            "bank_position": float(bank.get("opening_balance", 0)),
            "active_bg_liability": float(active_bg[0]["total"]) if active_bg else 0.0,
            "active_bg_count": int(active_bg[0]["count"]) if active_bg else 0,
            "payments_total": float(pay[0]["total"]) if pay else 0.0,
            "payments_count": int(pay[0]["count"]) if pay else 0,
            "expenses_total": float(exp[0]["total"]) if exp else 0.0,
            "expenses_count": int(exp[0]["count"]) if exp else 0,
            "fd_cash_total": float(fd_cash_total),
            "fd_cash_count": len(fd_cash_docs),
            "bg_expenses_total": float(bg_expense[0]["total"]) if bg_expense else 0.0,
            "bg_expenses_count": int(bg_expense[0]["count"]) if bg_expense else 0,
        }
        client.close()
        return snap


    try:
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

        # 1) One owner login
        owner_token, owner_user, owner_company = await login_once(OWNER_CODE, OWNER_PHONE, "owner")
        owner_company_id = owner_company.get("id")
        if not owner_company_id:
            st, me_payload, _ = await api_call(owner_token, "GET", "/api/auth/me")
            owner_company_id = (me_payload.get("company") or {}).get("id")
        print(f"Owner company id: {owner_company_id}")

        # strict wait before second login
        await page.wait_for_timeout(9300)

        # 2) One employee login
        employee_token, employee_user, _ = await login_once(OWNER_CODE, EMP_PHONE, "employee")

        # Snapshot employee restore baseline
        st, users_payload, _ = await api_call(owner_token, "GET", "/api/users")
        users = users_payload.get("users", []) if st == 200 else []
        employee_row = next((u for u in users if str(u.get("phone")) == EMP_PHONE), None)
        if not employee_row:
            raise Exception("RBAC126 employee not found for snapshot")

        st, access_payload, _ = await api_call(owner_token, "GET", f"/api/access-control/users/{employee_row['id']}")
        if st != 200:
            raise Exception("Could not snapshot employee access")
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

        # Fixture discover/create
        st, bgs_payload, _ = await api_call(owner_token, "GET", "/api/fd-bg/bg")
        if st != 200:
            raise Exception("Owner could not list BGs")
        all_bgs = bgs_payload.get("bgs", [])
        exact_bgs = [b for b in all_bgs if b.get("bg_number") == FIXTURE_BG_NUMBER]
        active_exact = [b for b in exact_bgs if b.get("status") == "ACTIVE"]

        pre = db_snapshot(owner_company_id)
        results["fixture"]["snapshot_before"] = pre

        if active_exact:
            fixture_bg_id = active_exact[0]["id"]
            results["fixture"]["created_in_this_run"] = False
            add_issue("Fixture number already ACTIVE; reusing existing active fixture")
        else:
            if exact_bgs:
                # duplicate closed exists; create may fail by uniqueness
                add_issue("Closed fixture with same number already exists; attempting create as instructed may fail")
            payload = {
                "site_id": FIXTURE_SITE_ID,
                "bg_number": FIXTURE_BG_NUMBER,
                "bank_account_id": FIXTURE_BANK_ID,
                "beneficiary_name": "PHAUD144 Beneficiary",
                "bg_amount": 100,
                "issue_date": "2029-05-01",
                "expiry_date": "2029-06-01",
                "linked_fd_id": None,
                "notes": "PHAUD144 deterministic permission fixture",
            }
            st, create_payload, raw = await api_call(owner_token, "POST", "/api/fd-bg/bg", payload)
            if st != 200:
                add_issue(f"Fixture create failed: {st} {raw[:240]}")
            else:
                fixture_created = True
                fixture_bg_id = (create_payload.get("bg") or {}).get("id")
                results["fixture"]["created_in_this_run"] = True

        if not fixture_bg_id:
            raise Exception("No active fixture BG id available; cannot run BG UI matrix")

        mid = db_snapshot(owner_company_id)
        results["fixture"]["snapshot_after_create"] = mid

        # invariants after create
        if abs((mid["active_bg_liability"] - pre["active_bg_liability"]) - 100.0) > 0.0001:
            add_issue(f"Active BG liability delta expected +100, got {mid['active_bg_liability'] - pre['active_bg_liability']}")
        for k in ["bank_position", "payments_total", "payments_count", "expenses_total", "expenses_count", "fd_cash_total", "fd_cash_count"]:
            if abs(float(mid[k]) - float(pre[k])) > 0.0001:
                add_issue(f"Unexpected {k} change on BG create: before={pre[k]} after={mid[k]}")

        # Case 1: view + create, no masters.bank.view
        case1_keys = [
            "finance.fd_bg.view", "finance.fd_bg.create",
            "masters.site.view"
        ]
        await set_employee_access(case1_keys, [FIXTURE_SITE_ID], "case1")
        await switch_to_token(employee_token)
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{BASE}/bg")
        await page.wait_for_timeout(1300)

        case1 = {"bg_visible": False, "close_absent": None, "add_charge_visible": None, "charge_submit_visible": None}

        # Optional bank 403 should not discard BG list
        bg_row_text = await page.locator("body").inner_text()
        if FIXTURE_BG_NUMBER in bg_row_text:
            case1["bg_visible"] = True
        else:
            add_issue("Case1: fixture BG not visible on /bg without masters.bank.view")

        opened = await open_bg_detail(fixture_bg_id, FIXTURE_BG_NUMBER)
        if not opened:
            add_issue("Case1: could not open BG detail modal")
        else:
            case1["close_absent"] = (await page.locator('[data-testid="bg-close-btn"]').count() == 0)
            case1["add_charge_visible"] = (await page.locator('[data-testid="bg-add-charge-btn"]').count() > 0)
            if not case1["close_absent"]:
                add_issue("Case1: bg-close-btn should be absent for create-only grants")
            if not case1["add_charge_visible"]:
                add_issue("Case1: bg-add-charge-btn should be visible for create grants")
            if case1["add_charge_visible"]:
                await page.locator('[data-testid="bg-add-charge-btn"]').first.click(force=True)
                await page.wait_for_timeout(400)
                case1["charge_submit_visible"] = (await page.locator('[data-testid="submit-charge-btn"]').count() > 0)
                if not case1["charge_submit_visible"]:
                    add_issue("Case1: submit-charge-btn not visible in Add Charge modal")
                if await page.locator('[data-testid="charge-cancel-btn"]').count() > 0:
                    await page.locator('[data-testid="charge-cancel-btn"]').first.click(force=True)
                    await page.wait_for_timeout(250)
        results["cases"]["case1_bg_view_create_no_master_bank"] = case1

        # Case 2: view + edit, no create
        case2_keys = [
            "finance.fd_bg.view", "finance.fd_bg.edit",
            "masters.site.view"
        ]
        await set_employee_access(case2_keys, [FIXTURE_SITE_ID], "case2")
        await page.reload()
        await page.wait_for_timeout(1200)

        case2 = {"close_visible": None, "add_charge_absent": None, "row_add_charge_absent": None, "mobile_no_overflow": None}

        opened2 = await open_bg_detail(fixture_bg_id, FIXTURE_BG_NUMBER)
        if not opened2:
            add_issue("Case2: could not open BG detail modal")
        else:
            case2["close_visible"] = (await page.locator('[data-testid="bg-close-btn"]').count() > 0)
            case2["add_charge_absent"] = (await page.locator('[data-testid="bg-add-charge-btn"]').count() == 0)
            if not case2["close_visible"]:
                add_issue("Case2: bg-close-btn should be visible for edit grants")
            if not case2["add_charge_absent"]:
                add_issue("Case2: bg-add-charge-btn should be absent without create grant")

        case2["row_add_charge_absent"] = (await page.locator(f'[data-testid="add-charge-{fixture_bg_id}"]').count() == 0)
        if not case2["row_add_charge_absent"]:
            add_issue("Case2: row add-charge action should be absent without create grant")

        await page.screenshot(path='/app/test_reports/artifacts_iter144_ui/automation_output/20261026_194434_5a7d8001d6aa/bg_case2_desktop_1920x800.jpeg', type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(500)
        await page.goto(f"{BASE}/bg")
        await page.wait_for_timeout(1400)
        opened2m = await open_bg_detail(fixture_bg_id, FIXTURE_BG_NUMBER)
        if not opened2m:
            add_issue("Case2 mobile: could not open BG detail modal")
        overflow = await page.evaluate("""() => ({
            bodyScrollW: document.body.scrollWidth,
            docScrollW: document.documentElement.scrollWidth,
            winW: window.innerWidth
        })""")
        case2["mobile_no_overflow"] = overflow["docScrollW"] <= overflow["winW"] + 1
        if not case2["mobile_no_overflow"]:
            add_issue(f"Case2 mobile: overflow detected {overflow}")
        await page.screenshot(path='/app/test_reports/artifacts_iter144_ui/automation_output/20261026_194434_5a7d8001d6aa/bg_case2_mobile_390x844.jpeg', type="jpeg", quality=40, full_page=False)

        results["cases"]["case2_bg_view_edit_no_create"] = case2

        # back to desktop for remaining cases
        await page.set_viewport_size({"width": 1920, "height": 800})

        # Case 3: Wallet toggle gating
        case3 = {"toggle_absent_without_edit": None, "toggle_visible_with_edit": None}
        await set_employee_access(["finance.roznamcha.view", "finance.roznamcha.create", "masters.site.view"], [WALLET_SITE_ID], "case3-no-edit")
        await page.goto(f"{BASE}/roznamcha/wallets")
        await page.wait_for_timeout(1200)
        case3["toggle_absent_without_edit"] = (await page.locator(f'[data-testid="toggle-wallet-{WALLET_ID}"]').count() == 0)
        if not case3["toggle_absent_without_edit"]:
            add_issue("Case3: wallet toggle should be absent without edit grant")

        await set_employee_access(["finance.roznamcha.view", "finance.roznamcha.create", "finance.roznamcha.edit", "masters.site.view"], [WALLET_SITE_ID], "case3-with-edit")
        await page.reload()
        await page.wait_for_timeout(1200)
        case3["toggle_visible_with_edit"] = (await page.locator(f'[data-testid="toggle-wallet-{WALLET_ID}"]').count() > 0)
        if not case3["toggle_visible_with_edit"]:
            add_issue("Case3: wallet toggle should be visible with edit grant")
        results["cases"]["case3_wallet_toggle"] = case3

        # Case 4: Salary payroll nav + slips month filter
        case4 = {"payroll_hidden_view_only": None, "payroll_visible_with_create": None, "slips_month_usable": None}
        await set_employee_access(["finance.salary.view"], [FIXTURE_SITE_ID], "case4-view")
        await page.goto(f"{BASE}/salary")
        await page.wait_for_timeout(1300)
        case4["payroll_hidden_view_only"] = (await page.locator('[data-testid="salary-nav-payroll-run"]').count() == 0)
        if not case4["payroll_hidden_view_only"]:
            add_issue("Case4: payroll run nav should be hidden for view-only")

        await set_employee_access(["finance.salary.view", "finance.salary.create"], [FIXTURE_SITE_ID], "case4-create")
        await page.reload()
        await page.wait_for_timeout(1000)
        case4["payroll_visible_with_create"] = (await page.locator('[data-testid="salary-nav-payroll-run"]').count() > 0)
        if not case4["payroll_visible_with_create"]:
            add_issue("Case4: payroll run nav should be visible with create grant")

        await set_employee_access(["finance.salary.view"], [FIXTURE_SITE_ID], "case4-slips-view")
        await page.goto(f"{BASE}/salary/slips")
        await page.wait_for_timeout(1200)
        if await page.locator('[data-testid="filter-month"]').count() > 0:
            await page.locator('[data-testid="filter-month"]').fill('2027-01')
            await page.wait_for_timeout(300)
            val = await page.locator('[data-testid="filter-month"]').input_value()
            case4["slips_month_usable"] = (val == '2027-01')
        else:
            case4["slips_month_usable"] = False
        if not case4["slips_month_usable"]:
            add_issue("Case4: /salary/slips filter month not usable in view mode")
        results["cases"]["case4_salary"] = case4

        # Case 5: Saved filters create/delete gating on Bills
        case5 = {
            "save_absent_without_create": None,
            "save_visible_with_create": None,
            "delete_absent_without_delete": None,
            "delete_visible_with_delete": None,
            "filter_created": None,
            "filter_deleted": None,
        }

        await set_employee_access(["finance.bill.view", "operations.saved_filters.view", "masters.site.view"], [SAVED_FILTER_SITE_ID], "case5-no-create")
        await page.goto(f"{BASE}/bills")
        await page.wait_for_timeout(1500)
        if await page.locator('[data-testid="filter-checked"]').count() > 0:
            await page.locator('[data-testid="filter-checked"]').select_option('unchecked')
            await page.wait_for_timeout(250)
        case5["save_absent_without_create"] = (await page.locator('[data-testid="save-filter-btn"]').count() == 0)
        if not case5["save_absent_without_create"]:
            add_issue("Case5: save-filter-btn should be absent without create grant")

        await set_employee_access(["finance.bill.view", "operations.saved_filters.view", "operations.saved_filters.create", "masters.site.view"], [SAVED_FILTER_SITE_ID], "case5-create")
        await page.reload()
        await page.wait_for_timeout(1200)
        if await page.locator('[data-testid="filter-checked"]').count() > 0:
            await page.locator('[data-testid="filter-checked"]').select_option('unchecked')
            await page.wait_for_timeout(250)
        case5["save_visible_with_create"] = (await page.locator('[data-testid="save-filter-btn"]').count() > 0)
        if not case5["save_visible_with_create"]:
            add_issue("Case5: save-filter-btn should be visible with create grant")
        else:
            await page.locator('[data-testid="save-filter-btn"]').first.click(force=True)
            await page.wait_for_timeout(300)
            if await page.locator('[data-testid="filter-name-input"]').count() > 0:
                await page.locator('[data-testid="filter-name-input"]').fill(FILTER_NAME)
                await page.locator('[data-testid="filter-name-input"]').press('Enter')
                await page.wait_for_timeout(900)

        # resolve created filter id from API
        st, sf_payload, _ = await api_call(employee_token, "GET", "/api/saved-filters", params={"page": "bills"})
        if st == 200:
            myf = next((f for f in sf_payload.get("filters", []) if f.get("name") == FILTER_NAME), None)
            if myf:
                saved_filter_id = myf.get("id")
                case5["filter_created"] = True
            else:
                case5["filter_created"] = False
                add_issue("Case5: filter create via Enter not found in API list")
        else:
            case5["filter_created"] = False
            add_issue(f"Case5: could not list saved filters (status {st})")

        if saved_filter_id:
            # without delete grant: delete icon absent
            await page.reload()
            await page.wait_for_timeout(900)
            if await page.locator('[data-testid="load-filter-btn"]').count() > 0:
                await page.locator('[data-testid="load-filter-btn"]').first.click(force=True)
                await page.wait_for_timeout(300)
            case5["delete_absent_without_delete"] = (await page.locator(f'[data-testid="delete-filter-{saved_filter_id}"]').count() == 0)
            if not case5["delete_absent_without_delete"]:
                add_issue("Case5: delete icon should be absent without delete grant")

            await set_employee_access(["finance.bill.view", "operations.saved_filters.view", "operations.saved_filters.create", "operations.saved_filters.delete", "masters.site.view"], [SAVED_FILTER_SITE_ID], "case5-delete")
            await page.reload()
            await page.wait_for_timeout(1000)
            if await page.locator('[data-testid="load-filter-btn"]').count() > 0:
                await page.locator('[data-testid="load-filter-btn"]').first.click(force=True)
                await page.wait_for_timeout(300)
            case5["delete_visible_with_delete"] = (await page.locator(f'[data-testid="delete-filter-{saved_filter_id}"]').count() > 0)
            if not case5["delete_visible_with_delete"]:
                add_issue("Case5: delete icon should be visible with delete grant")
            else:
                await page.locator(f'[data-testid="delete-filter-{saved_filter_id}"]').first.click(force=True)
                await page.wait_for_timeout(800)
                st, sf_payload2, _ = await api_call(employee_token, "GET", "/api/saved-filters", params={"page": "bills"})
                still = any(f.get("id") == saved_filter_id for f in sf_payload2.get("filters", [])) if st == 200 else True
                case5["filter_deleted"] = (not still)
                if still:
                    add_issue("Case5: filter delete cleanup failed")
        else:
            case5["delete_absent_without_delete"] = None
            case5["delete_visible_with_delete"] = None
            case5["filter_deleted"] = None

        results["cases"]["case5_saved_filters"] = case5

        # Case 6: Budget view/edit control
        case6 = {"rows_loaded": None, "edit_controls_absent_view_only": None, "edit_controls_visible_with_edit": None}

        await set_employee_access(["operations.budget.view"], [FIXTURE_SITE_ID], "case6-view")
        await page.goto(f"{BASE}/budget")
        await page.wait_for_timeout(1800)

        row_count = await page.locator('[data-testid="budget-page"] table tbody tr').count()
        # subtract total row if present heuristic
        case6["rows_loaded"] = row_count > 1
        if not case6["rows_loaded"]:
            add_issue("Case6: budget rows not sufficient; cannot fully prove view-only behavior")

        edit_count_view = await page.locator('[data-testid="budget-page"] table tbody tr button:has(svg.lucide-edit3)').count()
        case6["edit_controls_absent_view_only"] = (edit_count_view == 0)
        if edit_count_view > 0:
            add_issue(f"Case6: view-only still shows {edit_count_view} inline edit controls")

        await set_employee_access(["operations.budget.view", "operations.budget.edit"], [FIXTURE_SITE_ID], "case6-edit")
        await page.reload()
        await page.wait_for_timeout(1500)
        edit_count_edit = await page.locator('[data-testid="budget-page"] table tbody tr button:has(svg.lucide-edit3)').count()
        case6["edit_controls_visible_with_edit"] = (edit_count_edit > 0)
        if not case6["edit_controls_visible_with_edit"]:
            add_issue("Case6: edit controls not visible even after budget.edit grant")

        results["cases"]["case6_budget"] = case6

        # Case 7: Loan interest report view/export
        case7 = {"apply_works": None, "contains_38_50": None, "export_absent_without_export": None, "export_visible_with_export": None, "csv_downloaded": None}

        await set_employee_access(["reports.loan_interest.view"], [FIXTURE_SITE_ID], "case7-view")
        await page.goto(f"{BASE}/reports/loan-interest")
        await page.wait_for_timeout(1200)
        await page.locator('[data-testid="source-report-from"]').fill('2029-01-01')
        await page.locator('[data-testid="source-report-to"]').fill('2029-03-31')
        await page.locator('[data-testid="source-report-apply"]').first.click(force=True)
        await page.wait_for_timeout(1800)

        case7["apply_works"] = (await page.locator('[data-testid="source-report-period_interest_cash"]').count() > 0)
        if case7["apply_works"]:
            txt = await page.locator('[data-testid="source-report-period_interest_cash"]').first.inner_text()
            case7["contains_38_50"] = ('38.50' in txt)
            if not case7["contains_38_50"]:
                add_issue(f"Case7: expected 38.50 in loan interest cash metric, got: {txt}")
        else:
            case7["contains_38_50"] = False
            add_issue("Case7: apply did not produce loan interest metric")

        case7["export_absent_without_export"] = (await page.locator('[data-testid="source-report-export"]').count() == 0)
        if not case7["export_absent_without_export"]:
            add_issue("Case7: export should be absent without reports.loan_interest.export")

        await set_employee_access(["reports.loan_interest.view", "reports.loan_interest.export"], [FIXTURE_SITE_ID], "case7-export")
        await page.reload()
        await page.wait_for_timeout(900)
        await page.locator('[data-testid="source-report-from"]').fill('2029-01-01')
        await page.locator('[data-testid="source-report-to"]').fill('2029-03-31')
        await page.locator('[data-testid="source-report-apply"]').first.click(force=True)
        await page.wait_for_timeout(1500)

        case7["export_visible_with_export"] = (await page.locator('[data-testid="source-report-export"]').count() > 0)
        if not case7["export_visible_with_export"]:
            add_issue("Case7: export button not visible with reports.loan_interest.export")
        else:
            try:
                async with page.expect_download(timeout=10000) as dl:
                    await page.locator('[data-testid="source-report-export"]').first.click(force=True)
                download = await dl.value
                save_path = f"/app/test_reports/artifacts_iter144_ui/{download.suggested_filename}"
                await download.save_as(save_path)
                case7["csv_downloaded"] = True
                print(f"Downloaded CSV: {save_path}")
            except Exception as e:
                case7["csv_downloaded"] = False
                add_issue(f"Case7: CSV download failed: {e}")

        results["cases"]["case7_loan_interest_report"] = case7

        # Error scan
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
            add_issue(f"Page error text observed: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Fatal run error: {str(e)}")
        add_issue(f"Fatal run error: {str(e)}")

    finally:
        # Cleanup block: close fixture + restore employee grants/sites + delete saved filter
        print("Starting finally cleanup...")

        try:
            if owner_token and saved_filter_id:
                # Try delete by employee token to avoid ownership mismatch
                st, _, _ = await api_call(employee_token, "DELETE", f"/api/saved-filters/{saved_filter_id}")
                results["saved_filter_cleanup"] = f"status_{st}"
            else:
                results["saved_filter_cleanup"] = "not_applicable"
        except Exception as e:
            results["saved_filter_cleanup"] = f"error: {e}"

        try:
            if owner_token and fixture_bg_id:
                st, bg_payload, _ = await api_call(owner_token, "GET", f"/api/fd-bg/bg/{fixture_bg_id}")
                if st == 200 and (bg_payload.get("bg") or {}).get("status") == "ACTIVE":
                    st2, close_payload, raw = await api_call(owner_token, "POST", f"/api/fd-bg/bg/{fixture_bg_id}/close")
                    if st2 != 200:
                        add_issue(f"Cleanup close fixture failed: {st2} {raw[:240]}")
                        results["final_cleanup"]["fixture_close"] = f"failed_{st2}"
                    else:
                        results["final_cleanup"]["fixture_close"] = "closed"
                else:
                    results["final_cleanup"]["fixture_close"] = "already_closed_or_missing"
        except Exception as e:
            add_issue(f"Cleanup close fixture exception: {e}")
            results["final_cleanup"]["fixture_close"] = f"exception_{e}"

        # Snapshot after close and invariants
        try:
            if owner_company_id:
                post = db_snapshot(owner_company_id)
                results["fixture"]["snapshot_after_close"] = post
                if "snapshot_before" in results["fixture"]:
                    pre = results["fixture"]["snapshot_before"]
                    if abs(post["active_bg_liability"] - pre["active_bg_liability"]) > 0.0001:
                        add_issue(f"Post-close active BG liability mismatch: before={pre['active_bg_liability']} after={post['active_bg_liability']}")
                    for k in ["bank_position", "payments_total", "payments_count", "expenses_total", "expenses_count", "fd_cash_total", "fd_cash_count", "bg_expenses_total", "bg_expenses_count"]:
                        if abs(float(post[k]) - float(pre[k])) > 0.0001:
                            add_issue(f"Post-close invariant failed for {k}: before={pre[k]} after={post[k]}")
        except Exception as e:
            add_issue(f"Could not capture post-close DB snapshot: {e}")

        # Audit/source retained checks
        try:
            if owner_company_id and fixture_bg_id:
                env = dotenv_values('/app/backend/.env')
                client = pymongo.MongoClient(env['MONGO_URL'])
                db = client[env['DB_NAME']]
                bg_doc = db.bg_master.find_one({"company_id": owner_company_id, "id": fixture_bg_id}, {"_id": 0, "id": 1, "status": 1, "bg_number": 1, "closed_at": 1})
                audit_count = db.audit_logs.count_documents({"company_id": owner_company_id, "entity_id": fixture_bg_id, "module": "bg"})
                results["fixture"]["bg_record_after_cleanup"] = bg_doc
                results["fixture"]["bg_audit_count"] = int(audit_count)
                if not bg_doc:
                    add_issue("Fixture BG source record missing after cleanup")
                elif bg_doc.get("status") != "CLOSED":
                    add_issue(f"Fixture BG not CLOSED after cleanup: {bg_doc}")
                if audit_count < 2:
                    add_issue(f"Expected bg create+close audit entries; found {audit_count}")
                client.close()
        except Exception as e:
            add_issue(f"Audit/source retained verification failed: {e}")

        try:
            if owner_token and employee_row and snapshot_access is not None and snapshot_sites is not None:
                st, access_payload, _ = await api_call(owner_token, "GET", f"/api/access-control/users/{employee_row['id']}")
                if st == 200:
                    put_payload = {
                        "role_ids": snapshot_access.get("role_ids", []),
                        "direct_permission_keys": snapshot_access.get("direct_permission_keys", []),
                        "expected_revision": access_payload.get("access_revision"),
                        "confirm_super_admin": False,
                    }
                    st2, _, raw = await api_call(owner_token, "PUT", f"/api/access-control/users/{employee_row['id']}", put_payload)
                    if st2 != 200:
                        add_issue(f"Restore grants failed: {st2} {raw[:240]}")
                    st3, _, raw3 = await api_call(owner_token, "POST", "/api/users/approve", {
                        "user_id": employee_row["id"],
                        "designation_id": employee_row.get("designation_id"),
                        "assigned_site_ids": snapshot_sites,
                    })
                    if st3 != 200:
                        add_issue(f"Restore sites failed: {st3} {raw3[:240]}")
                    else:
                        results["employee_restored"] = True
        except Exception as e:
            add_issue(f"Restore employee state exception: {e}")

        results["run_finished_at"] = datetime.utcnow().isoformat() + "Z"
        results["fixture"]["fixture_bg_id"] = fixture_bg_id
        results["fixture"]["bg_number"] = FIXTURE_BG_NUMBER

        try:
            with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)
            print(f"Manifest written: {MANIFEST_PATH}")
        except Exception as e:
            print(f"Failed writing manifest: {e}")

        print("Run complete")

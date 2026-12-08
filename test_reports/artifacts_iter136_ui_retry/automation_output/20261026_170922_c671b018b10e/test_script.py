async def run_test(page, output_dir, page_url):
    OWNER_CODE = "XX0000"
    OWNER_PHONE = "1"
    EMP_CODE = "XX0000"
    EMP_PHONE = "9000000126"
    BASE_URL = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

    async def login(code, phone):
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', code)
        await page.fill('[data-testid="login-phone"]', phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_function("() => !location.pathname.includes('/login')", timeout=15000)
        await page.wait_for_timeout(800)

    async def reset_to_login():
        await page.evaluate("""() => { localStorage.clear(); sessionStorage.clear(); }""")
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
        await page.wait_for_timeout(400)

    async def get_json(resp):
        try:
            return await resp.json()
        except Exception:
            return {"raw": await resp.text()}

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        page.on("console", lambda msg: print(f"CONSOLE: {msg.type} {msg.text}"))

        print("Step A1: Owner login")
        await login(OWNER_CODE, OWNER_PHONE)
        owner_token = await page.evaluate("() => localStorage.getItem('token')")
        headers = {"Authorization": f"Bearer {owner_token}", "Content-Type": "application/json"}

        users = await page.request.get(f"{BASE_URL}/api/access-control/users?search=RBAC126", headers=headers)
        users_body = await get_json(users)
        assert users.status == 200, users_body
        employee = next((u for u in users_body.get("users", []) if u.get("phone") == EMP_PHONE), None)
        assert employee, users_body
        emp_id = employee["id"]

        async def set_direct(keys):
            current = await page.request.get(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers)
            body = await get_json(current)
            assert current.status == 200, body
            payload = {
                "role_ids": body.get("role_ids", []),
                "direct_permission_keys": sorted(set(keys)),
                "expected_revision": body.get("access_revision"),
                "confirm_super_admin": False,
            }
            save = await page.request.put(f"{BASE_URL}/api/access-control/users/{emp_id}", headers=headers, data=payload)
            save_body = await get_json(save)
            assert save.status == 200, save_body

        print("Step A2: Grant view-only")
        await set_direct(["reports.loan_interest.view"])

        print("Step B1: Employee view-only UI")
        await reset_to_login()
        await login(EMP_CODE, EMP_PHONE)
        await page.goto(f"{BASE_URL}/reports/loan-interest", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="source-report-apply"]', timeout=10000)
        before_export = await page.locator('[data-testid="source-report-export"]').count()
        assert before_export == 0, f"expected no export button, found {before_export}"
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_timeout(1500)
        after_export = await page.locator('[data-testid="source-report-export"]').count()
        assert after_export == 0, f"expected no export button after apply, found {after_export}"
        print("Step B1 PASS")

        print("Step B2: Mobile resize sidebar regression probe")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_timeout(600)
        close_visible_when_closed = await page.locator('[data-testid="mobile-menu-close-button"]').is_visible()
        company_visible = await page.locator('[data-testid="mobile-company-name"]').is_visible()
        company_text = await page.locator('[data-testid="mobile-company-name"]').text_content()
        print(f"Mobile state after resize: close_visible_when_closed={close_visible_when_closed}, company_visible={company_visible}, company_text={company_text}")

        await page.screenshot(path="/app/test_reports/artifacts_iter136_ui_retry/automation_output/20261026_170922_c671b018b10e/mobile_resize_probe_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(400)
        await page.click('[data-testid="mobile-menu-close-button"]', force=True)
        await page.wait_for_timeout(500)
        close_visible_after_close = await page.locator('[data-testid="mobile-menu-close-button"]').is_visible()
        print(f"Mobile state after open-close: close_visible_after_close={close_visible_after_close}")

        print("Step C1: Grant export + verify button")
        await reset_to_login()
        await login(OWNER_CODE, OWNER_PHONE)
        owner_token2 = await page.evaluate("() => localStorage.getItem('token')")
        headers = {"Authorization": f"Bearer {owner_token2}", "Content-Type": "application/json"}
        await set_direct(["reports.loan_interest.view", "reports.loan_interest.export"])

        await reset_to_login()
        await login(EMP_CODE, EMP_PHONE)
        await page.goto(f"{BASE_URL}/reports/loan-interest", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="source-report-apply"]', timeout=10000)
        await page.click('[data-testid="source-report-apply"]', force=True)
        await page.wait_for_timeout(1500)
        export_count = await page.locator('[data-testid="source-report-export"]').count()
        print(f"Export count after grant: {export_count}")
        assert export_count > 0, "Export button did not appear after export grant"

        print("Step C2: Restore zero direct grants")
        await reset_to_login()
        await login(OWNER_CODE, OWNER_PHONE)
        owner_token3 = await page.evaluate("() => localStorage.getItem('token')")
        headers = {"Authorization": f"Bearer {owner_token3}", "Content-Type": "application/json"}
        await set_direct([])
        print("Step C2 PASS")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"FAIL: UI retry flow failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    import re, time

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        # Helpers
        def spaced_lower(code: str) -> str:
            return f"  {code[:2].lower()} {code[2:]}  "

        now = str(int(time.time()))
        owner_phone = f"97{now[-8:]}"
        employee_phone = f"98{now[-8:]}"
        owner_name = "TEST LIVE OWNER 106"
        employee_name = "TEST LIVE EMP 106"
        company_name = "ZZ Live Auth Iter 106"
        owner_digits = now[-4:]

        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        print("Step 2: Login form loaded")

        # Login normalization check (without submit)
        login_code_input = page.locator('[data-testid="login-company-code"]')
        await login_code_input.fill('  xx1234  ')
        login_code_value = await login_code_input.input_value()
        login_maxlength = await login_code_input.get_attribute('maxlength')
        print(f"Step 3: Login code normalized value={login_code_value}, maxlength={login_maxlength}")
        if login_code_value != 'XX1234':
            raise Exception(f"Login normalization failed, got {login_code_value}")

        # Join Team normalization check (without submit)
        await page.click('[data-testid="login-join-team"]', force=True)
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=15000)
        emp_code_input = page.locator('[data-testid="employee-signup-company-code"]')
        await emp_code_input.fill('  xx1234  ')
        emp_code_value = await emp_code_input.input_value()
        emp_maxlength = await emp_code_input.get_attribute('maxlength')
        print(f"Step 4: Join Team code normalized value={emp_code_value}, maxlength={emp_maxlength}")
        if emp_code_value != 'XX1234':
            raise Exception(f"Join Team normalization failed, got {emp_code_value}")

        # Back to login and start company signup
        await page.goto('https://sitepe.app/login', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="login-create-company"]', timeout=15000)
        await page.click('[data-testid="login-create-company"]', force=True)
        await page.wait_for_selector('[data-testid="company-signup-form"]', timeout=15000)
        print("Step 5: Company signup page opened")

        await page.fill('[data-testid="company-signup-company-name"]', company_name)
        await page.fill('[data-testid="company-signup-owner-name"]', owner_name)
        await page.fill('[data-testid="company-signup-phone"]', owner_phone)
        await page.fill('[data-testid="company-signup-digits"]', owner_digits)
        await page.click('[data-testid="company-signup-submit"]', force=True)

        await page.wait_for_selector('[data-testid="signup-success"]', timeout=30000)
        created_code = (await page.locator('[data-testid="created-company-code"]').text_content()).strip()
        print(f"Step 6: Company signup success, code={created_code}, owner_phone={owner_phone}")
        if not re.fullmatch(r'[A-Z]{2}\d{4}', created_code):
            raise Exception(f"Invalid created company code format: {created_code}")

        # Ensure code remains visible until explicit continue
        await page.wait_for_timeout(1500)
        still_visible = await page.locator('[data-testid="created-company-code"]').is_visible()
        if not still_visible:
            raise Exception('Company code disappeared before Continue')
        print('Step 7: Company code remained visible before Continue')

        # Continue to dashboard
        await page.click('[data-testid="company-signup-continue"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print('Step 8: Continued to dashboard')

        owner_token = await page.evaluate("""() => localStorage.getItem('token')""")
        if not owner_token:
            raise Exception('Owner token not found in localStorage after continue')

        # Validate /auth/me owner tenant
        me_res = await page.request.get('https://sitepe.app/api/auth/me', headers={"Authorization": f"Bearer {owner_token}"})
        print(f"Step 9: Owner /auth/me status={me_res.status}")
        if me_res.status != 200:
            raise Exception(f"Owner /auth/me failed: {me_res.status}")
        me_json = await me_res.json()
        if not me_json.get('user', {}).get('is_owner'):
            raise Exception('Owner /auth/me did not return is_owner=true')
        me_code = (me_json.get('company') or {}).get('code')
        if me_code != created_code:
            raise Exception(f"Owner tenant mismatch: expected {created_code}, got {me_code}")

        # Navigate to users page then logout
        await page.click('[data-testid="nav-settings/users"]', force=True)
        await page.wait_for_selector('[data-testid="users-page"]', timeout=20000)
        print('Step 10: Navigated to users page')

        # Desktop overflow check while authenticated
        desktop_overflow = await page.evaluate("""() => ({
          scroll_width: document.documentElement.scrollWidth,
          inner_width: window.innerWidth,
          has_overflow: document.documentElement.scrollWidth > window.innerWidth
        })""")
        print(f"Step 11: Desktop overflow check={desktop_overflow}")

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)
        print('Step 12: Logout successful')

        # Owner login using spaced/lowercase code + Enter key
        await page.fill('[data-testid="login-company-code"]', spaced_lower(created_code))
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.press('[data-testid="login-phone"]', 'Enter')
        await page.wait_for_url('**/dashboard**', timeout=25000)
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print('Step 13: Owner relogin + refresh retained session')

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)

        # Employee signup with spaced/lowercase code
        await page.click('[data-testid="login-join-team"]', force=True)
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=15000)
        await page.fill('[data-testid="employee-signup-company-code"]', spaced_lower(created_code))
        normalized_signup_value = await page.locator('[data-testid="employee-signup-company-code"]').input_value()
        print(f"Step 14: Employee signup normalized code={normalized_signup_value}")
        if normalized_signup_value != created_code:
            raise Exception(f"Employee signup code normalization failed. expected {created_code}, got {normalized_signup_value}")

        await page.fill('[data-testid="employee-signup-name"]', employee_name)
        await page.fill('[data-testid="employee-signup-phone"]', employee_phone)
        await page.click('[data-testid="employee-signup-submit"]', force=True)
        await page.wait_for_selector('[data-testid="signup-success"]', timeout=30000)
        print(f"Step 15: Employee pending signup success, phone={employee_phone}")

        await page.click('[data-testid="employee-signup-back-to-login"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)

        # Pending login should fail with 403/pending message
        await page.fill('[data-testid="login-company-code"]', created_code)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        pending_error = await page.locator('[data-testid="login-error"]').text_content()
        print(f"Step 16: Pending login error text={pending_error}")
        if not pending_error or 'pending approval' not in pending_error.lower():
            raise Exception('Pending employee login did not show expected pending-approval error')

        # Owner login again to approve employee
        await page.fill('[data-testid="login-company-code"]', created_code)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)

        owner_token_2 = await page.evaluate("""() => localStorage.getItem('token')""")
        if not owner_token_2:
            raise Exception('Owner token missing before approval API calls')

        pending_res = await page.request.get('https://sitepe.app/api/users/pending', headers={"Authorization": f"Bearer {owner_token_2}"})
        print(f"Step 17: /users/pending status={pending_res.status}")
        if pending_res.status != 200:
            raise Exception(f"Pending users API failed: {pending_res.status}")
        pending_json = await pending_res.json()
        pending_users = pending_json.get('users', [])
        target_user = None
        for u in pending_users:
            if str(u.get('phone')) == str(employee_phone):
                target_user = u
                break
        if not target_user:
            raise Exception('New employee not found in pending users')

        desig_res = await page.request.get('https://sitepe.app/api/designations', headers={"Authorization": f"Bearer {owner_token_2}"})
        print(f"Step 18: /designations status={desig_res.status}")
        if desig_res.status != 200:
            raise Exception(f"Designations API failed: {desig_res.status}")
        desigs = (await desig_res.json()).get('designations', [])

        chosen = None
        for d in desigs:
            name = (d.get('name') or '').lower()
            if not d.get('is_admin', False) and 'super admin' not in name:
                chosen = d
                break
        if not chosen:
            raise Exception('No non-admin designation available for approval')

        approve_payload = {
            "user_id": target_user['id'],
            "designation_id": chosen['id'],
            "assigned_site_ids": []
        }
        approve_res = await page.request.post('https://sitepe.app/api/users/approve', headers={"Authorization": f"Bearer {owner_token_2}"}, data=approve_payload)
        print(f"Step 19: /users/approve status={approve_res.status}, designation={chosen.get('name')}")
        if approve_res.status != 200:
            body_txt = await approve_res.text()
            raise Exception(f"Approve user failed: {approve_res.status} body={body_txt}")

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)

        # Employee login after approval
        await page.fill('[data-testid="login-company-code"]', created_code)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)

        emp_token = await page.evaluate("""() => localStorage.getItem('token')""")
        if not emp_token:
            raise Exception('Employee token missing after approved login')

        emp_me_res = await page.request.get('https://sitepe.app/api/auth/me', headers={"Authorization": f"Bearer {emp_token}"})
        print(f"Step 20: Employee /auth/me status={emp_me_res.status}")
        if emp_me_res.status != 200:
            raise Exception(f"Employee /auth/me failed: {emp_me_res.status}")
        emp_me = await emp_me_res.json()
        if emp_me.get('company', {}).get('code') != created_code:
            raise Exception('Employee tenant mismatch in /auth/me')
        if emp_me.get('user', {}).get('is_owner'):
            raise Exception('Employee incorrectly marked as owner')

        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print('Step 21: Employee refresh retained authenticated state')

        await page.screenshot(path='/app/test_reports/artifacts_iter106/desktop_live/automation_output/20261025_184036_3722dc88913c/live_auth_desktop_success.jpeg', type="jpeg", quality=40, full_page=False)

        print(f"LIVE_CREATED_COMPANY_CODE={created_code}")
        print(f"LIVE_CREATED_OWNER_PHONE={owner_phone}")
        print(f"LIVE_CREATED_EMPLOYEE_PHONE={employee_phone}")
        print(f"LIVE_EMPLOYEE_DESIGNATION={emp_me.get('user', {}).get('designation')}")

        # Get error messages using specific selectors
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

    except Exception as e:
        print(f"Test failed: {str(e)}")

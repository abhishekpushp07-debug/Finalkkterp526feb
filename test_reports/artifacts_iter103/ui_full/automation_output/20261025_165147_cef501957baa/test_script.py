async def run_test(page, output_dir, page_url):
    import time, re

    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    try:
        suffix = str(int(time.time()))[-4:]
        owner_phone = f"93456{suffix}01"
        employee_phone = f"93456{suffix}02"
        company_name = f"TestEdge {suffix}"
        owner_name = f"Owner {suffix}"
        owner_digits = suffix

        # Desktop company signup
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Desktop viewport set")
        await page.wait_for_selector('[data-testid="company-signup-form"]', timeout=20000)

        await page.fill('[data-testid="company-signup-company-name"]', company_name)
        await page.fill('[data-testid="company-signup-owner-name"]', owner_name)
        await page.fill('[data-testid="company-signup-phone"]', owner_phone)
        await page.fill('[data-testid="company-signup-digits"]', owner_digits)
        print("Filled company signup form")

        await page.focus('[data-testid="company-signup-digits"]')
        await page.keyboard.press('Enter')
        print("Submitted company signup with Enter")

        await page.wait_for_selector('[data-testid="signup-success"]', timeout=25000)
        code_text = (await page.text_content('[data-testid="created-company-code"]') or '').strip()
        print(f"Created company code: {code_text}")

        if re.match(r'^[A-Z]{2}\d{4}$', code_text):
            print("Company code format is valid 6-char")
        else:
            print("Company code format INVALID")

        await page.click('[data-testid="company-signup-copy-code"]', force=True)
        print("Copy control clicked")
        await page.screenshot(path='/app/test_reports/artifacts_iter103/ui_full/automation_output/20261025_165147_cef501957baa/company_success_desktop.jpeg', type="jpeg", quality=40, full_page=False)

        await page.click('[data-testid="company-signup-continue"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("Continue signed in and reached dashboard")

        # auth/me tenant check
        me_data = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const res = await fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } });
          const body = await res.json();
          return { status: res.status, body };
        }""")
        print(f"/auth/me status: {me_data['status']}")
        print(f"/auth/me company code: {me_data['body']?.company?.code}")

        # Bills and dashboard navigation
        await page.click('[data-testid="nav-bills"]', force=True)
        await page.wait_for_url('**/bills**', timeout=20000)
        await page.wait_for_timeout(800)
        await page.click('[data-testid="nav-dashboard"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print("Bills/dashboard navigation works without logout")

        # Logout and re-login with same creds
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=15000)
        print("Logged out")

        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.focus('[data-testid="login-phone"]')
        await page.keyboard.press('Enter')
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print("Owner re-login with same code+phone works via Enter")

        # Refresh token endpoint check from UI session
        refresh_data = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const res = await fetch('/api/auth/refresh', { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
          const body = await res.json();
          return { status: res.status, body };
        }""")
        print(f"/auth/refresh status: {refresh_data['status']}")

        # Mobile employee signup checks
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/signup/employee', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=20000)
        print("Opened employee signup on mobile")

        await page.fill('[data-testid="employee-signup-company-code"]', f"  {code_text.lower()}  ")
        normalized_code = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"Normalized employee code input: {normalized_code}")

        await page.fill('[data-testid="employee-signup-name"]', f"Emp {suffix}")
        await page.fill('[data-testid="employee-signup-phone"]', employee_phone)
        await page.click('[data-testid="employee-signup-submit"]', force=True)
        await page.wait_for_selector('[data-testid="signup-success"]', timeout=25000)
        await page.screenshot(path='/app/test_reports/artifacts_iter103/ui_full/automation_output/20261025_165147_cef501957baa/employee_pending_mobile.jpeg', type="jpeg", quality=40, full_page=False)
        print("Employee signup submitted and pending screen shown")

        await page.click('[data-testid="employee-signup-back-to-login"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)

        # Pending login should 403
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        pending_msg = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f"Pending login error: {pending_msg}")

        # Owner login for approval
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)

        # Approve pending employee via official API using owner token
        approve_result = await page.evaluate("""async ({ employee_phone }) => {
          const token = localStorage.getItem('token');
          const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

          const dRes = await fetch('/api/designations', { headers });
          const dBody = await dRes.json();
          const nonAdmin = (dBody.designations || []).find(d => !d.is_admin);
          if (!nonAdmin) return { ok: false, stage: 'designation_missing' };

          const pRes = await fetch('/api/users/pending', { headers });
          const pBody = await pRes.json();
          const target = (pBody.users || []).find(u => u.phone === employee_phone);
          if (!target) return { ok: false, stage: 'pending_user_missing', pendingCount: (pBody.users || []).length };

          const aRes = await fetch('/api/users/approve', {
            method: 'POST',
            headers,
            body: JSON.stringify({ user_id: target.id, designation_id: nonAdmin.id, assigned_site_ids: [] })
          });
          const aBody = await aRes.json();
          return { ok: aRes.status === 200, stage: 'approved', status: aRes.status, body: aBody, designation: nonAdmin.name };
        }""", {"employee_phone": employee_phone})
        print(f"Approval result: {approve_result}")

        # Employee login after approval
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print("Employee login post-approval works")

        # /auth/me check non-admin designation
        employee_me = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const res = await fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } });
          const body = await res.json();
          return { status: res.status, body };
        }""")
        print(f"Employee me payload: {employee_me}")

        # Stale/network auth check: mock /auth/me 503 then reload
        async def me_503(route):
          await route.fulfill(status=503, content_type='application/json', body='{"detail":"temporary down"}')

        await page.route('**/api/auth/me', me_503)
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        print(f"URL after mocked /auth/me 503 reload: {page.url}")
        await page.unroute('**/api/auth/me', me_503)

        # Error cases on login page
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)

        # Wrong credentials
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', '9000000999')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1000)
        wrong_msg = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f"Wrong credential error: {wrong_msg}")

        # Mock 422 detail array rendering readability
        async def login_422(route):
          await route.fulfill(
            status=422,
            content_type='application/json',
            body='{"detail":[{"msg":"field required"},{"msg":"invalid phone"}]}'
          )

        await page.route('**/api/auth/login', login_422)
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1000)
        msg_422 = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f"422 rendered error: {msg_422}")
        await page.unroute('**/api/auth/login', login_422)

        # Mock 503 service unavailable
        async def login_503(route):
          await route.fulfill(status=503, content_type='application/json', body='{"detail":"db down"}')

        await page.route('**/api/auth/login', login_503)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_503 = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f"503 rendered error: {msg_503}")
        await page.unroute('**/api/auth/login', login_503)

        # Mock network failure
        async def login_abort(route):
          await route.abort()

        await page.route('**/api/auth/login', login_abort)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_network = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f"Network rendered error: {msg_network}")
        await page.unroute('**/api/auth/login', login_abort)

        # Invalid short code on employee signup
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/signup/employee', wait_until='domcontentloaded')
        await page.fill('[data-testid="employee-signup-company-code"]', 'AB12')
        await page.fill('[data-testid="employee-signup-name"]', 'Short Code User')
        await page.fill('[data-testid="employee-signup-phone"]', f"93456{suffix}03")
        await page.click('[data-testid="employee-signup-submit"]', force=True)
        await page.wait_for_timeout(900)
        short_msg = (await page.text_content('[data-testid="employee-signup-error"]')) if await page.is_visible('[data-testid="employee-signup-error"]') else ''
        print(f"Invalid short code message: {short_msg}")

        # Horizontal overflow checks
        for path in ['/login', '/signup/company', '/signup/employee']:
          await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
          await page.wait_for_timeout(500)
          overflow = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            html: document.documentElement.scrollWidth > window.innerWidth,
            bodyW: document.body.scrollWidth,
            htmlW: document.documentElement.scrollWidth,
            innerW: window.innerWidth
          })""")
          print(f"Overflow {path}: {overflow}")

        # Error scan selector requirement
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print(f"TEST_DATA company_name={company_name} company_code={code_text} owner_phone={owner_phone} employee_phone={employee_phone}")
        print("UI auth journey script completed")
    except Exception as e:
        print(f"UI auth journey failed: {str(e)}")

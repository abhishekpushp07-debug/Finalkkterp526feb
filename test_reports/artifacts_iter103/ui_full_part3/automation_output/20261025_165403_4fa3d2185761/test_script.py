async def run_test(page, output_dir, page_url):
    import time
    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    try:
        code_text = 'TE7134'
        owner_phone = '93456713401'
        employee_phone = f"934567{str(int(time.time()))[-4:]}22"

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await page.click('[data-testid="login-join-team"]', force=True)
        await page.wait_for_url('**/signup/employee**', timeout=15000)
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=20000)

        # Use real paste event for whitespace paste normalization test
        await page.fill('[data-testid="employee-signup-company-code"]', '')
        await page.evaluate(f"""() => {{
          const el = document.querySelector('[data-testid=\"employee-signup-company-code\"]');
          el.focus();
          const dt = new DataTransfer();
          dt.setData('text', '  {code_text.lower()}  ');
          const evt = new ClipboardEvent('paste', {{ clipboardData: dt, bubbles: true }});
          el.dispatchEvent(evt);
        }}""")
        await page.wait_for_timeout(300)
        normalized = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f'Whitespace paste normalized value: {normalized}')

        await page.fill('[data-testid="employee-signup-name"]', 'Emp Flow3')
        await page.fill('[data-testid="employee-signup-phone"]', employee_phone)
        await page.click('[data-testid="employee-signup-submit"]', force=True)
        await page.wait_for_selector('[data-testid="signup-success"]', timeout=25000)
        await page.screenshot(path='/app/test_reports/artifacts_iter103/ui_full_part3/automation_output/20261025_165403_4fa3d2185761/employee_pending_mobile.jpeg', type="jpeg", quality=40, full_page=False)
        print('Employee pending success shown')

        await page.click('[data-testid="employee-signup-back-to-login"]', force=True)
        await page.wait_for_url('**/login**', timeout=15000)

        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1200)
        pending_msg = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'Pending login message: {pending_msg}')

        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)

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
          return { ok: aRes.status === 200, status: aRes.status, body: aBody, designation: nonAdmin.name };
        }""", {"employee_phone": employee_phone})
        print(f'Approve result: {approve_result}')

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)

        emp_me = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const r = await fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } });
          return { status: r.status, body: await r.json() };
        }""")
        print(f'Employee me result: {emp_me}')

        async def me_503(route):
          await route.fulfill(status=503, content_type='application/json', body='{"detail":"temporary down"}')
        await page.route('**/api/auth/me', me_503)
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        print(f'URL after mocked /auth/me=503 reload: {page.url}')
        await page.unroute('**/api/auth/me', me_503)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login', wait_until='domcontentloaded')
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', '9000000999')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        wrong_msg = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'Wrong credential message: {wrong_msg}')

        async def login_422(route):
          await route.fulfill(status=422, content_type='application/json', body='{"detail":[{"msg":"field required"},{"msg":"invalid phone"}]}')
        await page.route('**/api/auth/login', login_422)
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_422 = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'422 message: {msg_422}')
        await page.unroute('**/api/auth/login', login_422)

        async def login_503(route):
          await route.fulfill(status=503, content_type='application/json', body='{"detail":"db down"}')
        await page.route('**/api/auth/login', login_503)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_503 = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'503 message: {msg_503}')
        await page.unroute('**/api/auth/login', login_503)

        async def login_abort(route):
          await route.abort()
        await page.route('**/api/auth/login', login_abort)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_network = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'Network message: {msg_network}')
        await page.unroute('**/api/auth/login', login_abort)

        # desktop responsive capture for employee pending state equivalent already mobile; now auth pages desktop checks
        await page.set_viewport_size({"width": 1920, "height": 800})
        for path in ['/login', '/signup/company', '/signup/employee']:
          await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
          await page.wait_for_timeout(400)
          overflow = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            html: document.documentElement.scrollWidth > window.innerWidth,
            bodyW: document.body.scrollWidth,
            htmlW: document.documentElement.scrollWidth,
            innerW: window.innerWidth
          })""")
          print(f'Desktop overflow {path}: {overflow}')

        await page.set_viewport_size({"width": 390, "height": 844})
        for path in ['/login', '/signup/company', '/signup/employee']:
          await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
          await page.wait_for_timeout(400)
          overflow = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            html: document.documentElement.scrollWidth > window.innerWidth,
            bodyW: document.body.scrollWidth,
            htmlW: document.documentElement.scrollWidth,
            innerW: window.innerWidth
          })""")
          print(f'Mobile overflow {path}: {overflow}')

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print(f'TEST_DATA employee_phone={employee_phone}')
        print('Part3 complete')
    except Exception as e:
        print(f'Part3 failed: {str(e)}')

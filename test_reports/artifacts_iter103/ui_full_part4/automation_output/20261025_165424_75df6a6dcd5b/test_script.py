async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    try:
        code_text = 'TE7134'
        owner_phone = '93456713401'
        employee_phone = '934567404322'

        # Reset to login cleanly
        await page.evaluate("""() => { localStorage.removeItem('token'); }""")
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login', wait_until='domcontentloaded')
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)

        # Employee login after approval
        await page.fill('[data-testid="login-company-code"]', code_text)
        await page.fill('[data-testid="login-phone"]', employee_phone)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print('Employee post-approval login successful')

        emp_me = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const r = await fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } });
          return { status: r.status, body: await r.json() };
        }""")
        print(f'Employee /auth/me: {emp_me}')

        refresh = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const r = await fetch('/api/auth/refresh', { method:'POST', headers: { Authorization: `Bearer ${token}` } });
          return { status: r.status, body: await r.json() };
        }""")
        print(f'Employee refresh: {refresh}')

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/bills', wait_until='domcontentloaded')
        await page.wait_for_url('**/bills**', timeout=20000)
        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/dashboard', wait_until='domcontentloaded')
        await page.wait_for_url('**/dashboard**', timeout=20000)
        print('Bills/dashboard navigation stable for employee')

        # Stale/network auth guard test
        async def me_503(route):
          await route.fulfill(status=503, content_type='application/json', body='{"detail":"temporary down"}')
        await page.route('**/api/auth/me', me_503)
        await page.reload(wait_until='domcontentloaded')
        await page.wait_for_timeout(1500)
        print(f'URL after mocked /auth/me 503 reload: {page.url}')
        await page.unroute('**/api/auth/me', me_503)

        # Back to login for fault-path mocks
        await page.evaluate("""() => { localStorage.removeItem('token'); }""")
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
        print(f'422 rendered message: {msg_422}')
        await page.unroute('**/api/auth/login', login_422)

        async def login_503(route):
          await route.fulfill(status=503, content_type='application/json', body='{"detail":"db down"}')
        await page.route('**/api/auth/login', login_503)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_503 = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'503 rendered message: {msg_503}')
        await page.unroute('**/api/auth/login', login_503)

        async def login_abort(route):
          await route.abort()
        await page.route('**/api/auth/login', login_abort)
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(900)
        msg_net = (await page.text_content('[data-testid="login-error"]')) if await page.is_visible('[data-testid="login-error"]') else ''
        print(f'Network rendered message: {msg_net}')
        await page.unroute('**/api/auth/login', login_abort)

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/signup/employee', wait_until='domcontentloaded')
        await page.fill('[data-testid="employee-signup-company-code"]', 'AB12')
        await page.fill('[data-testid="employee-signup-name"]', 'Short Code User')
        await page.fill('[data-testid="employee-signup-phone"]', '934567404333')
        await page.click('[data-testid="employee-signup-submit"]', force=True)
        await page.wait_for_timeout(900)
        short_msg = (await page.text_content('[data-testid="employee-signup-error"]')) if await page.is_visible('[data-testid="employee-signup-error"]') else ''
        print(f'Invalid short-code message: {short_msg}')

        # Overflow checks desktop and mobile
        await page.set_viewport_size({"width": 1920, "height": 800})
        for path in ['/login','/signup/company','/signup/employee']:
          await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
          ov = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            html: document.documentElement.scrollWidth > window.innerWidth,
            bodyW: document.body.scrollWidth,
            htmlW: document.documentElement.scrollWidth,
            innerW: window.innerWidth
          })""")
          print(f'Desktop overflow {path}: {ov}')

        await page.set_viewport_size({"width": 390, "height": 844})
        for path in ['/login','/signup/company','/signup/employee']:
          await page.goto(f'https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{path}', wait_until='domcontentloaded')
          ov = await page.evaluate("""() => ({
            body: document.body.scrollWidth > window.innerWidth,
            html: document.documentElement.scrollWidth > window.innerWidth,
            bodyW: document.body.scrollWidth,
            htmlW: document.documentElement.scrollWidth,
            innerW: window.innerWidth
          })""")
          print(f'Mobile overflow {path}: {ov}')

        await page.screenshot(path='/app/test_reports/artifacts_iter103/ui_full_part4/automation_output/20261025_165424_75df6a6dcd5b/auth_pages_mobile.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print('Part4 complete')
    except Exception as e:
        print(f'Part4 failed: {str(e)}')

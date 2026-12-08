async def run_test(page, output_dir, page_url):
    try:
        base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
        owner_phone = "9396144511"
        approved_emp_phone = "9376129975"

        async def check_no_overflow(label):
            has_overflow = await page.evaluate("""() => document.documentElement.scrollWidth > window.innerWidth""")
            print(f"{label}: horizontal_overflow={has_overflow}")
            return has_overflow

        async def check_error_selectors():
            error_text = await page.evaluate("""() => {
            const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
            return errorElements.map(el => el.textContent).join(', ');
            }""")
            if error_text:
                print(f"Found error message: {error_text}")
            else:
                print("No error messages found on the page")

        print("STEP 1: Desktop login input normalization checks")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await check_no_overflow("desktop-login")

        max_len_attr_login = await page.get_attribute('[data-testid="login-company-code"]', 'maxlength')
        print(f"login_company_code_maxlength_attr={max_len_attr_login}")

        await page.fill('[data-testid="login-company-code"]', '  te1475  ')
        value_login_fill = await page.input_value('[data-testid="login-company-code"]')
        print(f"login_fill_value={value_login_fill}")

        await page.fill('[data-testid="login-company-code"]', '  te1475123  ')
        value_login_overlength = await page.input_value('[data-testid="login-company-code"]')
        print(f"login_overlength_value={value_login_overlength}")

        clipboard_ok = False
        try:
            await page.click('[data-testid="login-company-code"]', force=True)
            await page.keyboard.press('Control+A')
            await page.evaluate("""async () => { await navigator.clipboard.writeText('  te1475  '); }""")
            await page.keyboard.press('Control+V')
            await page.wait_for_timeout(300)
            clipboard_value = await page.input_value('[data-testid="login-company-code"]')
            print(f"login_clipboard_value={clipboard_value}")
            clipboard_ok = True
        except Exception as clip_err:
            print(f"Clipboard paste unavailable on login input: {clip_err}")

        if not clipboard_ok:
            await page.fill('[data-testid="login-company-code"]', '  te1475  ')
            fallback_value = await page.input_value('[data-testid="login-company-code"]')
            print(f"login_clipboard_fallback_value={fallback_value}")

        await page.fill('[data-testid="login-company-code"]', 'te1475')
        await page.fill('[data-testid="login-phone"]', owner_phone)
        await page.keyboard.press('Enter')
        await page.wait_for_timeout(2000)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("Owner login via Enter succeeded on desktop")

        owner_me = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const res = await fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } });
          const data = await res.json();
          return { status: res.status, code: data?.company?.code || null, phone: data?.user?.phone || null, hasToken: !!token };
        }""")
        print(f"owner_me_check={owner_me}")

        print("STEP 2: Session recovery controlled 503 + retry")
        token_before_503 = await page.evaluate("""() => localStorage.getItem('token')""")
        await page.route('**/api/auth/me', lambda route: route.fulfill(status=503, content_type='application/json', body='{"detail":"forced test 503"}'))
        await page.goto(f"{base_url}/dashboard?iter105=1", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="session-recovery"]', timeout=30000)
        print(f"session_recovery_url={page.url}")
        token_during_503 = await page.evaluate("""() => localStorage.getItem('token')""")
        print(f"token_preserved_during_503={token_before_503 == token_during_503}")

        await page.unroute('**/api/auth/me')
        await page.click('[data-testid="session-recovery-retry"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="session-recovery"]', state='detached', timeout=30000)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("Session recovery retry returned to authenticated route")

        print("STEP 3: Mobile login normalization + approved employee login via Enter")
        await page.evaluate("""() => localStorage.clear()""")
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/login", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="login-form"]', timeout=20000)
        await check_no_overflow("mobile-login")

        max_len_attr_login_mobile = await page.get_attribute('[data-testid="login-company-code"]', 'maxlength')
        print(f"login_company_code_maxlength_attr_mobile={max_len_attr_login_mobile}")

        await page.click('[data-testid="login-company-code"]', force=True)
        await page.keyboard.type('  te1475  ')
        await page.wait_for_timeout(300)
        mobile_typed_value = await page.input_value('[data-testid="login-company-code"]')
        print(f"mobile_login_typed_value={mobile_typed_value}")

        await page.fill('[data-testid="login-company-code"]', 'te147512345')
        mobile_overlength = await page.input_value('[data-testid="login-company-code"]')
        print(f"mobile_login_overlength_value={mobile_overlength}")

        await page.fill('[data-testid="login-company-code"]', 'te1475')
        await page.fill('[data-testid="login-phone"]', approved_emp_phone)
        await page.keyboard.press('Enter')
        await page.wait_for_timeout(2000)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("Approved employee login via Enter succeeded on mobile")

        emp_me = await page.evaluate("""async () => {
          const token = localStorage.getItem('token');
          const res = await fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } });
          const data = await res.json();
          return { status: res.status, code: data?.company?.code || null, phone: data?.user?.phone || null, hasToken: !!token };
        }""")
        print(f"employee_me_check={emp_me}")

        print("STEP 4: Join Team input checks desktop + mobile and real pending submit")
        await page.evaluate("""() => localStorage.clear()""")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/signup/employee", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=20000)
        await check_no_overflow("desktop-jointeam")

        max_len_attr_join = await page.get_attribute('[data-testid="employee-signup-company-code"]', 'maxlength')
        print(f"jointeam_company_code_maxlength_attr_desktop={max_len_attr_join}")

        await page.fill('[data-testid="employee-signup-company-code"]', '  te1475  ')
        join_desktop_fill = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"jointeam_desktop_fill_value={join_desktop_fill}")

        await page.fill('[data-testid="employee-signup-company-code"]', '  te1475123  ')
        join_desktop_over = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"jointeam_desktop_overlength_value={join_desktop_over}")

        join_clipboard_ok = False
        try:
            await page.click('[data-testid="employee-signup-company-code"]', force=True)
            await page.keyboard.press('Control+A')
            await page.evaluate("""async () => { await navigator.clipboard.writeText('  te1475  '); }""")
            await page.keyboard.press('Control+V')
            await page.wait_for_timeout(300)
            join_clip_val = await page.input_value('[data-testid="employee-signup-company-code"]')
            print(f"jointeam_desktop_clipboard_value={join_clip_val}")
            join_clipboard_ok = True
        except Exception as join_clip_err:
            print(f"Clipboard paste unavailable on join team input: {join_clip_err}")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto(f"{base_url}/signup/employee", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="employee-signup-form"]', timeout=20000)
        await check_no_overflow("mobile-jointeam")

        max_len_attr_join_mobile = await page.get_attribute('[data-testid="employee-signup-company-code"]', 'maxlength')
        print(f"jointeam_company_code_maxlength_attr_mobile={max_len_attr_join_mobile}")

        await page.click('[data-testid="employee-signup-company-code"]', force=True)
        await page.keyboard.type('  te1475  ')
        await page.wait_for_timeout(300)
        join_mobile_typed = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"jointeam_mobile_typed_value={join_mobile_typed}")

        await page.fill('[data-testid="employee-signup-company-code"]', 'te147512345')
        join_mobile_over = await page.input_value('[data-testid="employee-signup-company-code"]')
        print(f"jointeam_mobile_overlength_value={join_mobile_over}")

        new_pending_phone = await page.evaluate("""() => '93' + String(Date.now()).slice(-8)""")
        new_pending_name = 'Iter105 Mobile Preview Emp'

        await page.fill('[data-testid="employee-signup-company-code"]', '  te1475  ')
        await page.fill('[data-testid="employee-signup-name"]', new_pending_name)
        await page.fill('[data-testid="employee-signup-phone"]', new_pending_phone)
        await page.focus('[data-testid="employee-signup-phone"]')
        await page.keyboard.press('Enter')
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="signup-success"]', timeout=30000)
        print(f"NEW_PENDING_CREDENTIAL|code=TE1475|phone={new_pending_phone}|status=pending|name={new_pending_name}")

        print("STEP 5: Quick company signup success code + continue regression")
        await page.evaluate("""() => localStorage.clear()""")
        await page.set_viewport_size({"width": 1920, "height": 800})
        await page.goto(f"{base_url}/signup/company", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="company-signup-form"]', timeout=20000)
        await check_no_overflow("desktop-company-signup")

        new_owner_phone = await page.evaluate("""() => '93' + String(Date.now() + 77).slice(-8)""")
        company_name = 'Iter105 Preview BuildCo'
        owner_name = 'Iter105 Owner'
        owner_digits = '5105'

        await page.fill('[data-testid="company-signup-company-name"]', company_name)
        await page.fill('[data-testid="company-signup-owner-name"]', owner_name)
        await page.fill('[data-testid="company-signup-phone"]', new_owner_phone)
        await page.fill('[data-testid="company-signup-digits"]', owner_digits)
        await page.click('[data-testid="company-signup-submit"]', force=True)
        await page.wait_for_selector('[data-testid="signup-success"]', timeout=30000)

        created_code = (await page.text_content('[data-testid="created-company-code"]')).strip()
        print(f"NEW_OWNER_CREDENTIAL|code={created_code}|phone={new_owner_phone}|status=approved-owner|name={owner_name}")

        await page.click('[data-testid="company-signup-continue"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_url('**/dashboard**', timeout=30000)
        print("Company signup continue -> dashboard succeeded")

        await check_error_selectors()
        await page.screenshot(path='/app/test_reports/artifacts_iter105/ui/automation_output/20261025_171858_65af647861bf/final_auth_checks.jpeg', type="jpeg", quality=40, full_page=False)
        print("All targeted UI checks completed")

    except Exception as e:
        print(f"UI test failure: {str(e)}")
        await check_error_selectors()


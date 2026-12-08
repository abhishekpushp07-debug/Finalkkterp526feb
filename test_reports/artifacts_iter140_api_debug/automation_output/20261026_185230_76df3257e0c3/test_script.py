async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        base_url = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"

        login_resp = await page.request.post(f"{base_url}/api/auth/login", headers={"Content-Type":"application/json"}, data={"company_code":"XX0000","phone":"1"})
        login_text = await login_resp.text()
        print(f"login_status={login_resp.status} login_text={login_text[:300]}")

        try:
            login_json = await login_resp.json()
        except Exception:
            login_json = {}
        token = login_json.get("token")
        print(f"token_present={bool(token)} token_len={len(token) if token else 0}")

        if token:
            me_resp = await page.request.get(f"{base_url}/api/auth/me", headers={"Authorization":f"Bearer {token}"})
            me_text = await me_resp.text()
            print(f"me_status={me_resp.status} me_text={me_text[:300]}")

            users_resp = await page.request.get(f"{base_url}/api/users", headers={"Authorization":f"Bearer {token}"})
            users_text = await users_resp.text()
            print(f"users_status={users_resp.status} users_text={users_text[:500]}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")
    except Exception as e:
        print(f"API_DEBUG_FAILURE {str(e)}")

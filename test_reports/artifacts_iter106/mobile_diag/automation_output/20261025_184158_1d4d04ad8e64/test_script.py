async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'ZZ3639')
        await page.fill('[data-testid="login-phone"]', '9792953639')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print('Diag 1: logged in')

        menu_visible = await page.locator('[data-testid="mobile-menu-btn"]').is_visible()
        print(f'Diag 2: mobile-menu-btn visible={menu_visible}')

        before_class = await page.evaluate("""() => {
          const aside = document.querySelector('aside');
          return aside ? aside.className : 'NO_ASIDE';
        }""")
        print(f'Diag 3: aside class before click={before_class}')

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(500)

        after_class = await page.evaluate("""() => {
          const aside = document.querySelector('aside');
          return aside ? aside.className : 'NO_ASIDE';
        }""")
        print(f'Diag 4: aside class after click={after_class}')

        logout_box = await page.locator('[data-testid="logout-btn"]').bounding_box()
        print(f'Diag 5: logout bounding box={logout_box}')

        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)
        print('Diag 6: logout succeeded')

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

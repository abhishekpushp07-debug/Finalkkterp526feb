async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 390, "height": 844})
        print("Retry R1: Mobile viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'ZZ3639')
        await page.fill('[data-testid="login-phone"]', '9792953639')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_url('**/dashboard**', timeout=25000)
        print("Retry R2: Logged in")

        await page.click('[data-testid="mobile-menu-btn"]', force=True)
        await page.wait_for_timeout(500)
        await page.locator('[data-testid="logout-btn"]').scroll_into_view_if_needed()
        await page.click('[data-testid="logout-btn"]', force=True)
        await page.wait_for_url('**/login**', timeout=20000)
        print("Retry R3: Logout succeeded")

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

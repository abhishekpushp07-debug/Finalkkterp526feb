async def run_test(page, output_dir, page_url):
    import asyncio

    RETENTION_ID = "6c27a93d-c9f8-4018-b390-92adc9e11ea4"
    TAX_ID = "08a670b8-d6f1-42ea-ab34-ed89eac429b3"
    SALARY_ID = "b3d07041-113c-4a12-a1ed-4fcdaa267d55"
    DUE_ID = "380cfafe-4778-459b-b071-746cb0fd7f18"
    CREDIT_ID = "abd4bc36-3e70-475e-a18b-8ddc688d2579"

    page.on("console", lambda msg: print(f"CONSOLE: {msg.type}: {msg.text}"))

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")

        await page.wait_for_selector('[data-testid="login-form"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('body', timeout=10000)
        print("Step 2: Logged in with XX0000 owner")

        opening_ids = [RETENTION_ID, TAX_ID, SALARY_ID, DUE_ID, CREDIT_ID]

        for idx, opening_id in enumerate(opening_ids):
            url = f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances?source_id={opening_id}"
            await page.goto(url, wait_until='domcontentloaded')
            await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=15000)
            await page.wait_for_selector('[data-testid="opening-review-content"]', timeout=15000)
            await page.wait_for_selector('[data-testid="opening-review-name"]', timeout=10000)
            await page.wait_for_selector('[data-testid="opening-review-date"]', timeout=10000)
            await page.wait_for_selector('[data-testid="specialised-opening-settlement"]', timeout=12000)
            await page.wait_for_selector('[data-testid="opening-position-as-of"]', timeout=10000)

            pos_nodes = await page.query_selector_all('[data-testid^="opening-position-"]')
            print(f"Step 3.{idx+1}: Opening {opening_id} loaded with {len(pos_nodes)} position fields")

            if idx in [0, 1]:
                await page.screenshot(path=f"/app/test_reports/artifacts_iter170_ui_openings/automation_output/20261027_213052_f5dc820fa3be/desktop_opening_{idx+1}_1920x800.jpeg", type="jpeg", quality=40, full_page=False)
                print(f"Desktop screenshot captured for opening {opening_id}")

        await page.set_viewport_size({"width": 390, "height": 844})
        print("Step 4: Mobile viewport set")

        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/settings/opening-balances?source_id={RETENTION_ID}", wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="opening-balances-page"]', timeout=15000)
        await page.wait_for_selector('[data-testid="opening-review-content"]', timeout=15000)
        await page.wait_for_selector('[data-testid="specialised-opening-settlement"]', timeout=12000)
        await page.screenshot(path='/app/test_reports/artifacts_iter170_ui_openings/automation_output/20261027_213052_f5dc820fa3be/mobile_retention_390x844.jpeg', type="jpeg", quality=40, full_page=False)
        print("Step 5: Mobile opening review screenshot captured")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI specialised opening review checks completed")
    except Exception as e:
        print(f"UI test failed: {str(e)}")


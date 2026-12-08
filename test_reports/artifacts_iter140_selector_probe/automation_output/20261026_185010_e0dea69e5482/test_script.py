async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        await page.wait_for_load_state("domcontentloaded", timeout=15000)
        await page.wait_for_timeout(500)

        await page.locator('[data-testid="login-company-code"]').fill('XX0000')
        await page.locator('[data-testid="login-phone"]').fill('1')
        await page.locator('[data-testid="login-submit"]').click(force=True)
        await page.wait_for_timeout(2500)
        print("LOGIN_OK")

        routes = [
            "/salary",
            "/fd",
            "/p2",
            "/reports",
            "/reports/hub",
            "/reports/advanced",
            "/settings/masters",
            "/checking",
        ]

        for r in routes:
            try:
                await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com{r}", wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(1600)
                tids = await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).map(el => el.getAttribute('data-testid'))""")
                interesting = [t for t in tids if t and any(k in t.lower() for k in ['salary','pay','run','create','new','edit','delete','close','save','apply','export','approve','unit','vehicle','receipt','cancel'])]
                print(f"ROUTE {r} total_testids={len(tids)} interesting={sorted(set(interesting))[:120]}")
            except Exception as inner:
                print(f"ROUTE_FAIL {r}: {str(inner)}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("SELECTOR_PROBE_SUCCESS")
    except Exception as e:
        print(f"SELECTOR_PROBE_FAILURE: {str(e)}")

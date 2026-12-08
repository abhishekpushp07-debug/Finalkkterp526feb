async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_selector('[data-testid="login-company-code"]', timeout=15000)
        await page.fill('[data-testid="login-company-code"]', 'XX0000')
        await page.fill('[data-testid="login-phone"]', '1')
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2200)
        print("Step 2: Logged in to XX0000")

        await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/challans/330e76a0-c470-43ef-a39e-5041ccac1060', wait_until='domcontentloaded')
        await page.wait_for_selector('[data-testid="convert-challan-btn"]', timeout=12000)
        await page.click('[data-testid="convert-challan-btn"]', force=True)
        print("Step 3: Opened conversion dialog")

        await page.wait_for_selector('[data-testid="challan-conversion-dialog"]', timeout=8000)
        await page.fill('[data-testid="conversion-bill-date"]', '2026-01-20')
        await page.fill('[data-testid="conversion-due-date"]', '2026-01-19')
        await page.click('[data-testid="conversion-submit-button"]', force=True)
        await page.wait_for_timeout(800)

        err_visible = await page.is_visible('[data-testid="conversion-error"]')
        err_text = ''
        if err_visible:
            err_text = (await page.locator('[data-testid="conversion-error"]').first.text_content()) or ''
        print(f"Step 4: conversion error visible={err_visible} text={err_text}")

        await page.screenshot(path='/app/test_reports/artifacts_iter111/ui/automation_output/20261026_053341_38c50f54456e/conversion_invalid_due_date.jpeg', type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("SUCCESS: conversion invalid-date validation probe completed")
    except Exception as e:
        print(f"FAIL: conversion invalid-date probe failed - {str(e)}")

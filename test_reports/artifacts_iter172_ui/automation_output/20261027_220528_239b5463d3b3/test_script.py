async def run_test(page, output_dir, page_url):
    import os, zipfile, io
    from pathlib import Path

    try:
        # ---- Login ----
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_timeout(600)

        code_input = page.get_by_placeholder("E.G. KK5524", exact=True)
        phone_input = page.get_by_placeholder("Your registered phone", exact=True)
        await code_input.fill("XX0000")
        await phone_input.fill("1")
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(2000)
        print("Step 2: Login submitted")

        # ---- Expense reports ----
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/expenses", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="expense-reports-home"]', timeout=15000)
        print("Step 3: Expense reports home loaded")

        await page.click('[data-testid="expense-report-card-1"]', force=True)
        await page.wait_for_selector('[data-testid="expense-report-detail"]', timeout=15000)
        print("Step 4: Expense report opened")

        await page.fill('[data-testid="expense-date-from"]', "2028-01-01")
        await page.fill('[data-testid="expense-date-to"]', "2028-01-31")
        await page.click('[data-testid="apply-filters-btn"]', force=True)
        await page.wait_for_timeout(2500)

        await page.wait_for_selector('[data-testid="source-position-report"], [data-testid="report-content"]', timeout=15000)
        body_text = await page.locator("body").inner_text()
        has_100_01 = ("100.01" in body_text) or ("₹100.01" in body_text)
        print(f"Step 5: Expense report rendered; contains 100.01 = {has_100_01}")

        # Export excel and inspect payload content
        async with page.expect_download() as d1:
            await page.click('[data-testid="expense-header-export-excel"]', force=True)
        excel_download = await d1.value
        excel_path = "/tmp/iter172_expense.xlsx"
        await excel_download.save_as(excel_path)
        excel_size = os.path.getsize(excel_path)
        with zipfile.ZipFile(excel_path) as zf:
            strings = zf.read("xl/sharedStrings.xml").decode(errors="ignore") if "xl/sharedStrings.xml" in zf.namelist() else ""
        print(f"Step 6: Expense Excel downloaded size={excel_size}, has_summary_text={('Expense' in strings or 'source' in strings.lower())}")

        async with page.expect_download() as d2:
            await page.click('[data-testid="expense-header-export-pdf"]', force=True)
        pdf_download = await d2.value
        pdf_path = "/tmp/iter172_expense.pdf"
        await pdf_download.save_as(pdf_path)
        pdf_size = os.path.getsize(pdf_path)
        with open(pdf_path, "rb") as f:
            head = f.read(8)
        print(f"Step 7: Expense PDF downloaded size={pdf_size}, header_ok={head.startswith(b'%PDF')}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_ui/automation_output/20261027_220528_239b5463d3b3/expense_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        # ---- Salary reports ----
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/reports", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.wait_for_selector('[data-testid="salary-reports-home"]', timeout=15000)
        print("Step 8: Salary reports home loaded")

        await page.click('[data-testid="salary-report-7"]', force=True)
        await page.wait_for_selector('[data-testid="salary-report-detail"]', timeout=15000)
        print("Step 9: Salary total report opened")

        await page.fill('[data-testid="salary-report-date-from"]', "2028-01-01")
        await page.fill('[data-testid="salary-report-date-to"]', "2028-01-31")
        await page.click('[data-testid="salary-report-apply"]', force=True)
        await page.wait_for_timeout(2500)

        await page.wait_for_selector('[data-testid="source-position-report"]', timeout=15000)
        salary_text = await page.locator("body").inner_text()
        salary_has_100_01 = ("100.01" in salary_text) or ("₹100.01" in salary_text)
        print(f"Step 10: Salary report rendered; contains 100.01 = {salary_has_100_01}")

        first_source_link = page.locator('[data-testid$="-source-link"]').first
        source_link_href = await first_source_link.get_attribute("href")
        print(f"Step 11: First source link href={source_link_href}")

        async with page.expect_download() as d3:
            await page.click('[data-testid="source-report-export-excel"]', force=True)
        salary_excel = await d3.value
        salary_excel_path = "/tmp/iter172_salary.xlsx"
        await salary_excel.save_as(salary_excel_path)
        salary_excel_size = os.path.getsize(salary_excel_path)
        with zipfile.ZipFile(salary_excel_path) as zf:
            salary_strings = zf.read("xl/sharedStrings.xml").decode(errors="ignore") if "xl/sharedStrings.xml" in zf.namelist() else ""
        print(f"Step 12: Salary Excel size={salary_excel_size}, has_salary_text={('Salary' in salary_strings or 'staff' in salary_strings.lower())}")

        async with page.expect_download() as d4:
            await page.click('[data-testid="source-report-export-pdf"]', force=True)
        salary_pdf = await d4.value
        salary_pdf_path = "/tmp/iter172_salary.pdf"
        await salary_pdf.save_as(salary_pdf_path)
        salary_pdf_size = os.path.getsize(salary_pdf_path)
        with open(salary_pdf_path, "rb") as f:
            salary_pdf_head = f.read(8)
        print(f"Step 13: Salary PDF size={salary_pdf_size}, header_ok={salary_pdf_head.startswith(b'%PDF')}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_ui/automation_output/20261027_220528_239b5463d3b3/salary_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        # ---- Mobile overflow check ----
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/expenses", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.click('[data-testid="expense-report-card-1"]', force=True)
        await page.wait_for_timeout(1500)

        mobile_overflow_1 = await page.evaluate("""() => ({
            innerWidth: window.innerWidth,
            docWidth: document.documentElement.scrollWidth,
            bodyWidth: document.body.scrollWidth,
            hasOverflow: (document.documentElement.scrollWidth - window.innerWidth) > 1
        })""")
        print(f"Step 14: Mobile expense overflow check={mobile_overflow_1}")

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/reports", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)
        await page.click('[data-testid="salary-report-7"]', force=True)
        await page.wait_for_selector('[data-testid="salary-report-date-from"]', timeout=15000)

        layout = await page.evaluate("""() => {
            const from = document.querySelector('[data-testid="salary-report-date-from"]');
            const to = document.querySelector('[data-testid="salary-report-date-to"]');
            const apply = document.querySelector('[data-testid="salary-report-apply"]');
            if (!from || !to || !apply) return {ok:false};
            const rf = from.getBoundingClientRect();
            const rt = to.getBoundingClientRect();
            const ra = apply.getBoundingClientRect();
            return {ok:true, fromTop: rf.top, toTop: rt.top, applyTop: ra.top, stacked: (rt.top > rf.top) && (ra.top >= rt.top)};
        }""")
        print(f"Step 15: Mobile salary date layout={layout}")

        mobile_overflow_2 = await page.evaluate("""() => ({
            innerWidth: window.innerWidth,
            docWidth: document.documentElement.scrollWidth,
            bodyWidth: document.body.scrollWidth,
            hasOverflow: (document.documentElement.scrollWidth - window.innerWidth) > 1
        })""")
        print(f"Step 16: Mobile salary overflow check={mobile_overflow_2}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_ui/automation_output/20261027_220528_239b5463d3b3/mobile_salary_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("UI integration validation completed")

    except Exception as e:
        print(f"UI validation failed: {str(e)}")

async def run_test(page, output_dir, page_url):
    import os, zipfile

    try:
        await page.set_viewport_size({"width": 1920, "height": 800})
        print("Step 1: Desktop viewport set")
        await page.wait_for_timeout(500)

        await page.fill('[data-testid="login-company-code"]', "XX0000")
        await page.fill('[data-testid="login-phone"]', "1")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        print("Step 2: Login submitted")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/expenses", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="expense-reports-home"]', timeout=15000)
        await page.click('[data-testid="expense-report-card-1"]', force=True)
        await page.wait_for_selector('[data-testid="expense-report-detail"]', timeout=15000)
        print("Step 3: Expense report opened")

        await page.fill('[data-testid="expense-date-from"]', "2028-01-01")
        await page.fill('[data-testid="expense-date-to"]', "2028-01-31")
        await page.click('[data-testid="apply-filters-btn"]', force=True)
        await page.wait_for_timeout(2500)

        await page.wait_for_selector('[data-testid="source-position-report"], [data-testid="report-content"]', timeout=15000)
        body_text = await page.locator("body").inner_text()
        print(f"Step 4: Expense report has_100.01={('100.01' in body_text) or ('₹100.01' in body_text)}")

        async with page.expect_download() as d1:
            await page.click('[data-testid="expense-header-export-excel"]', force=True)
        excel_download = await d1.value
        excel_path = "/tmp/iter172_expense_retry.xlsx"
        await excel_download.save_as(excel_path)
        with zipfile.ZipFile(excel_path) as zf:
            strings = zf.read("xl/sharedStrings.xml").decode(errors="ignore") if "xl/sharedStrings.xml" in zf.namelist() else ""
        print(f"Step 5: Expense Excel bytes={os.path.getsize(excel_path)} has_report_text={('Expense' in strings or 'source' in strings.lower())}")

        async with page.expect_download() as d2:
            await page.click('[data-testid="expense-header-export-pdf"]', force=True)
        pdf_download = await d2.value
        pdf_path = "/tmp/iter172_expense_retry.pdf"
        await pdf_download.save_as(pdf_path)
        with open(pdf_path, "rb") as f:
            header = f.read(8)
        print(f"Step 6: Expense PDF bytes={os.path.getsize(pdf_path)} header_ok={header.startswith(b'%PDF')}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_ui_retry1/automation_output/20261027_220626_0b4e07804975/expense_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/reports", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="salary-reports-home"]', timeout=15000)
        await page.click('[data-testid="salary-report-7"]', force=True)
        await page.wait_for_selector('[data-testid="salary-report-detail"]', timeout=15000)
        print("Step 7: Salary total report opened")

        await page.fill('[data-testid="salary-report-date-from"]', "2028-01-01")
        await page.fill('[data-testid="salary-report-date-to"]', "2028-01-31")
        await page.click('[data-testid="salary-report-apply"]', force=True)
        await page.wait_for_timeout(2500)

        await page.wait_for_selector('[data-testid="source-position-report"]', timeout=15000)
        salary_text = await page.locator("body").inner_text()
        print(f"Step 8: Salary report has_100.01={('100.01' in salary_text) or ('₹100.01' in salary_text)}")

        source_link = page.locator('[data-testid$="-source-link"]').first
        href = await source_link.get_attribute("href")
        print(f"Step 9: source link href={href}")

        async with page.expect_download() as d3:
            await page.click('[data-testid="source-report-export-excel"]', force=True)
        s_excel = await d3.value
        s_excel_path = "/tmp/iter172_salary_retry.xlsx"
        await s_excel.save_as(s_excel_path)
        with zipfile.ZipFile(s_excel_path) as zf:
            s_strings = zf.read("xl/sharedStrings.xml").decode(errors="ignore") if "xl/sharedStrings.xml" in zf.namelist() else ""
        print(f"Step 10: Salary Excel bytes={os.path.getsize(s_excel_path)} has_salary_text={('Salary' in s_strings or 'staff' in s_strings.lower())}")

        async with page.expect_download() as d4:
            await page.click('[data-testid="source-report-export-pdf"]', force=True)
        s_pdf = await d4.value
        s_pdf_path = "/tmp/iter172_salary_retry.pdf"
        await s_pdf.save_as(s_pdf_path)
        with open(s_pdf_path, "rb") as f:
            s_header = f.read(8)
        print(f"Step 11: Salary PDF bytes={os.path.getsize(s_pdf_path)} header_ok={s_header.startswith(b'%PDF')}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_ui_retry1/automation_output/20261027_220626_0b4e07804975/salary_desktop_1920x800.jpeg", type="jpeg", quality=40, full_page=False)

        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/reports/expenses", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="expense-reports-home"]', timeout=15000)
        await page.click('[data-testid="expense-report-card-1"]', force=True)
        await page.wait_for_timeout(1500)
        overflow_exp = await page.evaluate("""() => ({hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1, sw: document.documentElement.scrollWidth, iw: window.innerWidth})""")
        print(f"Step 12: mobile expense overflow={overflow_exp}")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/salary/reports", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="salary-reports-home"]', timeout=15000)
        await page.click('[data-testid="salary-report-7"]', force=True)
        await page.wait_for_selector('[data-testid="salary-report-date-from"]', timeout=15000)

        layout = await page.evaluate("""() => {
          const from = document.querySelector('[data-testid="salary-report-date-from"]');
          const to = document.querySelector('[data-testid="salary-report-date-to"]');
          const apply = document.querySelector('[data-testid="salary-report-apply"]');
          if(!from||!to||!apply) return {ok:false};
          const a=from.getBoundingClientRect(), b=to.getBoundingClientRect(), c=apply.getBoundingClientRect();
          return {ok:true, stacked:(b.top>a.top && c.top>=b.top), fromTop:a.top, toTop:b.top, applyTop:c.top};
        }""")
        overflow_sal = await page.evaluate("""() => ({hasOverflow: document.documentElement.scrollWidth > window.innerWidth + 1, sw: document.documentElement.scrollWidth, iw: window.innerWidth})""")
        print(f"Step 13: mobile salary layout={layout}")
        print(f"Step 14: mobile salary overflow={overflow_sal}")

        await page.screenshot(path="/app/test_reports/artifacts_iter172_ui_retry1/automation_output/20261027_220626_0b4e07804975/mobile_salary_390x844.jpeg", type="jpeg", quality=40, full_page=False)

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

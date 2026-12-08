async def run_test(page, output_dir, page_url):
    try:
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("Step 1: Desktop viewport set")

        captured_urls = []
        captured_payload = {"data": None}

        async def on_response(resp):
            try:
                u = resp.url
                if "/api/dashboard/company-report/current_status_v1" in u or "/api/dashboard/company-report/summary_v1" in u:
                    captured_urls.append(u)
                    if resp.status == 200:
                        try:
                            captured_payload["data"] = await resp.json()
                        except Exception:
                            pass
            except Exception:
                pass

        page.on("response", on_response)

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/login", wait_until="domcontentloaded")
        await page.wait_for_timeout(600)
        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        print("Step 2: Login page loaded")

        await page.fill('[data-testid="login-company-code"]', "XX0000")
        await page.fill('[data-testid="login-phone"]', "1")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_timeout(2500)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        print("Step 3: Logged in successfully")

        await page.click('[data-testid="nav-company-report"]', force=True)
        await page.wait_for_timeout(2500)
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)
        print("Step 4: Company report opened")

        await page.screenshot(path="/app/test_reports/screenshots_iter163_desktop/automation_output/20261027_143532_a3842a8e6a34/company_report_desktop.jpeg", type="jpeg", quality=40, full_page=False)
        print("Step 5: Captured desktop screenshot")

        # Modal is auto-opened for current-status mode. Use visible modal controls.
        date_inputs = page.locator('input[type="date"]')
        date_count = await date_inputs.count()
        print(f"Step 6: Found date inputs: {date_count}")
        if date_count >= 2:
            await date_inputs.nth(0).fill("2028-01-01")
            await date_inputs.nth(1).fill("2028-01-31")
            print("Step 6a: Set date range in modal")

        # Open first visible 'All Sites' dropdown and select first concrete site option.
        all_sites_button = page.get_by_role("button", name="All Sites", exact=True).first
        await all_sites_button.click(force=True)
        await page.wait_for_timeout(300)

        popup_buttons = page.locator('div[style*="z-index: 99999"] button')
        popup_count = await popup_buttons.count()
        print(f"Step 6b: Dropdown options count: {popup_count}")
        if popup_count >= 3:
            # index 0 = select all, index 1.. = sites
            await popup_buttons.nth(1).click(force=True)
        done_btn = page.get_by_role("button", name="Done", exact=True).first
        await done_btn.click(force=True)
        await page.wait_for_timeout(300)

        # Apply filter from modal header
        apply_btn = page.get_by_role("button", name="Apply", exact=True).first
        await apply_btn.click(force=True)
        await page.wait_for_timeout(2500)
        print("Step 7: Applied modal filters")

        if captured_urls:
            last_url = captured_urls[-1]
            print(f"Last current-status request URL: {last_url}")
            has_from = "from_date=2028-01-01" in last_url
            has_to = "to_date=2028-01-31" in last_url
            has_site = "site_id=" in last_url
            print(f"Params persisted -> from:{has_from} to:{has_to} site:{has_site}")
        else:
            print("No current-status request URL captured")

        # CSV export validation
        async with page.expect_download(timeout=15000) as download_info:
            await page.get_by_role("button", name="Excel", exact=True).first.click(force=True)
        download = await download_info.value
        csv_path = await download.path()
        print(f"Step 8: CSV download path: {csv_path}")

        import pathlib
        csv_text = pathlib.Path(csv_path).read_text(encoding="utf-8", errors="ignore")
        checks = {
            "period_row": ("\"From\",\"2028-01-01\",\"To\",\"2028-01-31\"" in csv_text),
            "basis_row": ("\"Current Status\"" in csv_text and "earned_source_cost_v162" in csv_text),
            "cash_comparison_column": ("Status (cash-salary comparison)" in csv_text),
            "status_column": ("Current Status (earned-source)" in csv_text),
            "total_row": ("TOTAL · selected active sites" in csv_text),
        }
        print(f"CSV checks: {checks}")

        # Patch window.open to capture generated print/PDF HTML
        await page.evaluate("""() => {
          window.__captured_pdf_html = '';
          window.__orig_open = window.open;
          window.open = function(){
            return {
              document: {
                write: (html) => { window.__captured_pdf_html = html; },
                close: () => {}
              }
            };
          };
        }""")

        await page.get_by_role("button", name="PDF", exact=True).first.click(force=True)
        await page.wait_for_timeout(800)
        pdf_html = await page.evaluate("() => window.__captured_pdf_html || ''")
        print(f"Step 9: Captured PDF HTML length: {len(pdf_html)}")

        # Compare summary basis usage in exported HTML against latest API payload
        payload = captured_payload.get("data") or {}
        totals = payload.get("company_totals", {}) if isinstance(payload, dict) else {}

        def fmt_rupee(v):
            v = float(v or 0)
            abs_v = abs(v)
            s = f"{abs_v:,.2f}"
            return f"₹{s}" + (" (-)" if v < 0 else "")

        gross_fmt = fmt_rupee(totals.get("gross_received", 0))
        recognized_fmt = fmt_rupee(totals.get("effective_revenue", 0))
        total_cost_fmt = fmt_rupee(totals.get("total_cost", 0))
        total_expense_fmt = fmt_rupee(totals.get("total_expense", 0))

        uses_gross = gross_fmt in pdf_html
        uses_recognized = recognized_fmt in pdf_html
        uses_total_cost = total_cost_fmt in pdf_html
        uses_total_expense = total_expense_fmt in pdf_html
        print(f"PDF summary value presence -> gross:{uses_gross} recognized:{uses_recognized} total_cost:{uses_total_cost} total_expense:{uses_total_expense}")

        # Error detection block (required)
        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Desktop company-report verification completed")
    except Exception as e:
        print(f"Desktop company-report verification failed: {str(e)}")

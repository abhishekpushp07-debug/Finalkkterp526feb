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
        await page.wait_for_selector('[data-testid="login-form"]', timeout=10000)
        await page.fill('[data-testid="login-company-code"]', "XX0000")
        await page.fill('[data-testid="login-phone"]', "1")
        await page.click('[data-testid="login-submit"]', force=True)
        await page.wait_for_selector('[data-testid="app-main-content"]', timeout=20000)
        print("Step 2: Logged in")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/company-report", wait_until="domcontentloaded")
        await page.wait_for_selector('[data-testid="company-report-page"]', timeout=20000)
        await page.wait_for_timeout(2500)
        print("Step 3: Company report loaded")

        await page.screenshot(path="/app/test_reports/screenshots_iter163_desktop_rerun/automation_output/20261027_143637_074599354dd4/company_report_desktop.jpeg", type="jpeg", quality=40, full_page=False)

        date_inputs = page.locator('input[type="date"]')
        date_count = await date_inputs.count()
        print(f"Step 4: Date inputs count={date_count}")
        if date_count >= 2:
            await date_inputs.nth(0).fill("2028-01-01")
            await date_inputs.nth(1).fill("2028-01-31")

        all_sites_button = page.get_by_role("button", name="All Sites", exact=True).first
        await all_sites_button.click(force=True)
        await page.wait_for_timeout(300)

        popup_buttons = page.locator('div[style*="z-index: 99999"] button')
        popup_count = await popup_buttons.count()
        print(f"Step 5: Dropdown option count={popup_count}")
        if popup_count >= 3:
            await popup_buttons.nth(1).click(force=True)
        await page.get_by_role("button", name="Done", exact=True).first.click(force=True)
        await page.wait_for_timeout(300)

        await page.get_by_role("button", name="Apply", exact=True).first.click(force=True)
        await page.wait_for_timeout(2500)
        print("Step 6: Applied filters")

        if captured_urls:
            last_url = captured_urls[-1]
            print(f"Last status URL: {last_url}")
            print(f"Has from_date: {'from_date=2028-01-01' in last_url}")
            print(f"Has to_date: {'to_date=2028-01-31' in last_url}")
            print(f"Has site_id: {'site_id=' in last_url}")
            print(f"Is site all: {'site_id=all' in last_url}")
        else:
            print("No status URL captured")

        async with page.expect_download(timeout=15000) as download_info:
            await page.get_by_role("button", name="Excel", exact=True).first.click(force=True)
        download = await download_info.value
        csv_path = await download.path()
        print(f"Step 7: Downloaded CSV path={csv_path}")

        import pathlib
        csv_text = pathlib.Path(csv_path).read_text(encoding="utf-8", errors="ignore")
        print(f"CSV has period row: {'\"From\",\"2028-01-01\",\"To\",\"2028-01-31\"' in csv_text}")
        print(f"CSV has basis: {'earned_source_cost_v162' in csv_text}")
        print(f"CSV has cash comparison column: {'Status (cash-salary comparison)' in csv_text}")
        print(f"CSV has total row: {'TOTAL · selected active sites' in csv_text}")

        await page.evaluate("""() => {
          window.__captured_pdf_html = '';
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
        print(f"Step 8: Captured PDF html len={len(pdf_html)}")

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
        print(f"PDF has gross value: {gross_fmt in pdf_html}")
        print(f"PDF has recognized value: {recognized_fmt in pdf_html}")
        print(f"PDF has total_cost value: {total_cost_fmt in pdf_html}")
        print(f"PDF has total_expense value: {total_expense_fmt in pdf_html}")

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*=\"error\"], [id*=\"error\"]'));
        return errorElements.map(el => el.textContent).join(', ');
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("Desktop verification rerun complete")
    except Exception as e:
        print(f"Desktop verification rerun failed: {str(e)}")

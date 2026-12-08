async def run_test(page, output_dir, page_url):
    page.on("console", lambda msg: print(f"CONSOLE: {msg.text}"))

    try:
        transfer_id = "34350418-efc7-41c5-bd3b-030083b4311f"
        consumption_id = "cba11d67-d9a9-4cc4-a975-3fc08306d1ad"

        # Desktop login and transition actions
        await page.set_viewport_size({"width": 1920, "height": 1080})
        print("STEP 1: Desktop viewport set")

        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com", wait_until="domcontentloaded")
        await page.wait_for_timeout(1200)

        await page.get_by_placeholder("E.G. KK5524", exact=False).fill("XX0000")
        await page.get_by_placeholder("Your registered phone", exact=False).fill("1")
        await page.get_by_role("button", name="Sign In", exact=True).click(force=True)
        await page.wait_for_timeout(2500)
        print("STEP 2: Login completed")

        # Payment save action (real API call)
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/payments/new", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)

        await page.get_by_test_id("payment-site").click(force=True)
        await page.wait_for_timeout(300)
        await page.get_by_role("option").first.click(force=True)
        await page.wait_for_timeout(300)

        await page.get_by_test_id("payment-party").locator("[data-testid='payment-party-trigger']").click(force=True)
        await page.wait_for_timeout(300)
        await page.get_by_test_id("payment-party-search").fill("PH1V112 Supplier")
        await page.wait_for_timeout(400)
        await page.locator("[data-testid^='payment-party-option-']").first.click(force=True)
        await page.wait_for_timeout(300)

        await page.get_by_test_id("is-cash-switch").click(force=True)
        await page.wait_for_timeout(200)
        await page.get_by_test_id("payment-amount").fill("12")
        await page.get_by_test_id("payment-remarks").fill("PH1V112 UI payment save")
        await page.get_by_test_id("submit-payment-btn").click(force=True)
        await page.wait_for_timeout(2500)
        print("STEP 3: Payment save action completed")

        # Partial transfer receipt action via UI
        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/site-transfers/{transfer_id}", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        await page.get_by_test_id("transfer-receive-button").click(force=True)
        await page.wait_for_timeout(300)
        await page.get_by_test_id("cargo-quantity-0").fill("0.50")
        await page.get_by_test_id("cargo-disputed-0").fill("0")
        await page.get_by_test_id("transfer-movement-save").click(force=True)
        await page.wait_for_timeout(2500)
        print("STEP 4: Partial transfer receipt saved")

        # Source return action via UI
        await page.get_by_test_id("transfer-return-button").click(force=True)
        await page.wait_for_timeout(300)
        await page.get_by_test_id("cargo-quantity-0").fill("0.25")
        await page.get_by_test_id("transfer-movement-reason").fill("PH1V112 UI source return")
        await page.get_by_test_id("transfer-movement-save").click(force=True)
        await page.wait_for_timeout(2500)
        print("STEP 5: Transfer source return saved")

        # Consumption return action via UI
        await page.goto(f"https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/inventory/consumptions/{consumption_id}/return", wait_until="domcontentloaded")
        await page.wait_for_timeout(1800)
        await page.get_by_test_id("issue-return-qty-0").fill("0.50")
        await page.get_by_test_id("consumption-return-reason").fill("PH1V112 UI consumption return")
        await page.get_by_test_id("consumption-return-save").click(force=True)
        await page.wait_for_timeout(2500)
        print("STEP 6: Consumption return saved")

        await page.screenshot(path="/app/test_reports/artifacts_iter112/ui/automation_output/20261026_054321_9e06d2cfa25e/desktop_journey.jpeg", type="jpeg", quality=40, full_page=False)

        # Mobile dashboard wrapping/overflow check
        await page.set_viewport_size({"width": 390, "height": 844})
        await page.goto("https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)

        overflow_probe = await page.evaluate("""() => {
          const main = document.querySelector('main') || document.documentElement;
          const companyInsights = document.querySelector('[data-testid="company-insights-btn"]');
          return {
            viewport: window.innerWidth,
            main_scroll: main ? main.scrollWidth : null,
            main_client: main ? main.clientWidth : null,
            body_scroll: document.body.scrollWidth,
            body_client: document.body.clientWidth,
            insights_text: companyInsights ? companyInsights.textContent : null
          };
        }""")
        print(f"STEP 7: Mobile overflow probe => {overflow_probe}")
        await page.screenshot(path="/app/test_reports/artifacts_iter112/ui/automation_output/20261026_054321_9e06d2cfa25e/mobile_dashboard_390x844.jpeg", type="jpeg", quality=40, full_page=False)

        error_text = await page.evaluate("""() => {
        const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
        return errorElements.map(el => el.textContent).join(", ");
        }""")
        if error_text:
            print(f"Found error message: {error_text}")
        else:
            print("No error messages found on the page")

        print("RESULT: UI journey checks completed")
    except Exception as e:
        print(f"RESULT: UI journey checks FAILED - {str(e)}")

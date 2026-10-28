"""Reusable UI reproducer: existing supplier journal only; NO business writes or app edits.

Run: python /app/tests/batch1/supplier_ledger_ui.py
Mouse-date fallback is keyboard access, not a functionality fix. Real API responses
are delayed only for the race probe; no financial response payload is MOCKED.
"""
import asyncio
import json
import sys
from pathlib import Path
from playwright.async_api import async_playwright

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session

ROOT = Path('/app/test_reports/batch1')


async def actual_response_race(page, supplier, record):
    """Delay original REAL source response; no financial payload mocking."""
    await page.set_viewport_size({'width': 1920, 'height': 800})
    await page.get_by_test_id('ledger-date-btn').click(force=True)
    await page.get_by_test_id('ledger-date-from').fill('2026-01-01')
    await page.get_by_test_id('ledger-date-to').fill('2026-01-29')
    await page.get_by_test_id('ledgers-title').click(force=True)
    await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
    await page.get_by_role('button', name='All Sites', exact=True).last.click(force=True)
    await page.get_by_role('button', name='Full175 Site A', exact=True).click(force=True)
    await page.get_by_role('button', name='Done', exact=True).click(force=True)
    first_started = asyncio.Event()
    async def delay_actual(route):
        response = await route.fetch()
        first_started.set()
        await asyncio.sleep(2.5)
        try:
            await route.fulfill(response=response)
        except Exception:
            print('Older actual response was cancelled')
    fixture = json.loads(Path('/app/test_reports/full175/manifest.json').read_text())
    aid, bid = fixture['masters']['F175A']['id'], fixture['masters']['F175B']['id']
    await page.route('**/api/ledgers/' + supplier + '?*site_ids=' + aid + '*', delay_actual)
    await page.get_by_test_id('ledger-apply-btn').click(force=True)
    await asyncio.wait_for(first_started.wait(), timeout=15)
    await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
    await page.get_by_role('button', name='All Sites', exact=True).last.click(force=True)
    await page.get_by_role('button', name='Full175 Site B', exact=True).click(force=True)
    await page.get_by_role('button', name='Done', exact=True).click(force=True)
    async with page.expect_response(lambda r: '/api/ledgers/' + supplier in r.url and 'site_ids=' + bid in r.url):
        await page.get_by_test_id('ledger-apply-btn').click(force=True)
    await page.wait_for_timeout(3500)
    site_text = await page.locator('table').first.inner_text()
    record('latest applied SiteB response wins', 'Full175 Site A' not in site_text and 'Full175 Site B' in site_text, True)
    await page.unroute_all(behavior='ignoreErrors')


async def main():
    journal = json.loads((ROOT / 'supplier_ledger_journey.json').read_text())
    supplier = journal['supplier_id']
    bill_ref = journal['operations']['billA200']['response']['bill']['bill_no']
    reverse_ref = journal['operations']['reverse80']['response']['reversal']['payment_no']
    owner = login_session('FU1750', '9017532522')
    token = owner.headers['Authorization'].removeprefix('Bearer ')
    results = []
    def record(label, actual, expected):
        results.append({'label': label, 'actual': actual, 'expected': expected, 'pass': actual == expected})
        print(results[-1])
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={'width': 1920, 'height': 800})
        await page.add_init_script('localStorage.setItem("token",' + json.dumps(token) + ')')
        try:
            await page.goto(BASE_URL + '/ledgers')
            await page.get_by_test_id('ledgers-page').wait_for(state='visible')
            await page.get_by_test_id('ledger-date-btn').click(force=True)
            await page.get_by_role('button', name='All Time', exact=True).click(force=True)
            record('mouse date selection', await page.get_by_test_id('ledger-date-btn').inner_text(), 'All Time')
            if 'All Time' not in await page.get_by_test_id('ledger-date-btn').inner_text():
                await page.get_by_test_id('ledger-date-btn').click(force=True)
                await page.get_by_role('button', name='All Time', exact=True).focus()
                await page.get_by_role('button', name='All Time', exact=True).press('Enter')
            await page.get_by_test_id('ledger-party-select-trigger').click(force=True)
            await page.get_by_test_id('ledger-party-select-search').fill('B1LedgerSupplier')
            await page.get_by_test_id('ledger-party-select-option-' + supplier).click(force=True)
            await page.get_by_test_id('ref-btn-' + bill_ref).first.wait_for(state='visible')
            refs = page.get_by_test_id('ref-btn-' + bill_ref)
            await refs.first.click(force=True)
            await page.wait_for_timeout(400)
            record('single clicked row expands once', await page.get_by_test_id('detail-card-' + bill_ref).count(), 1)
            await refs.first.click(force=True)
            reverse = page.get_by_test_id('ref-btn-' + reverse_ref).locator('xpath=ancestor::tr')
            record('contra negative credit shown', await reverse.locator('td').nth(6).inner_text(), '-₹80')
            # Withholding is the other source effect carrying exactly the same bill reference.
            withholding_type = await refs.nth(1).locator('xpath=ancestor::tr').locator('td').nth(1).inner_text()
            record('withholding not labelled cash Payment', withholding_type.strip() != 'Payment', True)
            await page.get_by_test_id('ledger-date-btn').click(force=True)
            await page.get_by_role('button', name='This FY', exact=True).focus()
            await page.get_by_role('button', name='This FY', exact=True).press('Enter')
            async with page.expect_response(lambda r: '/export/excel' in r.url) as info:
                await page.get_by_test_id('export-excel-btn').click(force=True)
            response = await info.value
            record('unapplied date does not change export', 'from_date=' in response.url, False)
            await page.get_by_test_id('ledger-date-btn').click(force=True)
            await page.get_by_role('button', name='Custom Range', exact=True).focus()
            await page.get_by_role('button', name='Custom Range', exact=True).press('Enter')
            await page.get_by_test_id('ledger-date-from').click(force=True)
            record('mouse date input remains mounted', await page.get_by_test_id('ledger-date-from').count(), 1)
            await page.set_viewport_size({'width': 390, 'height': 844})
            rect = await page.get_by_test_id('ledgers-page').bounding_box()
            record('mobile wrapper within viewport', rect['x'] >= 0 and rect['x'] + rect['width'] <= 390, True)
            await actual_response_race(page, supplier, record)
        except Exception as exc:
            results.append({'label': 'runner exception', 'actual': str(exc), 'expected': None, 'pass': False})
            print('FAIL:', exc)
        error_text = await page.evaluate('''() => {
            const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
            return errorElements.map(el => el.textContent).join(", ");
        }''')
        print('Found error message: ' + error_text if error_text else 'No error messages found on the page')
        (ROOT / 'ui_reproducer_results.json').write_text(json.dumps(results, indent=2))
        await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
async def run_test(page, output_dir, page_url):
    import io, zipfile, xml.etree.ElementTree as ET
    await page.set_viewport_size({"width":1920,"height":800})
    try:
        if await page.get_by_test_id('login-company-code').is_visible():
            await page.get_by_test_id('login-company-code').fill('FU1750')
            await page.get_by_test_id('login-phone').fill('9017532522')
            await page.get_by_test_id('login-submit').click(force=True)
            await page.wait_for_timeout(1000)
            await page.goto('https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/ledgers')
        await page.get_by_test_id('ledgers-page').wait_for(state='visible',timeout=15000)
        await page.get_by_test_id('ledger-date-btn').click(force=True)
        await page.get_by_role('button',name='Custom Range',exact=True).focus()
        await page.get_by_role('button',name='Custom Range',exact=True).press('Enter')
        print('CUSTOM date field exists before mouse:',await page.get_by_test_id('ledger-date-from').count())
        await page.get_by_test_id('ledger-date-from').click(force=True)
        print('CUSTOM date field exists after mouse:',await page.get_by_test_id('ledger-date-from').count())
        await page.get_by_test_id('ledger-date-btn').click(force=True)
        await page.get_by_test_id('ledger-date-from').fill('2026-01-01')
        await page.get_by_test_id('ledger-date-to').fill('2026-01-29')
        print('NATIVE date-input types:',await page.get_by_test_id('ledger-date-from').get_attribute('type'),await page.get_by_test_id('ledger-date-to').get_attribute('type'))
        await page.get_by_test_id('ledgers-title').click(force=True)
        await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
        await page.get_by_role('button',name='Full175 Site A',exact=True).click(force=True)
        await page.get_by_role('button',name='Done',exact=True).click(force=True)
        await page.get_by_test_id('ledger-party-select-trigger').click(force=True)
        await page.get_by_test_id('ledger-party-select-search').fill('B1LedgerSupplier')
        await page.wait_for_timeout(500)
        async with page.expect_response(lambda r:'/api/ledgers/9d91e929' in r.url and '/export/' not in r.url) as applied:
            await page.get_by_test_id('ledger-party-select-option-9d91e929-84a1-429c-928f-65b8086719d4').click(force=True)
        applied_response=await applied.value
        applied_data=await applied_response.json()
        await page.get_by_test_id('ledger-due-advance-amount').wait_for(state='visible',timeout=15000)
        print('APPLIED SITEA API:',applied_response.url,applied_data['summary'])
        print('APPLIED SITEA UI:',await page.get_by_test_id('ledger-due-advance-amount').inner_text())
        async with page.expect_response(lambda r:'/api/ledgers/' in r.url and '/export/excel' in r.url) as export:
            await page.get_by_test_id('export-excel-btn').click(force=True)
        x=await export.value
        blob=await x.body()
        z=zipfile.ZipFile(io.BytesIO(blob))
        ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        strings=[''.join(si.itertext()) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',ns)]
        rows=[]
        for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//m:row',ns):
            vals={}
            for c in row.findall('m:c',ns):
                v=c.find('m:v',ns)
                if v is not None: vals[c.attrib['r']]=strings[int(v.text)] if c.attrib.get('t')=='s' else v.text
            rows.append(vals)
        print('APPLIED EXCEL URL:',x.url,'LAST ROW:',rows[-1])
        async with page.expect_response(lambda r:'/api/ledgers/' in r.url and '/export/pdf' in r.url) as pdf:
            await page.get_by_test_id('export-pdf-btn').click(force=True)
        p=await pdf.value
        print('APPLIED PDF URL:',p.url,'STATUS:',p.status,'BYTES:',len(await p.body()))
        await page.get_by_test_id('ledger-sites').get_by_role('button').click(force=True)
        await page.get_by_role('button',name='All Sites',exact=True).click(force=True)
        await page.get_by_role('button',name='Full175 Site B',exact=True).click(force=True)
        await page.get_by_role('button',name='Done',exact=True).click(force=True)
        print('BEFORE apply B screen closing:',await page.get_by_test_id('ledger-due-advance-amount').inner_text())
        async with page.expect_response(lambda r:'/api/ledgers/' in r.url and '/export/' not in r.url) as scoped:
            await page.get_by_test_id('ledger-apply-btn').click(force=True)
        b=await scoped.value
        print('APPLIED SITEB API:',b.url,(await b.json())['summary'])
        await page.wait_for_timeout(400)
        print('APPLIED SITEB UI:',await page.get_by_test_id('ledger-due-advance-amount').inner_text())
        await page.set_viewport_size({"width":390,"height":844})
        await page.wait_for_timeout(200)
        await page.screenshot(path='/app/test_reports/batch1/ui_scope/automation_output/20261028_180608_12555ea93cfd/scoped_supplier_mobile.jpeg', type="jpeg", quality=40, full_page=False)
    except Exception as e:
        print('FAIL scope/custom/export test:',str(e))
    error_text = await page.evaluate('''() => {const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));return errorElements.map(el => el.textContent).join(", ");}''')
    print(f'Found error message: {error_text}' if error_text else 'No error messages found on the page')

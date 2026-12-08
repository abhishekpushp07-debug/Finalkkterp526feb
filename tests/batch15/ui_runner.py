import json
JS=open('/app/tests/batch15/ui_check.js').read()
AL=json.load(open('/app/tests/batch15/ui_alerts.json'))
B='https://kkt-construction-erp--0j3lwram.preview.emergentagent.com'
async def run(page, R, phone='9017532522', shots=False, prefix=''):
    errs=[]; caps={}
    page.on("pageerror", lambda e: errs.append(str(e)))
    async def onresp(r):
        u=r.url
        if ('/api/reports/' in u or '/api/simple-reports/' in u) and r.request.method=='GET':
            try:
                j=await r.json()
                if isinstance(j,dict) and j.get('sections'): caps[u.split('?')[0].split('/api/')[1]]=j
            except Exception: pass
    page.on("response", onresp)
    await page.goto(B+'/login')
    await page.fill('[data-testid="login-company-code"]','FU1750')
    await page.fill('[data-testid="login-phone"]',phone)
    await page.click('[data-testid="login-submit"]')
    await page.wait_for_url('**/dashboard', timeout=40000)
    out={}
    for code,url,ep in R:
        caps.pop(ep,None)
        await page.goto(B+url)
        try:
            await page.wait_for_selector('[data-testid="register-report-view"]', timeout=45000)
        except Exception:
            print(code,'NO register view', page.url); await page.screenshot(path=f".screenshots/{prefix}{code}_fail.jpg", quality=40); continue
        for _ in range(30):
            if ep in caps: break
            await page.wait_for_timeout(500)
        if ep not in caps: print(code,'no captured payload', list(caps)); continue
        d=caps[ep]; out[code]=d
        await page.wait_for_timeout(500)
        await page.add_script_tag(content=JS)
        await page.evaluate("s => { window.__p = JSON.parse(s); }", json.dumps({'d': d, 'a': AL.get(d.get('report_name'),{})}))
        res=await page.evaluate("() => window.__b15check(window.__p.d, window.__p.a)")
        print(f"== {code} {d.get('report_name')} view={res['view']} raw={res['raw']} overflow={res['overflow']}")
        print("  tables", res['tables']); print("  alerts", res['alerts']); print("  totals", res['totals'][:6])
        print("  PROBLEMS", res['problems'] or 'none')
        sb=await page.evaluate("() => (document.querySelector('[data-testid=\"register-report-view\"]').innerText.match(/Site B/g)||[]).length")
        print("  SiteB mentions in view:", sb, " apiSiteB:", json.dumps(d).count('Site B'))
        if shots: await page.screenshot(path=f".screenshots/{prefix}{code}.jpg", quality=40, full_page=False)
    print("pageerrors", errs)
    return out

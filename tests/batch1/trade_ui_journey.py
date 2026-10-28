"""Resumable real UI trade journeys; no app/DB edits, no repeated uncertain writes."""
import asyncio
import hashlib
import io
import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from playwright.async_api import async_playwright
from openpyxl import load_workbook
from pypdf import PdfReader
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session

ROOT=Path('/app/test_reports/batch1')
FILE=ROOT/'trade_ui_journey.json'
OUT=ROOT/'trade_ui191'; OUT.mkdir(exist_ok=True)
FIX=json.loads(Path('/app/test_reports/full175/manifest.json').read_text())
OLD=json.loads((ROOT/'trade_journey.json').read_text())
A=FIX['masters']['F175A']['id']; B=FIX['masters']['F175B']['id']
KINDS=['labour_contractor','subcontractor']
J=json.loads(FILE.read_text()) if FILE.exists() else {'operations':{},'checks':[],'requests':[],'parties':{},'blockers':[], 'plan':{'bank_master_initial':0,'dated_opening':500,'proposed_bill_amounts':[41.23,53.47],'retention_each':40,'tax_each':7,'proposed_complete_bank':311.30,'service_UI_constraint':'SmartItemSelector only accepts material master; no native free-text service entry. Do not fabricate physical purchases. Reproduce rejection then stop service branch.','opening_only_bank_if_bills_blocked':406,'opening_payment_split_each':[20.01,19.99],'dates':{'bank':'2026-04-01','retention':'2026-04-02','tax':'2026-04-03','bill':'2026-04-10','release':'2026-04-11','partial':'2026-04-12','full':'2026-04-13','remit':'2026-04-14'}}}

def save():
    t=FILE.with_suffix('.tmp'); t.write_text(json.dumps(J,indent=2,default=str)); t.replace(FILE)

def check(label,actual,expected=True):
    ok=actual==expected; J['checks'].append({'label':label,'actual':actual,'expected':expected,'pass':ok});save()
    print(('PASS ' if ok else 'FAIL ')+label+': '+str(actual),flush=True)
    return ok

def session(phone=None):return login_session('FU1750',phone or FIX['company']['owner_phone'])

def req(s,method,path,body=None,params=None,key=None):
    if method!='GET':
        assert key
        if key in J['operations']:
            op=J['operations'][key]; assert 'status' in op,'Uncertain operation; reconcile, never repost'
            assert op['request']==body and op['path']==path
            return op['status'],op['response']
        J['operations'][key]={'method':method,'path':path,'request':body,'started_at':datetime.now(timezone.utc).isoformat(),'origin':'real_API_master_only'};save()
    r=s.request(method,BASE_URL+path,json=body,params=params,headers={'Idempotency-Key':'B1TradeUi-'+key} if key else None,timeout=120)
    data=r.json() if 'json' in r.headers.get('content-type','') else r.content
    J['requests'].append({'method':method,'path':path,'params':params,'request':body,'status':r.status_code,'response':data if isinstance(data,(dict,list)) else {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}})
    if key:J['operations'][key].update(status=r.status_code,response=data)
    save(); return r.status_code,data

def read(s,path,params=None):
    status,data=req(s,'GET',path,params=params);assert status==200,(path,status,data);return data

def write(s,key,path,body):
    status,data=req(s,'POST',path,body,key=key);assert status==200,(path,status,data);return data

def bank(s,bid=None):return read(s,'/api/reports/bank-book',{'bank_account_id':bid or J['bank_id'],'from_date':'2026-04-01','to_date':'2026-04-30'})['banks'][0]['closing_balance']

def setup():
    s=session(); save()
    J.setdefault('preserved_supplier_sha',hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest());save()
    if 'bank_id' not in J:
        existing=read(s,'/api/bank-accounts',{'limit':500})['accounts'];assert not any(b['bank_name']=='B1TradeUi Bank' for b in existing),'Unjournalled fixture exists: reconcile'
        J['bank_id']=write(s,'bank-create','/api/bank-accounts',{'bank_name':'B1TradeUi Bank','account_name':'B1TradeUi','account_no':'175191001','ifsc_code':'SBIN0001750','opening_balance':0,'opening_balance_date':'2026-04-01'})['account']['id'];save()
        check('new bank master funded0',bank(s),0)
    oid=write(s,'bank-opening','/api/opening-balances',{'kind':'bank','entity_id':J['bank_id'],'effective_date':'2026-04-01','amount':500,'direction':'credit','reference':'B1TradeUi bank opening500','notes':'TEST isolated dated opening, not income or funding payment'})['entry']['id']
    write(s,'bank-post',f'/api/opening-balances/{oid}/post',{'confirmed':True});J['bank_opening_id']=oid;save()
    for kind in KINDS:
        pid=write(s,kind+'-party','/api/parties',{'name':'B1TradeUi '+kind,'code':'B1UI'+kind.upper(),'party_type':kind,'assigned_site_id':A,'opening_balance':0,'opening_balance_type':'cr'})['party']['id'];J['parties'][kind]=pid;save()
        for typ,amount,date in [('supplier_retention',40,'2026-04-02'),('supplier_tax',7,'2026-04-03')]:
            key=kind+'-'+typ
            oid=write(s,key,'/api/opening-balances',{'kind':typ,'entity_id':pid,'site_id':A,'effective_date':date,'amount':amount,'direction':'credit','reference':'B1TradeUi '+kind+' '+typ,'notes':'TEST native carry-forward liability, no invented earned work'})['entry']['id']
            write(s,key+'-post',f'/api/opening-balances/{oid}/post',{'confirmed':True})
            write(s,key+'-verify',f'/api/opening-balances/{oid}/verify',{})
    check('specialised opening posts no cash',bank(s),500)

async def layout(page,label):
    await page.mouse.move(1,1);await page.wait_for_timeout(250)
    over=await page.evaluate("""() => Array.from(document.querySelectorAll('[data-testid]')).filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&(r.x<-1||r.right>innerWidth+1)&&!e.closest('[role=tooltip]')}).map(e=>({id:e.dataset.testid,x:e.getBoundingClientRect().x,right:e.getBoundingClientRect().right}))""")
    check(label+' element overflow',over,[]);check(label+' page overflow',await page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    await page.screenshot(path=str(OUT/(label+'.jpeg')),quality=40,full_page=False)

async def select(page,trigger,text=None,option=None):
    await page.get_by_test_id(trigger).click(force=True);await page.wait_for_timeout(200)
    if option:await page.get_by_test_id(option).click(force=True)
    else:await page.get_by_role('option',name=text,exact=True).click(force=True)

async def context(browser,s):
    c=await browser.new_context(viewport={'width':1920,'height':800},accept_downloads=True)
    await c.add_init_script('localStorage.setItem("token",'+json.dumps(s.headers['Authorization'].removeprefix('Bearer '))+')')
    return c

async def post_ui(page,key,path,button,expected=200):
    assert key not in J['operations'],'Existing UI operation must be resumed, not reposted'
    J['operations'][key]={'path':path,'method':'POST','origin':'actual_UI_form','started_at':datetime.now(timezone.utc).isoformat()};save()
    async with page.expect_response(lambda r:r.request.method=='POST' and r.url.split('?')[0]==BASE_URL+path,timeout=20000) as response:
        await page.get_by_test_id(button).click(force=True)
    r=await response.value;data=await r.json()
    J['operations'][key].update(request=r.request.post_data_json,status=r.status,response=data);save()
    check(key+' HTTP',r.status,expected)
    if r.status!=expected:raise RuntimeError(str(data))
    return data

async def old_fixes(browser,s):
    c=await context(browser,s);page=await c.new_page()
    for kind in KINDS:
        try:
            pid=OLD['parties'][kind];contra=OLD['operations'][kind+'-refund']['response']['reversal'];original=OLD['operations'][kind+'-held-paid']['response']['payment']
            for width,height,variant in [(1920,800,'desktop'),(390,844,'mobile')]:
                await page.set_viewport_size({'width':width,'height':height});await page.goto(BASE_URL+'/ledgers');await page.get_by_test_id('ledgers-page').wait_for()
                await select(page,'ledger-date-btn',option='ledger-date-preset-all')
                await page.get_by_test_id('ledger-party-select-trigger').click(force=True);await page.get_by_test_id('ledger-party-select-search').fill('B1TradeJourney '+kind)
                await page.get_by_test_id('ledger-party-select-option-'+pid).click(force=True)
                row='payment:'+contra['id']+':payment_reversal'
                await page.get_by_test_id(('ledger-mobile-ref-' if width==390 else 'ledger-ref-')+row).click(force=True)
                await page.get_by_test_id('ledger-reversed-payment-'+row).wait_for()
                check(kind+' '+variant+' reversal original href',await page.get_by_test_id('ledger-reversed-payment-'+row).get_attribute('href'),'/payments/'+original['id'])
                async with page.expect_popup() as pop:await page.get_by_test_id('ledger-reversed-payment-'+row).click(force=True)
                src=await pop.value;await src.get_by_test_id('payment-bank-name').wait_for();await src.set_viewport_size({'width':width,'height':height})
                check(kind+' '+variant+' original bank',await src.get_by_test_id('payment-bank-name').inner_text(),'B1TradeJourney Bank')
                check(kind+' '+variant+' original money',await src.get_by_test_id('payment-amount').inner_text(),f'₹{original["amount"]:.2f}')
                check(kind+' '+variant+' original date',await src.get_by_test_id('payment-date').inner_text(),'16 Mar 2026')
                check(kind+' '+variant+' original party',await src.get_by_test_id('payment-party-name').inner_text(),'B1TradeJourney '+kind)
                check(kind+' '+variant+' original site',await src.get_by_test_id('payment-site-name').inner_text(),FIX['masters']['F175A']['name'])
                await layout(src,kind+'_'+variant+'_fixed_source');await src.close()
                check(kind+' '+variant+' return ledger intact',await page.get_by_test_id('ledger-reversed-payment-'+row).is_visible())
                await layout(page,kind+'_'+variant+'_lineage')
        except Exception as e:J['blockers'].append({'branch':'fix_UI','kind':kind,'error':str(e)});save();print('BLOCKED fixes',e,flush=True)
    await c.close()

async def service_bills(browser,s):
    c=await context(browser,s);page=await c.new_page()
    for kind,amount,label in [('labour_contractor',41.23,'Labour Bill'),('subcontractor',53.47,'Subcontractor Bill')]:
        key=kind+'-service-bill-UI'
        if key in J['operations']:continue
        try:
            await page.goto(BASE_URL+'/bills/new');await page.get_by_test_id('bill-form-page').wait_for()
            await select(page,'bill-type',label);await page.get_by_test_id('bill-date').fill('2026-04-10')
            await select(page,'bill-site',FIX['masters']['F175A']['name'])
            # SmartPartySelector ignores caller data-testid: use exact actual visible text, no app edits.
            await page.get_by_text('Search '+kind.replace('_',' ')+'...',exact=True).click(force=True)
            await page.get_by_placeholder('Type to search...',exact=True).fill('B1TradeUi '+kind)
            await page.get_by_text('B1TradeUi '+kind,exact=True).click(force=True)
            await page.get_by_test_id('bill-remarks').fill('TEST B1TradeUi '+kind+' service liability only, no material receipt')
            await page.get_by_test_id('line-rate-0').fill(str(amount))
            item=page.locator('[data-testid^="smart-item-"][role="combobox"]').first
            tid=await item.get_attribute('data-testid');await page.get_by_test_id(tid).click(force=True)
            await page.get_by_test_id(tid+'-search').fill('TEST B1TradeUi nonphysical service')
            await page.get_by_text('No items found',exact=True).wait_for();await page.get_by_test_id('bill-remarks').click(force=True)
            check(kind+' no UI free-text service input',await page.locator('[data-testid="line-item-0"]').count(),0)
            await layout(page,kind+'_service_form_blocked')
            result=await post_ui(page,key,'/api/bills','submit-bill-btn',400)
            check(kind+' rejection explains missing service line',result['detail'],'Line 1: item_name is required')
            J['blockers'].append({'branch':'UI-native service bill','kind':kind,'request_receipt':key,'issue':'No free-text service line or track_inventory control; master selection implies physical stock. Real UI submit400 item_name required. No API fallback.'});save()
            check(kind+' failed UI bill no cash',bank(s),500)
        except Exception as e:J['blockers'].append({'branch':'UI-native service bill','kind':kind,'error':str(e)});save();print('BLOCKED service',e,flush=True)
    await c.close()

async def opening_ui(page,kind,typ,action,value,date):
    oid=J['operations'][kind+'-'+typ]['response']['entry']['id'];key=kind+'-'+typ+'-'+action+'-UI'
    if key in J['operations']:
        assert J['operations'][key].get('status')==200;return
    await page.goto(BASE_URL+'/settings/opening-balances?source_id='+oid)
    await page.get_by_test_id('opening-review-date').wait_for();await page.get_by_test_id('opening-settlement-action').select_option(action,force=True)
    for field,text in [('date',date),('amount',str(value)),('reference','B1TradeUi '+action+' '+kind),('reason','TEST native opening '+action+' '+kind)]:await page.get_by_test_id('opening-settlement-'+field).fill(text)
    if action!='release':
        await page.get_by_test_id('opening-settlement-bank-search').fill('B1TradeUi Bank')
        await page.get_by_test_id('opening-settlement-bank-option-'+J['bank_id']).wait_for(state='attached')
        await page.get_by_test_id('opening-settlement-bank-select').select_option(J['bank_id'],force=True)
    await layout(page,kind+'_'+action+'_opening_form')
    await post_ui(page,key,f'/api/opening-balances/{oid}/settlements','opening-settlement-submit')
    await page.get_by_test_id('opening-settlement-amount').wait_for();await page.wait_for_timeout(300)

async def payment_ui(page,s,kind):
    key=kind+'-partial-payment-UI'
    if key in J['operations']:
        assert J['operations'][key].get('status')==200;pid=J['operations'][key]['response']['payment']['id']
    else:
        await page.goto(BASE_URL+'/payments/new');await page.get_by_test_id('payment-form-page').wait_for()
        await select(page,'payment-type',option='payment-type-option-supplier')
        await select(page,'payment-party-type',option='payment-party-type-option-'+kind)
        await select(page,'payment-site',option='payment-site-option-'+A)
        await page.get_by_test_id('payment-party-trigger').click(force=True);await page.get_by_test_id('payment-party-search').fill('B1TradeUi '+kind)
        await page.get_by_test_id('payment-party-option-'+J['parties'][kind]).click(force=True)
        await page.get_by_test_id('payment-date').fill('2026-04-12')
        await select(page,'payment-bank',option='payment-bank-option-'+J['bank_id'])
        await page.get_by_test_id('payment-amount').fill('20.01')
        await page.get_by_test_id('payment-reference').fill('B1TradeUi '+kind+' partial20.01')
        await page.get_by_test_id('payment-remarks').fill('TEST B1TradeUi partial retention settlement, apply from detail')
        await layout(page,kind+'_payment_form')
        result=await post_ui(page,key,'/api/payments','submit-payment-btn');pid=result['payment']['id']
        await page.wait_for_url('**/payments')
    oid=J['operations'][kind+'-supplier_retention']['response']['entry']['id']
    key=kind+'-partial-allocation-UI'
    if key not in J['operations']:
        await page.goto(BASE_URL+'/payments/'+pid);await page.get_by_test_id('payment-bank-name').wait_for()
        check(kind+' saved generic payment bank',await page.get_by_test_id('payment-bank-name').inner_text(),'B1TradeUi Bank')
        await page.get_by_test_id('settlement-allocate-'+oid).fill('20.01')
        await page.get_by_test_id('allocation-reason').fill('TEST apply partial payment to released opening')
        path=f'/api/supplier-settlements/payments/{pid}/allocations'
        J['operations'][key]={'path':path,'method':'PUT','origin':'actual_UI_form'};save()
        before=bank(s)
        async with page.expect_response(lambda r:r.request.method=='PUT' and r.url==BASE_URL+path) as response:await page.get_by_test_id('settlement-save-button').click(force=True)
        r=await response.value;data=await r.json();J['operations'][key].update(request=r.request.post_data_json,status=r.status,response=data);save()
        check(kind+' apply allocation status',r.status,200);assert r.status==200,data
        check(kind+' apply allocation no second cash',bank(s),before)
    p=read(s,'/api/payments/'+pid)['payment'];check(kind+' source amount20.01',p['amount'],20.01)
    check(kind+' exact partial native allocation',[(a['bill_id'],a['amount']) for a in p['allocations']],[(oid,20.01)])

async def openings(browser,s):
    c=await context(browser,s);page=await c.new_page()
    for kind in KINDS:
        try:
            await opening_ui(page,kind,'supplier_retention','release',40,'2026-04-11')
            await payment_ui(page,s,kind)
            await opening_ui(page,kind,'supplier_retention','pay',19.99,'2026-04-13')
            await opening_ui(page,kind,'supplier_tax','remit',7,'2026-04-14')
        except Exception as e:J['blockers'].append({'branch':'opening/payment UI','kind':kind,'error':str(e)});save();print('BLOCKED opening',kind,e,flush=True)
    await c.close()

async def independent_remaining(browser,s):
    # Preserve failure: no API fallback for missing UI allocation, no replay of either saved payment.
    J.setdefault('allocation_blocked_branch_plan',{'generic_cash_each':20.01,'unapplied_each':20.01,'native_opening_partial_pay_each':19.99,'retention_outstanding_each':20.01,'tax_remit_each':7,'bank_expected':406,'interpretation':'Net0 does NOT mean fully applied. UI allocation missing; generic cash stays gross unallocated against remaining opening liability.'});save()
    c=await context(browser,s);page=await c.new_page()
    for kind in KINDS:
        pid=J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
        await page.goto(BASE_URL+'/payments/'+pid);await page.get_by_test_id('payment-bank-name').wait_for()
        check(kind+' contractor allocation panel missing',await page.get_by_test_id('supplier-settlement-panel').count(),0)
        J['blockers'].append({'branch':'partial/full applied allocations','kind':kind,'source_id':pid,'issue':'PaymentDetailPage supplier-only guard hides SupplierSettlementPanel for contractors. Generic20.01 saved, stays unapplied. No allocation API fallback.'});save()
        for width,height,label in [(1920,800,'desktop'),(390,844,'mobile')]:
            await page.set_viewport_size({'width':width,'height':height});await layout(page,kind+'_'+label+'_unapplied_source')
            check(kind+' '+label+' saved paise source',await page.get_by_test_id('payment-amount').inner_text(),'₹20.01')
        await page.set_viewport_size({'width':1920,'height':800})
        try:
            await opening_ui(page,kind,'supplier_retention','pay',19.99,'2026-04-13')
            await opening_ui(page,kind,'supplier_tax','remit',7,'2026-04-14')
        except Exception as e:J['blockers'].append({'branch':'independent native opening settlement','kind':kind,'error':str(e)});save();print('BLOCKED independent opening',e,flush=True)
    await c.close()

async def attachment(browser,s):
    # One genuinely labelled support document, never a fake historical invoice.
    from reportlab.pdfgen import canvas
    path=OUT/'TEST_B1TradeUi_support.pdf'
    if not path.exists():
        pdf=canvas.Canvas(str(path));pdf.drawString(40,800,'TEST B1TradeUi support PDF - preview verification only');pdf.drawString(40,775,'Not an invoice, not evidence of measured earned work.');pdf.save()
    kind=KINDS[0];pid=J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
    c=await context(browser,s);page=await c.new_page();await page.goto(BASE_URL+'/payments/'+pid);await page.get_by_test_id('payment-amount').wait_for()
    key='TEST-support-upload-UI'
    if key not in J['operations']:
        path_api='/api/payments/'+pid+'/attachments'
        J['operations'][key]={'method':'POST','path':path_api,'origin':'actual_UI_file_input','filename':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()};save()
        async with page.expect_response(lambda r:r.request.method=='POST' and r.url==BASE_URL+path_api,timeout=90000) as resp:
            await page.get_by_test_id('attachment-input').set_input_files(str(path))
        r=await resp.value;data=await r.json();J['operations'][key].update(status=r.status,response=data);save();print('ATTACHMENT',r.status,data,flush=True)
    op=J['operations'][key]
    if op['status']!=200:
        J['blockers'].append({'branch':'attachment viewing/download/access','status':op['status'],'response':op['response'],'issue':'Real existing UI upload failed; no forged evidence or alternate storage.'});save();await layout(page,'attachment_upload_blocked');await c.close();return
    att=op['response']['attachment'];await page.get_by_test_id('download-attachment-'+att['filename']).wait_for()
    async with page.expect_download() as dl:await page.get_by_test_id('download-attachment-'+att['filename']).click(force=True)
    d=await dl.value;target=OUT/'TEST_support_download.pdf';await d.save_as(str(target))
    check('support PDF actual downloaded content hash',hashlib.sha256(target.read_bytes()).hexdigest(),op['sha256'])
    check('support PDF content view', 'Not an invoice' in ''.join(p.extract_text() or '' for p in PdfReader(str(target)).pages))
    for phone,expected in [('9017532602',200),('9017532603',403)]:
        actor=session(phone);status,blob=req(actor,'GET',att['path'].replace('/uploads/','/api/files/'));check('support attachment actor '+phone,status,expected)
    await c.close()

async def tax_only(browser,s):
    J.setdefault('native_pay_rejection_plan',{'opening_pay_status':400,'failed_pay_cash':0,'retention_payable_each':40,'generic_unapplied_each':20.01,'net_party_each':19.99,'tax_remit_each':7,'expected_bank':445.98,'equation':'500 - 2*20.01 - 2*7 =445.98; retention payments rejected, bills not created'});save()
    c=await context(browser,s);page=await c.new_page()
    for kind in KINDS:
        try:await opening_ui(page,kind,'supplier_tax','remit',7,'2026-04-14')
        except Exception as e:J['blockers'].append({'branch':'tax UI','kind':kind,'error':str(e)});save();print('BLOCKED tax',e,flush=True)
    await c.close()

async def ledger_select(page,pid,name):
    await page.goto(BASE_URL+'/ledgers');await page.get_by_test_id('ledgers-page').wait_for()
    await select(page,'ledger-date-btn',option='ledger-date-preset-all')
    await page.get_by_test_id('ledger-party-select-trigger').click(force=True);await page.get_by_test_id('ledger-party-select-search').fill(name)
    await page.get_by_test_id('ledger-party-select-option-'+pid).click(force=True);await page.get_by_test_id('ledger-party-name').wait_for()

async def owner_ledger(browser,s):
    c=await context(browser,s);page=await c.new_page()
    for kind in KINDS:
        pid=J['parties'][kind];await ledger_select(page,pid,'B1TradeUi '+kind)
        check(kind+' displayed liability19.99',await page.get_by_test_id('ledger-due-advance-amount').inner_text(),'₹19.99')
        check(kind+' ledger source proof displays19.99','19.99' in await page.get_by_test_id('ledger-balance-proof').inner_text())
        for width,height,label in [(1920,800,'desktop'),(390,844,'mobile')]:
            await page.set_viewport_size({'width':width,'height':height});await layout(page,kind+'_'+label+'_new_ledger')
            for typ in ['supplier_retention','supplier_tax']:
                oid=J['operations'][kind+'-'+typ]['response']['entry']['id'];row='opening:'+oid+':opening_supplier'
                await page.get_by_test_id(('ledger-mobile-ref-' if width==390 else 'ledger-ref-')+row).click(force=True)
                await page.get_by_test_id('ledger-detail-'+row+'-original-amount').wait_for()
                check(kind+' '+label+' '+typ+' original amount',await page.get_by_test_id('ledger-detail-'+row+'-original-amount').inner_text(),'₹40.00' if typ=='supplier_retention' else '₹7.00')
                async with page.expect_popup() as pop:await page.get_by_test_id('ledger-detail-open-'+row).click(force=True)
                src=await pop.value;await src.set_viewport_size({'width':width,'height':height});await src.get_by_test_id('opening-review-amount').wait_for()
                check(kind+' '+label+' '+typ+' native original ID',oid in src.url)
                check(kind+' '+label+' '+typ+' opening owns date',('2026-04-02' if typ=='supplier_retention' else '2026-04-03') in await src.get_by_test_id('opening-review-date').inner_text())
                await layout(src,kind+'_'+label+'_'+typ+'_original');await src.close()
                await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)
        await page.set_viewport_size({'width':1920,'height':800})
        for fmt,extension in [('excel','xlsx'),('pdf','pdf')]:
            async with page.expect_download() as download:await page.get_by_test_id('export-'+fmt+'-btn').click(force=True)
            dl=await download.value;await dl.save_as(str(OUT/(kind+'_actual_UI_export.'+extension)));check(kind+' '+fmt+' real export download',await dl.failure(),None)
    error_text=await page.evaluate("""() => {const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));return errorElements.map(el=>el.textContent).join(', ');} """)
    check('owner ledger remaining errors',error_text,'');await c.close()

async def actors(browser,s):
    before=bank(s)
    for phone in ['9017532602','9017532604']:
        actor=session(phone);c=await context(browser,actor);page=await c.new_page()
        for kind in KINDS:
            try:
                await ledger_select(page,OLD['parties'][kind],'B1TradeJourney '+kind)
                for width,height,label in [(1920,800,'desktop'),(390,844,'mobile')]:
                    await page.set_viewport_size({'width':width,'height':height})
                    ba=OLD['bills'][kind]['A'];bb=OLD['bills'][kind]['B'];row='bill:'+ba+':bill'
                    check(phone+' '+kind+' '+label+' excludes B row',await page.locator('[data-testid*="'+bb+'"]').count(),0)
                    await page.get_by_test_id(('ledger-mobile-ref-' if width==390 else 'ledger-ref-')+row).click(force=True)
                    await page.get_by_test_id('ledger-detail-'+row+'-original-amount').wait_for()
                    async with page.expect_popup() as pop:await page.get_by_test_id('ledger-detail-open-'+row).click(force=True)
                    src=await pop.value;await src.get_by_test_id('bill-total').wait_for()
                    check(phone+' '+kind+' '+label+' allowed A source',ba in src.url)
                    await src.close();await page.get_by_test_id('ledger-detail-close-'+row).click(force=True)
                    await layout(page,phone+'_'+kind+'_'+label+'_scoped_ledger')
                async with page.expect_response(lambda r:r.url==BASE_URL+'/api/bills/'+bb) as resp:await page.goto(BASE_URL+'/bills/'+bb)
                r=await resp.value;data=await r.json();J['requests'].append({'origin':'actual_actor_browser_source_navigation','phone':phone,'path':'/api/bills/'+bb,'status':r.status,'response':data});save()
                check(phone+' '+kind+' restricted B original HTTP',r.status,403)
                await page.get_by_test_id('bills-page').wait_for();check(phone+' '+kind+' denied bill content absent',await page.get_by_test_id('bill-total').count(),0)
            except Exception as e:J['blockers'].append({'branch':'actor browser','phone':phone,'kind':kind,'error':str(e)});save();print('BLOCKED actor',e,flush=True)
        await c.close()
    check('actor read/deny no bank change',bank(s),before)

async def main(mode):
    s=session()
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True)
        try:await {'fixes':old_fixes,'bills':service_bills,'openings':openings,'remaining':independent_remaining,'attachment':attachment,'tax':tax_only,'ledger':owner_ledger,'actors':actors}[mode](browser,s)
        finally:await browser.close();save()

if __name__=='__main__':
    if sys.argv[1]=='setup':setup()
    else:asyncio.run(main(sys.argv[1]))
"""B1TradeJourney native public-API journal. No app edits, reseed, cleanup or grant changes."""
import io
import json
import re
import hashlib
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
from openpyxl import load_workbook
from pypdf import PdfReader

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session

ROOT = Path('/app/test_reports/batch1')
FILE = ROOT / 'trade_journey.json'
FIX = json.loads(Path('/app/test_reports/full175/manifest.json').read_text())
M = FIX['masters']
A, B = M['F175A']['id'], M['F175B']['id']
J = json.loads(FILE.read_text()) if FILE.exists() else {'operations': {}, 'requests': [], 'checks': [], 'snapshots': {}, 'parties': {}, 'blockers': []}

def save():
    tmp = FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(J, indent=2, default=str)); tmp.replace(FILE)

def check(label, actual, expected, group='math'):
    J['checks'].append({'label': label, 'actual': actual, 'expected': expected, 'pass': actual == expected, 'group': group})
    save(); print(('PASS ' if actual == expected else 'FAIL ') + label + ': ' + str(actual), flush=True)

def request(s, method, path, body=None, params=None, key=None, replay=False):
    if method != 'GET':
        assert key
        old = J['operations'].get(key)
        if old:
            assert old['request'] == body and old['path'] == path, 'Resume input changed'
            assert 'status' in old, 'Uncertain write: reconcile before retry'
            if not replay: return old['status'], old['response']
        else:
            J['operations'][key] = {'method': method, 'path': path, 'request': body, 'idempotency_key': 'B1TradeJourney-' + key, 'started_at': datetime.now(timezone.utc).isoformat()}
            save()
    started = time.monotonic()
    r = s.request(method, BASE_URL + path, json=body, params=params, headers={'Idempotency-Key': 'B1TradeJourney-' + key} if key else None, timeout=120)
    elapsed = round(time.monotonic()-started, 3)
    is_json = 'json' in r.headers.get('content-type', '')
    data = r.json() if is_json else r.content
    record = {'method': method, 'path': path, 'params': params, 'request': body, 'key': key, 'status': r.status_code, 'seconds': elapsed, 'response': data if is_json else {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}, 'at': datetime.now(timezone.utc).isoformat()}
    J['requests'].append(record)
    if key and not replay:
        J['operations'][key].update(status=r.status_code, response=data)
    save()
    return r.status_code, data

def read(s, path, params=None):
    status, data = request(s, 'GET', path, params=params)
    assert status == 200, (path, status, data)
    return data

def write(s, key, path, body, expected=200, method='POST'):
    status, data = request(s, method, path, body, key=key)
    check(key+' status', status, expected, 'contract')
    if status != expected:
        J['blockers'].append({'key': key, 'status': status, 'response': data}); save()
        raise RuntimeError('Affected branch blocked: '+key)
    return data

def discover():
    s = login_session(FIX['company']['company_code'], FIX['company']['owner_phone'])
    for name in ('party-types', 'bill-types', 'payment-types'):
        J[name] = read(s, '/api/'+name)
        print(name, J[name], flush=True)
    J['original_supplier_journal_sha256'] = hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest()
    save()

def bank(s):
    data = read(s, '/api/reports/bank-book', {'bank_account_id': J['bank_id'], 'from_date': '2026-03-01', 'to_date': '2026-12-31'})
    return data['banks'][0]['closing_balance']

def stage(s, kind, label, cutoff, expected, site=A, frm=None, export=False):
    pid = J['parties'][kind]
    params = {'to_date': cutoff, 'include_links': 'true'}
    if site: params['site_ids'] = site
    if frm: params['from_date'] = frm
    data = read(s, '/api/ledgers/'+pid, params)
    J['snapshots'][kind+'_'+label] = {'params': params, 'expected_closing': expected, 'ledger': data}
    check(kind+' '+label+' closing', data['summary']['closing_balance'], expected)
    check(kind+' '+label+' missing history', data['missing_history'], [], 'rows')
    check(kind+' '+label+' proof sources', sorted(set(data['reconciliation'].get('source_ids', []))), sorted(set(e['entity_id'] for e in data['entries'])), 'proof')
    if export:
        for fmt, suffix in [('excel','xlsx'), ('pdf','pdf')]:
            status, blob = request(s, 'GET', f'/api/ledgers/{pid}/export/{fmt}', params=params)
            check(kind+' '+label+' '+fmt+' status', status, 200, 'export')
            if status != 200: continue
            (ROOT/f'trade_{kind}_{label}.{suffix}').write_bytes(blob)
            if fmt == 'excel':
                rows = list(load_workbook(io.BytesIO(blob), data_only=True).active.values)
                J['snapshots'][kind+'_'+label]['excel'] = rows
                closing = [r for r in rows if r[0] == 'closing_balance'][0][1]
                check(kind+' '+label+' Excel closing', closing, expected, 'export')
            else:
                text = '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(blob)).pages)
                J['snapshots'][kind+'_'+label]['pdf'] = text
                compact = re.sub(r'\s+', '', text)
                check(kind+' '+label+' PDF amount', 'closing_balance'+str(float(expected)) in compact, True, 'export')
    save(); return data

def journey():
    discover()
    s = login_session(FIX['company']['company_code'], FIX['company']['owner_phone'])
    active = {p['code'] for p in J['party-types']['party_types'] if p.get('is_active')}
    if 'labour' not in active:
        J['blockers'].append({'kind': 'labour', 'capability': 'Not an active native party kind; no credentials/master kind manufactured.'}); save()
    banks = read(s, '/api/bank-accounts', {'limit':500})['accounts']
    matches = [x for x in banks if x['bank_name'] == 'B1TradeJourney Bank']
    assert len(matches) <= 1
    if matches: J['bank_id'] = matches[0]['id']
    else:
        J['bank_id'] = write(s, 'bank-create', '/api/bank-accounts', {'bank_name':'B1TradeJourney Bank', 'account_name':'B1TradeJourney', 'account_no':'175190001', 'ifsc_code':'SBIN0001750', 'opening_balance':0, 'opening_balance_date':'2026-03-01'})['account']['id']
    save()
    ob = write(s, 'bank-opening', '/api/opening-balances', {'kind':'bank', 'entity_id':J['bank_id'], 'effective_date':'2026-03-01', 'amount':2000, 'direction':'credit', 'reference':'B1TradeJourney bank opening', 'notes':'Isolated dated opening; not historical cash'})['entry']['id']
    write(s, 'bank-opening-post', '/api/opening-balances/'+ob+'/post', {'confirmed':True})
    J['bank_opening_id'] = ob; save()
    for kind, op, gross, held, tax, second in [('labour_contractor',70,230,20,10,47),('subcontractor',90,310,30,15,63)]:
        if kind not in active: continue
        try:
            types = [t for t in J['bill-types']['bill_types'] if t.get('is_active') and t.get('party_type_code') == kind]
            ptypes = [t for t in J['payment-types']['payment_types'] if t.get('is_active') and t['code'] == 'supplier']
            assert len(types) == 1 and len(ptypes) == 1, (types,ptypes)
            bt, pt = types[0]['code'], ptypes[0]['code']
            J.setdefault('capabilities', {})[kind] = {'bill_type':bt,'payment_type':pt,'semantics':'Generic active supplier payment code; actual party_type identifies contractor; native handler forces liability_settlement. No direct cash expense assumed.'}
            parties = read(s, '/api/parties', {'search':'B1TradeJourney '+kind,'limit':200})['data']
            matches = [p for p in parties if p['name'] == 'B1TradeJourney '+kind]; assert len(matches) <= 1
            pid = matches[0]['id'] if matches else write(s, kind+'-party', '/api/parties', {'party_type':kind,'name':'B1TradeJourney '+kind,'code':'B1TRADE'+kind.upper(),'assigned_site_id':A,'opening_balance':0,'opening_balance_type':'cr'})['party']['id']
            J['parties'][kind] = pid; save()
            stage(s,kind,'zero','2026-03-04',0,export=True)
            oid = write(s,kind+'-opening','/api/opening-balances',{'kind':'party','entity_id':pid,'site_id':A,'effective_date':'2026-03-05','amount':op,'direction':'credit','reference':'B1TradeJourney '+kind,'notes':'Dated party liability; not earned service cost'})['entry']['id']
            write(s,kind+'-opening-post','/api/opening-balances/'+oid+'/post',{'confirmed':True})
            stage(s,kind,'opening','2026-03-05',op,export=True)
            stage(s,kind,'opening_excluded_B','2026-03-05',0,B)
            def bill(key,date,value,site,ret=0,withheld=0):
                payload={'bill_date':date,'bill_type':bt,'party_id':pid,'party_type':kind,'site_id':site,'line_items':[{'item_name':'B1TradeJourney native service','track_inventory':False,'quantity':1,'rate':value,'amount':value,'total_amount':value}],'subtotal':value,'grand_total':value,'retention_amount':ret,'withholding_amount':withheld,'remarks':'B1TradeJourney '+key}
                data=write(s,kind+'-'+key,'/api/bills',payload)['bill']
                fetched=read(s,'/api/bills/'+data['id'])['bill']
                check(kind+' '+key+' service not physical',fetched['line_items'][0]['track_inventory'],False,'sources')
                return data['id']
            def pay(key,date,value,bid=None,site=A,expected=200):
                payload={'payment_date':date,'payment_type':pt,'party_id':pid,'party_type':kind,'site_id':site,'bank_account_id':J['bank_id'],'is_cash':False,'amount':value,'reference_no':'B1TradeJourney '+kind+' '+key,'remarks':'B1TradeJourney '+key}
                if bid: payload['allocations']=[{'bill_id':bid,'amount':value,'allocation_date':date}]
                before=bank(s)
                data=write(s,kind+'-'+key,'/api/payments',payload,expected)
                if expected != 200:
                    check(kind+' '+key+' rejected no cash',bank(s),before,'cash'); return None
                p=data['payment']; fetched=read(s,'/api/payments/'+p['id'])['payment']
                check(kind+' '+key+' liability not expense',fetched['cost_basis'],'liability_settlement','sources')
                # Cash delta only applies to newly sent writes; resume needs source oracle below.
                return p
            pay('opening-allocated-rejected','2026-03-06',10,oid,expected=400)
            pay('opening-paid','2026-03-06',op)
            stage(s,kind,'opening_paid','2026-03-06',0)
            ba=bill('billA','2026-03-10',gross,A,held,tax)
            bb=bill('billB','2026-03-10',second,B)
            J.setdefault('bills',{})[kind]={'A':ba,'B':bb}; save()
            stage(s,kind,'billed','2026-03-10',gross-tax,export=True)
            pay('different-party','2026-03-11',1,FIX['sources']['bill']['id'],expected=400)
            pay('different-site','2026-03-11',1,bb,expected=409)
            pay('partial','2026-03-12',50,ba)
            stage(s,kind,'partial','2026-03-12',gross-tax-50)
            pay('current-full','2026-03-13',gross-tax-held-50,ba)
            stage(s,kind,'held','2026-03-13',held,export=True)
            def verify(key):
                data=write(s,kind+'-'+key+'-open',f'/api/checking/bills/{ba}/open',{'page_session_id':'B1TradeJourney '+kind+' '+key})
                if kind+'-'+key+'-verify' not in J['operations']: time.sleep(data['remaining_seconds']+1)
                write(s,kind+'-'+key+'-verify',f'/api/checking/bills/{ba}/verify',{'checked_status':'checked','checkbox_confirmed':True,'comment':'B1TradeJourney native review','request_id':'B1TradeJourney '+kind+' '+key})
            verify('release')
            write(s,kind+'-release',f'/api/supplier-settlements/bills/{ba}/retention',{'effective_date':'2026-03-14','amount':held,'reason':'B1TradeJourney release retention'})
            verify('tax')
            write(s,kind+'-tax',f'/api/supplier-settlements/bills/{ba}/withholding-remittances',{'effective_date':'2026-03-15','amount':tax,'reason':'B1TradeJourney remit tax','bank_account_id':J['bank_id'],'reference':'B1TradeJourney tax '+kind})
            p=pay('held-paid','2026-03-16',held,ba)
            stage(s,kind,'settledA','2026-03-16',0)
            write(s,kind+'-refund',f'/api/payments/{p["id"]}/reverse',{'reversal_date':'2026-03-17','reason':'B1TradeJourney native refund'})
            pay('same-day-repay','2026-03-17',held,ba)
            stage(s,kind,'same_day','2026-03-17',0,export=True)
            pay('siteB-paid','2026-03-18',second,bb,B)
            advance=pay('advance','2026-03-19',25)
            stage(s,kind,'advance','2026-03-19',-25)
            bc=bill('advance-bill','2026-03-20',25,A)
            payload=dict(J['operations'][kind+'-advance']['request'])
            payload.update(allocations=[{'bill_id':bc,'amount':25,'allocation_date':'2026-03-20'}], correction_reason='B1TradeJourney use existing advance')
            write(s,kind+'-advance-use','/api/payments/'+advance['id'],payload,method='PUT')
            stage(s,kind,'final','2026-03-20',0,None,export=True)
            stage(s,kind,'carry','2026-03-20',0,A,'2026-03-17',True)
        except Exception as exc:
            J['blockers'].append({'kind':kind,'exception':str(exc)});save();print('BLOCKED',kind,str(exc),flush=True)
    J['bank_final']=bank(s)
    check('supplier journal immutable',hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest(),J['original_supplier_journal_sha256'],'sources')
    save()

if __name__ == '__main__':
    {'discover':discover,'journey':journey}[sys.argv[1]]()
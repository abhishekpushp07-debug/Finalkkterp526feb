"""Supplier /ledgers fix verification only; GET requests and labelled in-memory units.

Original journey evidence is immutable. Expected effects derive from saved REQUESTS;
party openings are account positions, not allocatable AP invoices.
"""
import asyncio
import hashlib
import io
import json
import re
import sys
import os
import time
from pathlib import Path
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

sys.path[:0] = ['/app/backend/tests', '/app/backend']
from auth_session_helper import BASE_URL, login_session

ROOT = Path(os.environ.get('SUPPLIER_VERIFY_ROOT', '/app/test_reports/batch1/fix_verification'))
ROOT.mkdir(parents=True, exist_ok=True)
JP = Path('/app/test_reports/batch1/supplier_ledger_journey.json')
J = json.loads(JP.read_text())
M = json.loads(Path('/app/test_reports/full175/manifest.json').read_text())['masters']
A, B = M['F175A']['id'], M['F175B']['id']
EVIDENCE = {'scope': 'supplier only; GET-only public integration; SYNTHETIC units separately labelled', 'cases': {}, 'exports': {}, 'permissions': {}}

def cents(v):
    return int(Decimal(str(v)).quantize(Decimal('.01')) * 100)

def get(s, path, params=None, status=200):
    started = time.perf_counter()
    r = s.get(BASE_URL + path, params=params, timeout=120)
    EVIDENCE.setdefault('latency_receipts', []).append({'path':path,'params':params,'status':r.status_code,'seconds':round(time.perf_counter()-started,4)})
    assert r.status_code == status, (path, r.status_code, r.text[:500])
    d = r.json()
    if status != 200:
        assert isinstance(d.get('detail'), str) and d['detail']
    return d

def facts():
    """Include original openings, positive opposites for refunds, zero-cash audit rows."""
    out = []
    for op in J['operations'].values():
        if op.get('status_code') != 200 or not isinstance(op.get('response'), dict):
            continue
        q, r, path = op['request'], op['response'], op['path']
        if path == '/api/opening-balances':
            b = r['entry']
            out.append(dict(party_id=q['entity_id'], entity_id=b['id'], entity_type='opening',
                date=q['effective_date'], site_id=q['site_id'], debit=q['amount'], credit=0,
                type='opening_0' if q['kind'] == 'party' else 'opening_supplier'))
        elif path == '/api/bills':
            b = r['bill']
            row = dict(party_id=q['party_id'], entity_id=b['id'], entity_type='bill', date=q['bill_date'],
                site_id=q['site_id'], debit=q['grand_total'], credit=0, type='bill')
            out.append(row)
            if q.get('withholding_amount'):
                out.append({**row, 'type': 'withholding', 'debit': 0, 'credit': q['withholding_amount']})
        elif path == '/api/payments':
            p = r['payment']
            out.append(dict(party_id=q['party_id'], entity_id=p['id'], entity_type='payment', date=q['payment_date'],
                site_id=q['site_id'], debit=0, credit=q['amount'], type='payment'))
        elif path.startswith('/api/payments/') and path.endswith('/reverse'):
            p = r['reversal']
            out.append(dict(party_id=p['party_id'], entity_id=p['id'], entity_type='payment', date=q['reversal_date'],
                site_id=p['site_id'], debit=-p['amount'], credit=0, type='payment_reversal'))
        elif 'event' in r or 'remittance' in r:
            p = r.get('event', r.get('remittance'))
            opening = p['bill_id'] == J['retention_opening_id']
            out.append(dict(party_id=p['party_id'], entity_id=p['bill_id'], entity_type='opening' if opening else 'bill',
                date=q.get('effective_date', q.get('date')), site_id=p['site_id'], debit=0, credit=0,
                type='tax_remittance' if 'remittance' in r else 'retention_release', effect_amount=q['amount'], event_id=p['id']))
    return out

FACTS = facts()

def oracle(pid, params):
    rows = [f for f in FACTS if f['party_id'] == pid and (not params.get('site_ids') or f['site_id'] in params['site_ids'].split(','))
        and (not params.get('to_date') or f['date'] <= params['to_date'])]
    opening = sum(cents(f['debit']) - cents(f['credit']) for f in rows if params.get('from_date') and f['date'] < params['from_date'])
    rows = [f for f in rows if not params.get('from_date') or f['date'] >= params['from_date']]
    debit, credit = sum(cents(f['debit']) for f in rows), sum(cents(f['credit']) for f in rows)
    return rows, (opening, debit, credit, opening + debit - credit)

def verify(data, pid, params):
    rows, totals = oracle(pid, params)
    assert tuple(cents(data['summary'][k]) for k in ('opening_balance','total_debit','total_credit','closing_balance')) == totals
    assert data['party']['id'] == pid
    assert data['total_entries'] == len(rows)
    assert data['entries_complete'] is True
    actual = data['entries']
    assert len({r['row_id'] for r in actual}) == len(actual)
    key = lambda r: (r['entity_id'], r['type'], r.get('event_id', ''))
    assert sorted(map(key, actual)) == sorted(map(key, rows))
    expected = {key(r): r for r in rows}
    running = totals[0]
    for r in actual:
        f = expected[key(r)]
        for field in ('date','site_id','entity_type','debit','credit','effect_amount'):
            if field in f:
                assert r[field] == f[field], (field, r, f)
        running += cents(f['debit']) - cents(f['credit'])
        assert cents(r['balance']) == running
    assert running == totals[3]
    assert cents(data['summary']['due_amount']) == max(0, running)
    assert cents(data['summary']['advance_amount']) == max(0, -running)
    cash = sum(cents(f['credit']) - cents(f['debit']) for f in rows if f['entity_type'] == 'payment')
    assert cents(data['summary']['cash_paid_net']) == cash

@pytest.fixture(scope='module')
def owner():
    s = login_session('FU1750', '9017532522')
    before = get(s, '/api/reports/bank-book', {'bank_account_id': M['treasury_bank']['id'], 'from_date':'2026-01-01','to_date':'2026-12-31'})
    digest = hashlib.sha256(JP.read_bytes()).hexdigest()
    yield s
    after = get(s, '/api/reports/bank-book', {'bank_account_id': M['treasury_bank']['id'], 'from_date':'2026-01-01','to_date':'2026-12-31'})
    assert after == before, 'Read-only verification changed bank projection'
    assert hashlib.sha256(JP.read_bytes()).hexdigest() == digest
    EVIDENCE['bank_before_after'] = before
    (ROOT/'current_assertions.json').write_text(json.dumps(EVIDENCE, indent=2))

def test_native_all_cutoffs_and_carry(owner):
    for pid in (J['supplier_id'], J['retention_supplier_id']):
        dates = sorted({'2026-01-04', *[r['date'] for r in FACTS if r['party_id'] == pid]})
        for site in (A, B, None):
            for cutoff in dates:
                params = {'to_date':cutoff, **({'site_ids':site} if site else {})}
                data = get(owner, '/api/ledgers/'+pid, params)
                label = f'{pid}/{site}/{cutoff}'
                EVIDENCE['cases'][label] = {'params':params,'response':data,'expected_cents':oracle(pid,params)[1]}
                verify(data,pid,params)
                # Cutoff equality must remain invariant with a prior-period carry.
                params['from_date'] = cutoff
                carry = get(owner, '/api/ledgers/'+pid, params)
                verify(carry,pid,params)
                assert carry['summary']['closing_balance'] == data['summary']['closing_balance']

def test_site_metadata_and_snapshot_totals(owner):
    pid = J['supplier_id']
    b = get(owner,'/api/ledgers/'+pid,{'site_ids':B,'to_date':'2026-01-29'})
    assert b['party']['opening_balance'] == 0
    assert (b['summary']['closing_balance'], b['summary']['payable_now'], b['summary']['unapplied_advance']) == (50,50,0)
    a = get(owner,'/api/ledgers/'+pid,{'site_ids':A,'to_date':'2026-01-29'})
    c = get(owner,'/api/ledgers/'+pid,{'to_date':'2026-01-29'})
    assert a['summary']['closing_balance'] == 70
    assert c['summary']['closing_balance'] == 120
    for key in ('held_retention','withholding_due','cash_paid_net','payable_now','unapplied_advance'):
        assert cents(c['summary'][key]) == cents(a['summary'][key])+cents(b['summary'][key])

def test_retention_and_tax_separate_native_positions(owner):
    expected = {'2026-01-20':(90,20,70,10),'2026-01-25':(90,10,80,10),'2026-01-26':(10,10,0,10),
        '2026-01-27':(10,10,0,0),'2026-01-28':(90,10,80,0),'2026-01-29':(10,10,0,0),'2026-01-31':(0,0,0,0)}
    for cutoff, values in expected.items():
        p = get(owner,'/api/supplier-settlements/bills/'+J['bill_a']+'/position',{'as_of':cutoff})['position']
        assert tuple(p[k] for k in ('outstanding_amount','retention_held','payable_now','withholding_due')) == values
        d = get(owner,'/api/ledgers/'+J['supplier_id'], {'site_ids':A,'to_date':cutoff})
        assert (d['summary']['held_retention'],d['summary']['withholding_due']) == (values[1],values[3])
    p = get(owner,'/api/opening-balances/'+J['retention_opening_id']+'/position',{'as_of':'2026-01-30'})
    assert tuple(p[k] for k in ('outstanding_amount','retention_held','payable_now')) == (0,0,0)

def parse_excel(blob):
    rows = list(load_workbook(io.BytesIO(blob),data_only=True).active.values)
    sections = {}
    i = 0
    while i < len(rows):
        if rows[i][0] and all(v is None for v in rows[i][1:]) and i+1 < len(rows) and rows[i+1][0]:
            name = rows[i][0]
            columns = [v for v in rows[i+1] if v is not None]
            body = []
            i += 2
            while i < len(rows) and any(v is not None for v in rows[i]):
                body.append(dict(zip(columns, rows[i][:len(columns)])))
                i += 1
            sections[name] = body
        i += 1
    return sections

def pdf_sections(blob):
    text = '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(blob)).pages)
    # Paragraphs wrap long source UUIDs; remove whitespace for identity checks.
    return text, re.sub(r'\s+', '', text)

def test_excel_pdf_every_native_phase_full_amounts_filters(owner):
    # Each original phase, including zero/preopening, specialised close and existing supplier.
    for label, snap in J['snapshots'].items():
        if not label.startswith('native_'):
            continue
        pid, params = snap['party_id'], snap['request']
        data = get(owner,'/api/ledgers/'+pid,params)
        blobs = {}
        for fmt in ('excel','pdf'):
            started = time.perf_counter()
            r = owner.get(BASE_URL+f'/api/ledgers/{pid}/export/{fmt}',params=params,timeout=120)
            EVIDENCE.setdefault('latency_receipts', []).append({'path':f'/api/ledgers/{pid}/export/{fmt}','params':params,'status':r.status_code,'seconds':round(time.perf_counter()-started,4)})
            assert r.status_code == 200, (label,fmt,r.status_code,r.text[:200])
            blobs[fmt] = r.content
            (ROOT/(label+('.xlsx' if fmt=='excel' else '.pdf'))).write_bytes(r.content)
        sections = parse_excel(blobs['excel'])
        summary = {r['field']:r['value'] for r in sections['Summary']}
        assert summary == data['summary'], (label,summary,data['summary'])
        assert len(sections.get('Entries',[])) == len(data['entries'])
        for x,r in zip(sections.get('Entries',[]),data['entries']):
            for field,value in r.items():
                # XLSX/openpyxl represents written empty strings as blank cells.
                expected = json.dumps(value,ensure_ascii=False,default=str) if isinstance(value,(dict,list)) else None if value == '' else value
                assert x[field] == expected, (label,field,x[field],value)
        filters = {r['field']:r['value'] for r in sections['Filters']}
        assert filters.get('to_date') == params.get('to_date')
        assert filters.get('from_date') == params.get('from_date')
        if params.get('site_ids'):
            # export_payload recursively emits list filters as their own section.
            assert [r['value'] for r in sections['Site Ids']] == params['site_ids'].split(',')
        text, compact = pdf_sections(blobs['pdf'])
        assert 'Reconciliation' in text
        for field,value in data['summary'].items():
            assert re.sub(r'\s+','',f'{field}{value}') in compact, (label,field,value)
        for field,value in data['filters_applied'].items():
            if value is not None:
                if isinstance(value,list) and value:
                    assert field.replace('_',' ').title().replace(' ','') in compact
                    assert all(str(v) in compact for v in value)
                elif not isinstance(value,list):
                    assert re.sub(r'\s+','',field+str(value)) in compact, (label,field,value)
        # Grouped PDF tables repeat row_id and preserve each financial value separately.
        for row in data['entries']:
            assert row['row_id'] in compact
            assert row['entity_id'] in compact
            assert re.sub(r'\s+','',row['ref_no']) in compact
            for field in ('debit','credit','balance'):
                group = re.search(re.escape(row['row_id'])+r'.*?'+re.escape(str(row[field])),compact)
                assert group, (label,row['row_id'],field,row[field])
        EVIDENCE['exports'][label] = {'rows':len(data['entries']),'summary':summary,'pdf_pages':len(PdfReader(io.BytesIO(blobs['pdf'])).pages),'pass':True}

def test_public_pagination_summary_and_validation(owner):
    pid=J['supplier_id']
    full=get(owner,'/api/ledgers/'+pid)
    combined=[]
    for page in range(1,(full['total_entries']+1)//2+1):
        d=get(owner,'/api/ledgers/'+pid,{'page':page,'page_size':2})
        assert d['summary'] == full['summary']
        assert d['total_entries'] == full['total_entries']
        combined.extend(d['entries'])
    assert combined == full['entries']
    for params in ({'page':0},{'page_size':0},{'page_size':10001},{'from_date':'2026-02-01','to_date':'2026-01-01'}):
        get(owner,'/api/ledgers/'+pid,params,400)

def test_original_sources_cash_bridge_and_wrong_kind_evidence(owner):
    cash=0
    for op in J['operations'].values():
        if op.get('status_code') != 200 or not isinstance(op.get('response'),dict):
            continue
        q,r=op['request'],op['response']
        if op['path']=='/api/payments':
            p=get(owner,'/api/payments/'+r['payment']['id'])['payment']
            for k in ('amount','payment_date','party_id','site_id','bank_account_id','allocations'):
                assert p[k] == r['payment'][k]
            cash += q['amount']
        elif 'reversal' in r:
            p=get(owner,'/api/payments/'+r['reversal']['id'])['payment']
            assert p['amount'] == r['reversal']['amount']
            assert p['source_payment_id'] == r['reversal']['source_payment_id']
            cash += p['amount']
        elif op['path']=='/api/bills':
            p=get(owner,'/api/bills/'+r['bill']['id'])['bill']
            for k in ('grand_total','retention_amount','withholding_amount','bill_date','site_id','party_id'):
                assert p[k] == q[k]
        elif 'remittance' in r:
            cash += q['amount']
    assert cash == 450
    now=get(owner,'/api/reports/bank-book',{'bank_account_id':M['treasury_bank']['id'],'from_date':'2026-01-01','to_date':'2026-12-31'})['banks'][0]['closing_balance']
    assert cents(now-J['input_math_bridge']['bank_before']) == -45000
    failed=J['operations']['generic-allocated40-native-type']
    assert failed['request']['allocations'][0]['bill_id'] == J['generic_opening_id']
    assert failed['status_code'] == 400
    assert failed['response']['detail'] == 'One or more invoices are unavailable or are internal transfer vouchers'
    entry=get(owner,'/api/opening-balances/'+J['generic_opening_id'])['entry']
    assert (entry['kind'],entry['amount'],entry['effective_date']) == ('party',100,'2026-01-05')
    # Current GET and original failure prove correct kind; no mutation/replay is issued.
    EVIDENCE['wrong_kind']={'expected':400,'saved_actual':failed['status_code'],'current_kind':entry['kind'],'fresh_POST_executed':False}

def test_scoped_actor_permissions_from_actual_grants(owner):
    for phone,site,denied in (('9017532602',A,B),('9017532603',B,A),('9017532604',A,B)):
        s=login_session('FU1750',phone)
        me=get(s,'/api/auth/me')['user']
        d=get(s,'/api/ledgers/'+J['supplier_id'],{'site_ids':site,'to_date':'2026-01-29'})
        verify(d,J['supplier_id'],{'site_ids':site,'to_date':'2026-01-29'})
        get(s,'/api/ledgers/'+J['supplier_id'],{'site_ids':denied},403)
        status=200 if 'finance.bill.view' in me.get('permission_keys',[]) or 'bill_view' in me.get('permissions',[]) else 403
        actual=s.get(BASE_URL+'/api/bills/'+(J['bill_a'] if site==A else J['bill_b']),timeout=120)
        assert actual.status_code == status,(phone,me.get('permission_keys'),actual.status_code)
        if status==200:
            assert actual.json()['bill']['site_id']==site
        else:
            assert actual.json()['detail']
        get(s,'/api/bills/'+(J['bill_b'] if site==A else J['bill_a']),status=403)
        for fmt in ('excel','pdf'):
            r=s.get(BASE_URL+f"/api/ledgers/{J['supplier_id']}/export/{fmt}",timeout=120)
            assert r.status_code == (200 if 'operations.ledgers.export' in me.get('permission_keys',[]) else 403)
        EVIDENCE['permissions'][phone]={'grants':me.get('permission_keys',[]),'source_status':actual.status_code,'ledger_status':200}

def synthetic_statement(count=601):
    from party_ledger_rows import statement,effect
    party={'id':'SYNTHETIC','name':'SYNTHETIC UNIT ONLY','party_type':'supplier'}
    rows=[effect(f'SYNTHETIC-{n:04}', 'bill','bill','2026-01-01',f'SYNTHETIC-{n:04}','SYNTHETIC',.01,'Unit only') for n in range(1,count+1)]
    return party,rows

def test_SYNTHETIC_601_pagination_unit():
    """MOCKED/SYNTHETIC in-memory source rows only; never insert financial data."""
    from party_ledger_rows import statement,effect
    party,rows=synthetic_statement()
    p1=statement(party,rows,{'SYNTHETIC':'Synthetic'},None,None,['SYNTHETIC'],limit=500,page=1)
    p2=statement(party,rows,{'SYNTHETIC':'Synthetic'},None,None,['SYNTHETIC'],limit=500,page=2)
    assert (len(p1['entries']),len(p2['entries']),p1['has_more'],p2['has_more']) == (500,101,True,False)
    assert p1['summary']==p2['summary']
    assert p2['entries'][-1]['balance']==6.01
    EVIDENCE['synthetic_pagination']={'MOCKED':'in-memory rows only','rows':601,'pages':[500,101],'closing':6.01,'pass':True}

@pytest.mark.parametrize('count',[201,601])
def test_SYNTHETIC_complete_pdf_with_source_proof_unit(count):
    """Actual statement proof retained: do not omit reconciliation to force passing."""
    from party_ledger_rows import statement
    from party_ledger_export import export_ledger
    party,rows=synthetic_statement(count)
    full=statement(party,rows,{'SYNTHETIC':'Synthetic'},None,None,['SYNTHETIC'],limit=10000)
    async def blob(fmt):
        response=export_ledger(full,fmt)
        return b''.join([c async for c in response.body_iterator])
    excel=asyncio.run(blob('excel'))
    parsed=parse_excel(excel)
    assert len(parsed['Entries'])==count
    assert parsed['Entries'][-1]['balance']==count/100
    assert [r['source_id'] for r in parsed['Reconciliation Sources']] == full['reconciliation']['source_ids']
    assert parsed['Reconciliation'][0] == {k:(json.dumps(v,ensure_ascii=False,default=str) if isinstance(v,(dict,list)) else None if v=='' else v) for k,v in full['reconciliation'].items() if k!='source_ids'}
    started=time.perf_counter()
    pdf=asyncio.run(blob('pdf'))
    pdf_seconds=round(time.perf_counter()-started,4)
    (ROOT/f'SYNTHETIC_UNIT_{count}.pdf').write_bytes(pdf)
    text,compact=pdf_sections(pdf)
    assert 'ReconciliationSources' in compact
    for n in range(1,count+1):
        assert f'SYNTHETIC-{n:04}' in compact
    assert f'closing_balance{count/100}' in compact
    EVIDENCE[f'synthetic_pdf_{count}']={'MOCKED':'in-memory source rows only','rows':count,'PDF_pages':len(PdfReader(io.BytesIO(pdf)).pages),'source_proof_count':len(parsed['Reconciliation Sources']),'pdf_seconds':pdf_seconds,'pass':True}
"""Native trade ledger regression: source rows, dated positions, exports and unchanged scope."""
import hashlib
import json
import re
import time
from pathlib import Path
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient
from trade_ledger_journey import J, M, FIX, ROOT, A, B, BASE_URL, login_session, request, read, check, save, bank

KINDS = ['labour_contractor','subcontractor']
DB = MongoClient(dotenv_values('/app/backend/.env')['MONGO_URL'])[dotenv_values('/app/backend/.env')['DB_NAME']]
CID = FIX['company']['company_id']
EFILE = ROOT/'trade_primary_sources.json'
SOURCES = {}

@pytest.fixture(scope='module')
def owner():
    s = login_session(FIX['company']['company_code'],FIX['company']['owner_phone'])
    pids=list(J['parties'].values())
    for coll, query in [('parties',{'id':{'$in':pids}}),('bills',{'party_id':{'$in':pids}}),('payments',{'party_id':{'$in':pids}}),('opening_balances',{'entity_id':{'$in':pids+[J['bank_id']]}}),('bill_retention_events',{'party_id':{'$in':pids}}),('bill_withholding_remittances',{'party_id':{'$in':pids}}),('stock_transactions',{'source_bill_id':{'$in':list(sum([list(v.values()) for v in J['bills'].values()],[]))}})]:
        SOURCES[coll]=list(DB[coll].find({'company_id':CID,**query},{'_id':0}))
    EFILE.write_text(json.dumps(SOURCES,indent=2,default=str))
    yield s
    save()

def facts(kind):
    pid=J['parties'][kind]
    party=next(p for p in SOURCES['parties'] if p['id']==pid)
    rows=[]
    for idx,event in enumerate(party.get('opening_events',[])):
        rows.append({'row_id':f'opening:{event["source_id"]}:opening_{idx}','entity_id':event['source_id'],'type':f'opening_{idx}','date':event['effective_date'],'site_id':party['assigned_site_id'],'debit':event['amount'],'credit':0,'recorded_at':''})
    for b in SOURCES['bills']:
        if b['party_id']!=pid:continue
        base={'entity_id':b['id'],'date':b['bill_date'],'site_id':b['site_id'],'recorded_at':b['created_at']}
        rows.append({**base,'row_id':f'bill:{b["id"]}:bill','type':'bill','debit':b['grand_total'],'credit':0})
        if b.get('withholding_amount'):
            rows.append({**base,'row_id':f'bill:{b["id"]}:withholding','type':'withholding','debit':0,'credit':b['withholding_amount']})
    for p in SOURCES['payments']:
        if p['party_id']!=pid:continue
        amount=p['amount'];typ='payment_reversal' if amount<0 else 'payment'
        rows.append({'entity_id':p['id'],'row_id':f'payment:{p["id"]}:{typ}','type':typ,'date':p['payment_date'],'site_id':p['site_id'],'debit':max(-amount,0),'credit':max(amount,0),'recorded_at':p['created_at']})
    bills={b['id']:b for b in SOURCES['bills']}
    for coll,typ,dk in [('bill_retention_events','retention_release','effective_date'),('bill_withholding_remittances','tax_remittance','remittance_date')]:
        for e in SOURCES[coll]:
            b=bills.get(e['bill_id'])
            if not b or b['party_id']!=pid:continue
            rows.append({'entity_id':b['id'],'row_id':f'{typ}:{e["id"]}','type':typ,'date':e[dk],'site_id':b['site_id'],'debit':0,'credit':0,'recorded_at':e['created_at']})
    # Independent source order: dated opening first, then actual create order; tied bill before withholding.
    return sorted(rows,key=lambda r:(r['date'],0 if r['type'].startswith('opening') else 1,str(r['recorded_at']),r['row_id']))

@pytest.mark.parametrize('kind',KINDS)
def test_every_source_dated_scope_and_carry(owner,kind):
    rows=facts(kind); evidence=[]
    for cutoff in ['2026-03-04','2026-03-05','2026-03-06','2026-03-10','2026-03-12','2026-03-13','2026-03-14','2026-03-15','2026-03-16','2026-03-17','2026-03-19','2026-03-20']:
        for site in [A,B,None]:
            eligible=[r for r in rows if r['date']<=cutoff and (not site or r['site_id']==site)]
            params={'to_date':cutoff}
            if site:params['site_ids']=site
            for frm in [None,'2026-03-14'] if cutoff>='2026-03-14' else [None]:
                if frm:params['from_date']=frm
                d=read(owner,'/api/ledgers/'+J['parties'][kind],params)
                opening=sum(r['debit']-r['credit'] for r in eligible if frm and r['date']<frm)
                current=[r for r in eligible if not frm or r['date']>=frm]
                debit=sum(r['debit'] for r in current);credit=sum(r['credit'] for r in current)
                assert [d['summary'][k] for k in ['opening_balance','total_debit','total_credit','closing_balance']]==[opening,debit,credit,opening+debit-credit]
                assert [(r['row_id'],r['entity_id'],r['debit'],r['credit']) for r in d['entries']]==[(r['row_id'],r['entity_id'],r['debit'],r['credit']) for r in current]
                running=opening
                for actual,expected in zip(d['entries'],current):
                    running+=expected['debit']-expected['credit'];assert actual['balance']==running
                assert d['missing_history']==[] and d['reconciliation']['status']=='matched'
                assert d['reconciliation']['source_ids']==list(dict.fromkeys(r['entity_id'] for r in current))
                evidence.append({'params':dict(params),'totals':[opening,debit,credit,running],'rows':len(current)})
    (ROOT/f'trade_{kind}_dated_source_matrix.json').write_text(json.dumps(evidence,indent=2))

@pytest.mark.parametrize('kind',KINDS)
def test_native_bill_positions_and_advance_cutoffs(owner,kind):
    gross,held,tax=(230,20,10) if kind=='labour_contractor' else (310,30,15)
    ba=J['bills'][kind]['A']
    for cutoff,expected in [('2026-03-10',(gross-tax,held,gross-tax-held,tax)),('2026-03-12',(gross-tax-50,held,gross-tax-held-50,tax)),('2026-03-13',(held,held,0,tax)),('2026-03-14',(held,0,held,tax)),('2026-03-15',(held,0,held,0)),('2026-03-16',(0,0,0,0)),('2026-03-17',(0,0,0,0))]:
        p=read(owner,f'/api/supplier-settlements/bills/{ba}/position',{'as_of':cutoff})['position']
        assert tuple(p[k] for k in ['outstanding_amount','retention_held','payable_now','withholding_due'])==expected
    # Generic opening cannot accept an invoice allocation. Its unallocated cash
    # stays gross/opposite the opening liability; net ledger zero is not auto-application.
    opening_cash=70 if kind=='labour_contractor' else 90
    for cutoff,value in [('2026-03-19',opening_cash+25),('2026-03-20',opening_cash)]:
        d=read(owner,'/api/ledgers/'+J['parties'][kind],{'to_date':cutoff,'site_ids':A})
        assert d['summary']['unapplied_advance']==value

@pytest.mark.parametrize('kind',KINDS)
def test_source_financial_fields_and_no_physical_stock(owner,kind):
    # Stable request-derived values remain unchanged even after reversals/advance allocation.
    for key,op in J['operations'].items():
        if not key.startswith(kind+'-') or op['status']!=200:continue
        if op['path']=='/api/bills':
            source=next(b for b in SOURCES['bills'] if b['id']==op['response']['bill']['id'])
            for k in ['bill_date','bill_type','party_id','party_type','site_id','grand_total','retention_amount','withholding_amount']:
                assert source[k]==op['request'].get(k,0)
            assert all(x['track_inventory'] is False for x in source['line_items'])
        if op['path']=='/api/payments':
            source=next(p for p in SOURCES['payments'] if p['id']==op['response']['payment']['id'])
            for k in ['payment_date','amount','party_id','party_type','site_id','bank_account_id']:
                assert source[k]==op['request'][k]
            assert source['cost_basis']=='liability_settlement'
    assert SOURCES['stock_transactions']==[]

def test_bank_bridge_real_source_and_idempotency(owner):
    # Planned INPUT cash: labour70+230+47+25=372; subcontract90+310+63+25=488. Refund/repaid held net0.
    assert bank(owner)==2000-372-488==1140
    source_cash=sum(p['amount'] for p in SOURCES['payments'])+sum(e['amount'] for e in SOURCES['bill_withholding_remittances'])
    assert source_cash==860
    for kind in KINDS:
        op=J['operations'][kind+'-partial'];before=bank(owner)
        for _ in range(2):
            status,data=request(owner,'POST',op['path'],op['request'],key=kind+'-partial',replay=True)
            assert status==200 and data['payment']['id']==op['response']['payment']['id']
        assert bank(owner)==before
        assert DB.payments.count_documents({'company_id':CID,'reference_no':op['request']['reference_no']})==1
    assert hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest()==J['original_supplier_journal_sha256']

@pytest.mark.parametrize('kind',KINDS)
def test_bad_allocations_no_financial_mutations(owner,kind):
    for suffix,status in [('different-party',400),('different-site',409),('opening-allocated-rejected',400)]:
        op=J['operations'][kind+'-'+suffix]
        assert op['status']==status and 'detail' in op['response']
        assert DB.payments.count_documents({'company_id':CID,'reference_no':op['request']['reference_no']})==0

@pytest.mark.parametrize('kind',KINDS)
def test_existing_actor_scope_source_and_export_access(owner,kind):
    for code,phone,allowed,denied in [('FU1750','9017532602',A,B),('FU1750','9017532604',A,B),('JO2026','9000000201',None,None)]:
        actor=login_session(code,phone); me=read(actor,'/api/auth/me')['user']
        J.setdefault('actor_grants',{})[phone]={k:me.get(k) for k in ['permission_keys','assigned_site_ids','id']};save()
        pid=J['parties'][kind]
        status,d=request(actor,'GET','/api/ledgers/'+pid,params={'site_ids':allowed or A})
        assert status==(200 if allowed else 404)
        if allowed:
            assert {e['site_id'] for e in d['entries']}=={A}
            assert d['summary']['closing_balance']==0
            status,d=request(actor,'GET','/api/ledgers/'+pid,params={'site_ids':denied});assert status==403 and 'detail' in d
        for side,bid in J['bills'][kind].items():
            status,d=request(actor,'GET','/api/bills/'+bid)
            assert status==(200 if allowed and side=='A' else 403 if allowed else 404)
        for fmt in ['excel','pdf']:
            status,d=request(actor,'GET',f'/api/ledgers/{pid}/export/{fmt}',params={'site_ids':allowed or A})
            expected=200 if allowed and 'operations.ledgers.export' in me['permission_keys'] else 403 if allowed else 404
            assert status==expected

@pytest.mark.parametrize('kind',KINDS)
def test_native_exports_values_source_ids_proof(owner,kind):
    for label in ['zero','opening','billed','held','same_day','final','carry']:
        snap=J['snapshots'][kind+'_'+label];params=snap['params']
        d=read(owner,'/api/ledgers/'+J['parties'][kind],params)
        from test_supplier_ledger_fix_readonly import parse_excel, pdf_sections
        blobs={}
        for fmt in ['excel','pdf']:
            status,blob=request(owner,'GET',f'/api/ledgers/{J["parties"][kind]}/export/{fmt}',params=params)
            assert status==200;blobs[fmt]=blob
        sections=parse_excel(blobs['excel']); summary={r['field']:r['value'] for r in sections['Summary']}
        assert summary==d['summary']
        assert len(sections.get('Entries',[]))==len(d['entries'])
        for x,row in zip(sections.get('Entries',[]),d['entries']):
            for field in ['entity_id','row_id','debit','credit','balance','site_id']:
                assert x[field]==row[field]
        assert [r['source_id'] for r in sections.get('Reconciliation Sources',[])]==d['reconciliation']['source_ids']
        text,compact=pdf_sections(blobs['pdf'])
        for field,value in d['summary'].items():assert re.sub(r'\s+','',f'{field}{value}') in compact
        for row in d['entries']:assert row['entity_id'] in compact and row['row_id'] in compact

@pytest.mark.parametrize('kind',KINDS)
def test_small_repeated_reads_latency(owner,kind):
    readings=[]
    for _ in range(3):
        started=time.monotonic();d=read(owner,'/api/ledgers/'+J['parties'][kind],{'to_date':'2026-03-20'});readings.append(round(time.monotonic()-started,3))
        assert d['summary']['closing_balance']==0
    J.setdefault('latency',{})[kind]=readings;save()
    assert len(readings)==3

@pytest.mark.parametrize('kind',KINDS)
def test_native_refund_original_source_link(owner,kind):
    """Native contra source_payment_id must survive as ledger reversal_of lineage."""
    op=J['operations'][kind+'-refund']
    contra=op['response']['reversal']
    native=read(owner,'/api/payments/'+contra['id'])['payment']
    data=read(owner,'/api/ledgers/'+J['parties'][kind],{'site_ids':A,'to_date':'2026-03-17'})
    row=next(e for e in data['entries'] if e['entity_id']==contra['id'])
    (ROOT/f'trade_{kind}_refund_lineage.json').write_text(json.dumps({'native':native,'ledger_row':row,'expected_original_id':native['source_payment_id']},indent=2))
    assert row['reversal_of']==native['source_payment_id']
"""193 public GET-only native financial closure, dates/cursor/scope; labelled helper UNIT cases."""
import asyncio
import hashlib
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient
from trade_ui193_resume import t,OUT,BASELINE,op
from test_supplier_ledger_fix_readonly import parse_excel,pdf_sections
sys.path.insert(0,'/app/backend')
from fastapi import HTTPException
import opening_payment_type

env=dotenv_values('/app/backend/.env'); DB=MongoClient(env['MONGO_URL'])[env['DB_NAME']]
CID=t.FIX['company']['company_id']
@pytest.fixture(scope='module')
def owner():
    s=t.session();pids=list(t.J['parties'].values())
    sources={coll:list(DB[coll].find({'company_id':CID,**q},{'_id':0})) for coll,q in [('bills',{'party_id':{'$in':pids}}),('payments',{'party_id':{'$in':pids}}),('opening_balances',{'entity_id':{'$in':pids+[t.J['bank_id']]}}),('bill_retention_events',{'party_id':{'$in':pids}}),('bill_withholding_remittances',{'party_id':{'$in':pids}})]}
    (OUT/'primary_sources.json').write_text(json.dumps(sources,indent=2,default=str))
    yield s
    t.save()
def oid(kind,typ):return op(kind,typ)['response']['entry']['id']
def bid(kind):return op(kind,'service-bill-UI-retry192')['response']['bill']['id']

@pytest.mark.parametrize('kind',t.KINDS)
def test_real_UI_receipts_persistence_exact_dates_no_duplicates_inventory(owner,kind):
    bill=t.read(owner,'/api/bills/'+bid(kind))['bill'];q=op(kind,'service-bill-UI-retry192')['request']
    for k in ['bill_date','bill_type','site_id','party_id','grand_total','retention_amount','withholding_amount']:assert bill[k]==q[k]
    assert bill['line_items'][0]['track_inventory'] is False
    assert DB.stock_transactions.count_documents({'company_id':CID,'source_bill_id':bid(kind)})==0
    assert DB.bills.count_documents({'company_id':CID,'party_id':t.J['parties'][kind]})==1
    assert DB.payments.count_documents({'company_id':CID,'party_id':t.J['parties'][kind]})==3
    for suffix,date,amount,source in [('partial-payment-UI','2026-04-12',20.01,oid(kind,'supplier_retention')),('supplier_retention-pay-UI-retry192','2026-04-13',19.99,oid(kind,'supplier_retention')),('service-payment-UI193','2026-04-15',q['grand_total'],bid(kind))]:
        record=op(kind,suffix); assert record['status']==200 and record['origin']=='actual_UI_form'
        pay=t.read(owner,'/api/payments/'+record['response']['payment']['id'])['payment']
        assert (pay['amount'],pay['payment_date'],pay['party_id'],pay['site_id'],pay['bank_account_id'],pay['payment_type'],pay['cost_basis'])==(amount,date,t.J['parties'][kind],t.A,t.J['bank_id'],'supplier','liability_settlement')
        assert [(a['bill_id'],a['amount'],a['allocation_date']) for a in pay['allocations']]==[(source,amount,date)]
    alloc=op(kind,'partial-allocation-UI193');assert alloc['status']==200 and alloc['method']=='PUT' and alloc['origin']=='actual_UI_form'
    assert 'TEST193' in alloc['request']['reason']

@pytest.mark.parametrize('kind',t.KINDS)
def test_opening_and_bill_positions_earliest_cash_source_timeline(owner,kind):
    amount=op(kind,'service-bill-UI-retry192')['request']['grand_total']
    for date,held,payable,tax,service in [('2026-04-01',0,0,0,0),('2026-04-02',40,0,0,0),('2026-04-03',40,0,7,0),('2026-04-10',40,0,7,amount),('2026-04-11',0,40,7,amount),('2026-04-12',0,19.99,7,amount),('2026-04-13',0,0,7,amount),('2026-04-14',0,0,0,amount),('2026-04-15',0,0,0,0)]:
        rp=t.read(owner,'/api/opening-balances/'+oid(kind,'supplier_retention')+'/position',{'as_of':date})
        tp=t.read(owner,'/api/opening-balances/'+oid(kind,'supplier_tax')+'/position',{'as_of':date})
        bp=t.read(owner,'/api/supplier-settlements/bills/'+bid(kind)+'/position',{'as_of':date})['position']
        if date<'2026-04-02':assert rp=={'effective':False,'remaining':0}
        if date<'2026-04-03':assert tp=={'effective':False,'remaining':0}
        assert (rp.get('retention_held',0),rp.get('payable_now',0),rp.get('outstanding_amount',0),tp.get('withholding_due',0),bp['outstanding_amount'])==(held,payable,round(held+payable,2),tax,service)

@pytest.mark.parametrize('kind',t.KINDS)
def test_ledger_INPUT_math_running_carry_site_no_missing_history(owner,kind):
    amount=Decimal(str(op(kind,'service-bill-UI-retry192')['request']['grand_total']));evidence=[]
    for date,base,held,payable,tax,service in [('2026-04-01',0,0,0,0,False),('2026-04-02',40,40,0,0,False),('2026-04-03',40,40,0,7,False),('2026-04-10',40,40,0,7,True),('2026-04-11',40,0,40,7,True),('2026-04-12',19.99,0,19.99,7,True),('2026-04-13',0,0,0,7,True),('2026-04-14',0,0,0,0,True),('2026-04-15',0,0,0,0,False)]:
        d=t.read(owner,'/api/ledgers/'+t.J['parties'][kind],{'site_ids':t.A,'to_date':date});summary=d['summary']
        assert summary['closing_balance']==float(Decimal(str(base))+(amount if service else 0))
        assert (summary['held_retention'],summary['payable_now'],summary['unapplied_advance'],summary['withholding_due'])==(held,float(Decimal(str(payable))+(amount if service else 0)),0,tax)
        assert d['missing_history']==[] and d['reconciliation']['status']=='matched'
        running=Decimal(str(summary['opening_balance']))
        for row in d['entries']:
            running+=Decimal(str(row['debit']))-Decimal(str(row['credit']))
            assert float(running)==row['balance'] and row['site_id']==t.A and row['date']<=date
        evidence.append({'as_of':date,'data':d})
    carry=t.read(owner,'/api/ledgers/'+t.J['parties'][kind],{'site_ids':t.A,'from_date':'2026-04-12','to_date':'2026-04-15'})
    assert [carry['summary'][k] for k in ['opening_balance','total_debit','total_credit','closing_balance']]==[float(40+amount),0,float(40+amount),0]
    excluded=t.read(owner,'/api/ledgers/'+t.J['parties'][kind],{'site_ids':t.B});assert excluded['entries']==[] and excluded['summary']['closing_balance']==0
    (OUT/(kind+'_dated_input_oracle.json')).write_text(json.dumps(evidence,indent=2))

@pytest.mark.parametrize('kind',t.KINDS)
def test_native_mixed_cursor_limit1_summary_stable_zero_cutoff(owner,kind):
    path='/api/supplier-settlements/'+t.J['parties'][kind]
    full=t.read(owner,path,{'site_id':t.A});combined=[];params={'site_id':t.A,'limit':1};pages=[]
    for _ in range(4):
        page=t.read(owner,path,params);assert page['summary']==full['summary'];assert len(page['bills'])==1
        combined+=page['bills'];pages.append(page)
        if not page['has_more']:break
        assert page['next_cursor'];params.update(page['next_cursor'])
    assert [x['id'] for x in combined]==[oid(kind,'supplier_retention'),oid(kind,'supplier_tax'),bid(kind)]
    assert len(set(x['id'] for x in combined))==3 and combined==full['bills']
    assert full['summary']['opening']==47 and full['summary']['withheld']==7 and full['summary']['invoiced']==op(kind,'service-bill-UI-retry192')['request']['grand_total']
    assert full['summary']['unallocated']==0 and full['summary']['net_due']==0 and full['missing_history']==[]
    zero=t.read(owner,path,{'site_id':t.A,'as_of':'2026-04-01','limit':1})
    assert zero['bills']==[] and all(zero['summary'][k]==0 for k in ['opening','invoiced','paid','allocated','unallocated','withheld','net_due'])
    for p in [{'after_date':'2026-04-02'},{'after_id':oid(kind,'supplier_retention')}]:
        status,error=t.req(owner,'GET',path,params={**p,'site_id':t.A});assert status==400 and error['detail']=='Both cursor fields are required'
    (OUT/(kind+'_cursor.json')).write_text(json.dumps({'full':full,'pages':pages,'preopening':zero},indent=2))

@pytest.mark.parametrize('kind',t.KINDS)
def test_active_actor_native_opening_scope_permissions(owner,kind):
    for phone in ['9017532602','9017532604']:
        actor=t.session(phone);me=t.read(actor,'/api/auth/me')['user']
        data=t.read(actor,'/api/supplier-settlements/'+t.J['parties'][kind],{'site_id':t.A});assert len(data['bills'])==3 and data['summary']['net_due']==0
        assert t.read(actor,'/api/opening-balances/'+oid(kind,'supplier_retention'))['entry']['id']==oid(kind,'supplier_retention')
        status,error=t.req(actor,'GET','/api/supplier-settlements/'+t.J['parties'][kind],params={'site_id':t.B});assert status==403 and error['detail']
        for fmt in ['excel','pdf']:
            status,data=t.req(actor,'GET',f'/api/ledgers/{t.J["parties"][kind]}/export/{fmt}',params={'site_ids':t.A})
            assert status==(200 if 'operations.ledgers.export' in me['permission_keys'] else 403)
    for code,phone,expected in [('FU1750','9017532603',403),('JO2026','9000000201',404)]:
        actor=t.session(phone) if code=='FU1750' else t.login_session(code,phone)
        for source in ['/api/bills/'+bid(kind),'/api/opening-balances/'+oid(kind,'supplier_retention')]:
            # Native opening visibility deliberately returns404 outside site scope;
            # invoice detail uses explicit403 for an existing opposing-site bill.
            status,error=t.req(actor,'GET',source)
            assert status==(404 if '/opening-balances/' in source else expected) and error['detail']

@pytest.mark.parametrize('kind',t.KINDS)
def test_final_exports_exact_rows_source_proof(owner,kind):
    d=t.read(owner,'/api/ledgers/'+t.J['parties'][kind])
    blobs={}
    for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
        status,blob=t.req(owner,'GET',f'/api/ledgers/{t.J["parties"][kind]}/export/{fmt}');assert status==200
        blobs[fmt]=blob;(OUT/(kind+'_final_API_export.'+ext)).write_bytes(blob)
    parsed=parse_excel(blobs['excel']);assert {r['field']:r['value'] for r in parsed['Summary']}==d['summary']
    assert len(parsed['Entries'])==len(d['entries'])
    for exported,row in zip(parsed['Entries'],d['entries']):
        for k in ['row_id','entity_id','date','debit','credit','balance','site_id']:assert exported[k]==row[k]
    assert [r['source_id'] for r in parsed['Reconciliation Sources']]==d['reconciliation']['source_ids']
    text,compact=pdf_sections(blobs['pdf'])
    assert 'closing_balance0.0' in compact
    for row in d['entries']:assert row['entity_id'] in compact and row['row_id'] in compact

@pytest.mark.parametrize('kind',t.KINDS)
def test_actual_UI_download_content_matches_final_native_sources(owner,kind):
    d=t.read(owner,'/api/ledgers/'+t.J['parties'][kind])
    x=parse_excel((OUT/('owner_'+kind+'_actual_UI_export.xlsx')).read_bytes())
    assert {r['field']:r['value'] for r in x['Summary']}==d['summary']
    assert [(r['row_id'],r['entity_id'],r['date'],r['debit'],r['credit'],r['balance']) for r in x['Entries']]==[(r['row_id'],r['entity_id'],r['date'],r['debit'],r['credit'],r['balance']) for r in d['entries']]
    assert [r['source_id'] for r in x['Reconciliation Sources']]==d['reconciliation']['source_ids']
    _,compact=pdf_sections((OUT/('owner_'+kind+'_actual_UI_export.pdf')).read_bytes())
    assert 'closing_balance0.0' in compact
    for row in d['entries']:assert row['entity_id'] in compact and row['row_id'] in compact

@pytest.mark.parametrize('kind',t.KINDS)
def test_alltime_ledger_gross_positions_equal_dated_settled_sources(owner,kind):
    # Reproduces the genuine final all-time sentinel allocation omission; no writes.
    evidence=[]
    for params in [{},{'site_ids':t.A},{'to_date':'2026-04-30'},{'site_ids':t.A,'to_date':'2026-04-30'}]:
        d=t.read(owner,'/api/ledgers/'+t.J['parties'][kind],params)
        evidence.append({'params':params,'summary':d['summary']})
    (OUT/(kind+'_alltime_gross_failure.json')).write_text(json.dumps(evidence,indent=2))
    for item in evidence:
        assert [item['summary'][k] for k in ['closing_balance','payable_now','unapplied_advance','held_retention','withholding_due']]==[0,0,0,0,0],item

def test_original_journals_bank_input_bridge_preserved(owner):
    before=json.loads(BASELINE.read_text())
    for key,value in before['operations'].items():assert t.J['operations'][key]==value
    assert t.bank(owner)==float(Decimal('500')-Decimal('41.23')-Decimal('53.47')-Decimal('80')-Decimal('14'))==311.30
    assert t.bank(owner,t.OLD['bank_id'])==1140
    assert hashlib.sha256((t.ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest()==t.J['preserved_supplier_sha']
    for kind in t.KINDS:
        assert op(kind,'service-payment-UI192')['status']==400
        assert DB.payments.count_documents({'company_id':CID,'reference_no':op(kind,'service-payment-UI192')['request']['reference_no']})==0

def javascript(payload):
    return json.loads(subprocess.run(['node',str(Path(__file__).with_name('trade_payment_unit193.cjs'))],input=json.dumps(payload),text=True,capture_output=True,check=True).stdout)

def test_UNIT_MOCKED_master_transport_backend_frontend_payment_rules(monkeypatch):
    # MOCKED async master lookup only; call real production helper in both languages.
    cases=[('labour_contractor',[{'code':'supplier','is_active':True},{'code':'labour','is_active':True}],'labour'),('subcontractor',[{'code':'supplier','is_active':True},{'code':'subcontractor_payment','is_active':True}],'subcontractor_payment'),('labour_contractor',[{'code':'mapped','is_active':True,'applicable_party_types':['labour_contractor']}],'mapped'),('subcontractor',[{'code':'supplier_payment','is_active':True}],'supplier_payment'),('labour_contractor',[{'code':'labour_payment','is_active':False},{'code':'supplier','is_active':True}],'supplier'),('subcontractor',[{'code':'a','is_active':True,'party_type':'subcontractor'},{'code':'b','is_active':True,'party_type':'subcontractor'}],''),('labour_contractor',[],''),('subcontractor',[{'code':'supplier','is_active':True},{'code':'supplier_payment','is_active':True}],'supplier')]
    for party,types,expected in cases:
        class Cursor:
            async def to_list(self,n):return [row for row in types if row.get('is_active') is True]
        monkeypatch.setattr(opening_payment_type,'db',SimpleNamespace(payment_types=SimpleNamespace(find=lambda *a:Cursor())))
        if expected:assert asyncio.run(opening_payment_type.trade_payment_type('UNIT',party))==expected
        else:
            with pytest.raises(HTTPException) as err:asyncio.run(opening_payment_type.trade_payment_type('UNIT',party))
            assert err.value.status_code==409
        assert javascript({'types':types,'party':party})==expected

def test_UNIT_exact_two_decimal_currency():
    assert javascript({'mode':'money','values':[41.23,53.47,20.01,19.99,0,7,40]})==['₹41.23','₹53.47','₹20.01','₹19.99','₹0.00','₹7.00','₹40.00']
"""Trade191: verify saved UI sources, dated specialised openings, exact exports and preserve failures."""
import hashlib
import json
import re
from pathlib import Path
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient
from trade_ui_journey import J,OLD,ROOT,OUT,FIX,A,B,KINDS,session,read,req,bank,save
from test_supplier_ledger_fix_readonly import parse_excel,pdf_sections

DB=MongoClient(dotenv_values('/app/backend/.env')['MONGO_URL'])[dotenv_values('/app/backend/.env')['DB_NAME']]
CID=FIX['company']['company_id']

@pytest.fixture(scope='module')
def owner():
    s=session();pids=list(J['parties'].values())
    sources={}
    for coll,query in [('parties',{'id':{'$in':pids}}),('bills',{'party_id':{'$in':pids}}),('payments',{'party_id':{'$in':pids}}),('opening_balances',{'entity_id':{'$in':pids+[J['bank_id']]}}),('bill_retention_events',{'party_id':{'$in':pids}}),('bill_withholding_remittances',{'party_id':{'$in':pids}})]:sources[coll]=list(DB[coll].find({'company_id':CID,**query},{'_id':0}))
    (OUT/'primary_sources.json').write_text(json.dumps(sources,indent=2,default=str))
    yield s
    save()

@pytest.mark.parametrize('kind',KINDS)
def test_saved_UI_payment_source_paisee_and_identity(owner,kind):
    op=J['operations'][kind+'-partial-payment-UI'];pid=op['response']['payment']['id']
    p=read(owner,'/api/payments/'+pid)['payment'];expected=op['request']
    for field in ['amount','payment_date','site_id','party_id','party_type','bank_account_id']:assert p[field]==expected[field]
    assert p['amount']==20.01 and p['bank_name']=='B1TradeUi Bank'
    assert p['allocations']==[] and p['cost_basis']=='liability_settlement'
    assert DB.payments.count_documents({'company_id':CID,'reference_no':expected['reference_no']})==1

@pytest.mark.parametrize('kind',KINDS)
def test_each_opening_owns_effective_date_and_native_positions(owner,kind):
    rp=J['operations'][kind+'-supplier_retention']['response']['entry'];tp=J['operations'][kind+'-supplier_tax']['response']['entry']
    for entry,date,amount in [(rp,'2026-04-02',40),(tp,'2026-04-03',7)]:
        fetched=read(owner,'/api/opening-balances/'+entry['id'])['entry']
        assert (fetched['effective_date'],fetched['amount'],fetched['entity_id'],fetched['site_id'])==(date,amount,J['parties'][kind],A)
        assert read(owner,'/api/opening-balances/'+entry['id']+'/position',{'as_of':'2026-04-01'})['effective'] is False
    positions={}
    for cutoff,held,payable,tax in [('2026-04-02',40,0,0),('2026-04-03',40,0,7),('2026-04-11',0,40,7),('2026-04-12',0,40,7),('2026-04-13',0,40,7),('2026-04-14',0,40,0)]:
        r=read(owner,'/api/opening-balances/'+rp['id']+'/position',{'as_of':cutoff});t=read(owner,'/api/opening-balances/'+tp['id']+'/position',{'as_of':cutoff})
        assert (r['retention_held'],r['payable_now'],t.get('withholding_due',0))==(held,payable,tax)
        assert r['outstanding_amount']==40
        positions[cutoff]={'retention':r,'tax':t}
    (OUT/(kind+'_native_positions.json')).write_text(json.dumps(positions,indent=2))

@pytest.mark.parametrize('kind',KINDS)
def test_input_derived_ledger_rows_and_carry(owner,kind):
    pid=J['parties'][kind];rp=J['operations'][kind+'-supplier_retention']['response']['entry']['id'];tp=J['operations'][kind+'-supplier_tax']['response']['entry']['id'];pp=J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
    evidence=[]
    for cutoff,closing,advance,payable,tax in [('2026-04-01',0,0,0,0),('2026-04-02',40,0,0,0),('2026-04-03',40,0,0,7),('2026-04-11',40,0,40,7),('2026-04-12',19.99,20.01,40,7),('2026-04-14',19.99,20.01,40,0)]:
        d=read(owner,'/api/ledgers/'+pid,{'to_date':cutoff,'site_ids':A})
        summary=d['summary'];assert (summary['closing_balance'],summary['unapplied_advance'],summary['payable_now'],summary['withholding_due'])==(closing,advance,payable,tax)
        assert d['reconciliation']['status']=='matched' and d['missing_history']==[]
        running=summary['opening_balance']
        for row in d['entries']:
            running=round(running+row['debit']-row['credit'],2);assert row['balance']==running
            assert row['entity_id'] in [rp,tp,pp] and row['site_id']==A
        assert running==closing;evidence.append(d)
    d=read(owner,'/api/ledgers/'+pid,{'from_date':'2026-04-12','to_date':'2026-04-14','site_ids':A})
    assert [d['summary'][k] for k in ['opening_balance','total_debit','total_credit','closing_balance']]==[40,0,20.01,19.99]
    excluded=read(owner,'/api/ledgers/'+pid,{'to_date':'2026-04-14','site_ids':B});assert excluded['entries']==[] and excluded['summary']['closing_balance']==0
    (OUT/(kind+'_dated_ledger.json')).write_text(json.dumps(evidence,indent=2))

@pytest.mark.parametrize('kind',KINDS)
def test_native_export_and_actual_UI_download_exact_content(owner,kind):
    pid=J['parties'][kind];d=read(owner,'/api/ledgers/'+pid)
    for origin in ['API','UI']:
        blobs={}
        for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
            if origin=='API':
                status,blob=req(owner,'GET',f'/api/ledgers/{pid}/export/{fmt}');assert status==200
                (OUT/(kind+'_verified_API_export.'+ext)).write_bytes(blob)
            else:blob=(OUT/(kind+'_actual_UI_export.'+ext)).read_bytes()
            blobs[fmt]=blob
        sections=parse_excel(blobs['excel']);summary={row['field']:row['value'] for row in sections['Summary']};assert summary==d['summary']
        assert summary['closing_balance']==19.99 and summary['unapplied_advance']==20.01 and summary['payable_now']==40
        for exported,native in zip(sections['Entries'],d['entries']):
            for key in ['row_id','entity_id','date','debit','credit','balance','site_id']:assert exported[key]==native[key]
        assert len(sections['Entries'])==len(d['entries'])
        text,compact=pdf_sections(blobs['pdf'])
        for key,value in summary.items():assert re.sub(r'\s+','',f'{key}{value}') in compact
        for row in d['entries']:assert row['entity_id'] in compact and row['row_id'] in compact

def test_bank_master_initial0_dated500_real_cash44598_and_preservation(owner):
    op=J['operations']['bank-create'];assert op['request']['opening_balance']==0 and op['response']['account']['opening_balance']==0
    cash=DB.payments.aggregate([{'$match':{'company_id':CID,'bank_account_id':J['bank_id']}},{'$group':{'_id':None,'cash':{'$sum':'$amount'},'n':{'$sum':1}}}]);cash=list(cash)
    assert cash==[{'_id':None,'cash':40.02,'n':2}]
    assert DB.bill_withholding_remittances.count_documents({'company_id':CID,'bank_account_id':J['bank_id'],'amount':7})==2
    assert bank(owner)==500-40.02-14==445.98
    assert bank(owner,OLD['bank_id'])==1140
    assert hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest()==J['preserved_supplier_sha']==OLD['original_supplier_journal_sha256']
    assert DB.bills.count_documents({'company_id':CID,'party_id':{'$in':list(J['parties'].values())}})==0
    assert DB.payments.count_documents({'company_id':CID,'bank_account_id':J['bank_id'],'amount':{'$gt':0}})==2 # No fabricated opening funding payment.

@pytest.mark.parametrize('kind',KINDS)
def test_UI_bill_creation_gate_still_blocked(owner,kind):
    op=J['operations'][kind+'-service-bill-UI']
    assert op['status']==200, f"UI service creation unavailable: actual{op['status']} {op['response']}"

@pytest.mark.parametrize('kind',KINDS)
def test_UI_native_retention_pay_gate_still_failing(owner,kind):
    op=J['operations'][kind+'-supplier_retention-pay-UI']
    assert op['status']==200, f"Actual native opening pay{op['status']} {op['response']}"

@pytest.mark.parametrize('kind',KINDS)
def test_existing_actor_opening_payment_source_scope_no_cash(owner,kind):
    pid=J['parties'][kind];pp=J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
    before=bank(owner)
    for phone in ['9017532602','9017532604']:
        actor=session(phone)
        data=read(actor,'/api/ledgers/'+pid,{'site_ids':A});assert data['summary']['closing_balance']==19.99 and all(r['site_id']==A for r in data['entries'])
        status,data=req(actor,'GET','/api/ledgers/'+pid,params={'site_ids':B});assert status==403 and 'detail' in data
        p=read(actor,'/api/payments/'+pp)['payment'];assert p['bank_name']=='B1TradeUi Bank' and p['amount']==20.01
    status,data=req(session('9017532603'),'GET','/api/payments/'+pp);assert status==403 and 'detail' in data
    assert bank(owner)==before
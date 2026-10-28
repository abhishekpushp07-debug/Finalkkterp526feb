"""Postfix192 input-derived source/date/export oracles; original completion goals stay strict."""
import hashlib
import json
import re
from decimal import Decimal
import pytest
from trade_ui192_resume import t,DB,CID,OUT,frozen
from test_supplier_ledger_fix_readonly import parse_excel,pdf_sections

KINDS=t.KINDS

@pytest.fixture(scope='module')
def owner():
    s=t.session()
    pids=list(t.J['parties'].values())
    sources={coll:list(DB[coll].find({'company_id':CID,**q},{'_id':0})) for coll,q in [('bills',{'party_id':{'$in':pids}}),('payments',{'party_id':{'$in':pids}}),('opening_balances',{'entity_id':{'$in':pids+[t.J['bank_id']]}}),('bill_retention_events',{'party_id':{'$in':pids}}),('bill_withholding_remittances',{'party_id':{'$in':pids}}),('stock_transactions',{'party_id':{'$in':pids}})]}
    (OUT/'primary_sources.json').write_text(json.dumps(sources,indent=2,default=str))
    yield s
    t.save()

def bill(kind):return t.J['operations'][kind+'-service-bill-UI-retry192']
def opening(kind,typ):return t.J['operations'][kind+'-'+typ]['response']['entry']['id']

@pytest.mark.parametrize('kind',KINDS)
def test_real_UI_service_bill_GET_inventory_source_identity(owner,kind):
    op=bill(kind);assert op['status']==200 and op['origin']=='actual_UI_form'
    b=t.read(owner,'/api/bills/'+op['response']['bill']['id'])['bill']
    for field in ['bill_date','bill_type','party_id','party_type','site_id','subtotal','grand_total','retention_amount','withholding_amount']:assert b[field]==op['request'][field]
    assert b['bill_date']=='2026-04-10'
    assert b['grand_total']==(41.23 if kind=='labour_contractor' else 53.47)
    assert b['line_items'][0]['track_inventory'] is False and not b['line_items'][0]['item_id']
    assert b['line_items'][0]['item_name']==op['request']['line_items'][0]['item_name']
    assert DB.stock_transactions.count_documents({'company_id':CID,'source_bill_id':b['id']})==0
    assert DB.bills.count_documents({'company_id':CID,'party_id':t.J['parties'][kind]})==1

@pytest.mark.parametrize('kind',KINDS)
def test_real_UI_retention_pay1999_source_dated_positions(owner,kind):
    op=t.J['operations'][kind+'-supplier_retention-pay-UI-retry192'];assert op['status']==200
    pay=t.read(owner,'/api/payments/'+op['response']['payment']['id'])['payment']
    assert (pay['amount'],pay['payment_date'],pay['party_id'],pay['site_id'],pay['bank_account_id'],pay['payment_type'])==(19.99,'2026-04-13',t.J['parties'][kind],t.A,t.J['bank_id'],'supplier')
    assert [(a['bill_id'],a['amount'],a['allocation_date']) for a in pay['allocations']]==[(opening(kind,'supplier_retention'),19.99,'2026-04-13')]
    original=t.read(owner,'/api/payments/'+t.J['operations'][kind+'-partial-payment-UI']['response']['payment']['id'])['payment']
    assert original['amount']==20.01 and original['payment_date']=='2026-04-12' and original['allocations']==[]
    for cutoff,held,payable,tax in [('2026-04-02',40,0,0),('2026-04-03',40,0,7),('2026-04-11',0,40,7),('2026-04-12',0,40,7),('2026-04-13',0,20.01,7),('2026-04-14',0,20.01,0)]:
        rp=t.read(owner,'/api/opening-balances/'+opening(kind,'supplier_retention')+'/position',{'as_of':cutoff})
        tp=t.read(owner,'/api/opening-balances/'+opening(kind,'supplier_tax')+'/position',{'as_of':cutoff})
        assert (rp['retention_held'],rp['payable_now'],tp.get('withholding_due',0))==(held,payable,tax)
    p=t.read(owner,'/api/supplier-settlements/bills/'+bill(kind)['response']['bill']['id']+'/position')['position']
    assert p['outstanding_amount']==bill(kind)['request']['grand_total'] and p['allocated_amount']==0

@pytest.mark.parametrize('kind',KINDS)
def test_INPUT_oracle_ledger_dates_carry_scope_running_balance(owner,kind):
    amount=Decimal(str(bill(kind)['request']['grand_total']));pid=t.J['parties'][kind]
    evidence=[]
    for cutoff,base,held,payable,unapplied,tax,service in [('2026-04-01',0,0,0,0,0,False),('2026-04-02',40,40,0,0,0,False),('2026-04-03',40,40,0,0,7,False),('2026-04-10',40,40,0,0,7,True),('2026-04-11',40,0,40,0,7,True),('2026-04-12',19.99,0,40,20.01,7,True),('2026-04-13',0,0,20.01,20.01,7,True),('2026-04-14',0,0,20.01,20.01,0,True)]:
        d=t.read(owner,'/api/ledgers/'+pid,{'site_ids':t.A,'to_date':cutoff});summary=d['summary']
        assert summary['closing_balance']==float(Decimal(str(base))+(amount if service else 0))
        assert (summary['held_retention'],summary['payable_now'],summary['unapplied_advance'],summary['withholding_due'])==(held,float(Decimal(str(payable))+(amount if service else 0)),unapplied,tax)
        assert d['reconciliation']['status']=='matched' and d['missing_history']==[]
        running=Decimal(str(summary['opening_balance']))
        for row in d['entries']:
            running+=Decimal(str(row['debit']))-Decimal(str(row['credit']))
            assert float(running)==row['balance'] and row['site_id']==t.A and row['date']<=cutoff
        assert float(running)==summary['closing_balance'];evidence.append({'cutoff':cutoff,'data':d})
    carry=t.read(owner,'/api/ledgers/'+pid,{'site_ids':t.A,'from_date':'2026-04-12','to_date':'2026-04-14'})
    assert [carry['summary'][k] for k in ['opening_balance','total_debit','total_credit','closing_balance']]==[float(40+amount),0,40,float(amount)]
    excluded=t.read(owner,'/api/ledgers/'+pid,{'site_ids':t.B});assert excluded['entries']==[] and excluded['summary']['closing_balance']==0
    (OUT/(kind+'_dated_input_oracle.json')).write_text(json.dumps(evidence,indent=2))

@pytest.mark.parametrize('kind',KINDS)
def test_actual_UI_and_API_exports_complete_exact_sources(owner,kind):
    pid=t.J['parties'][kind];d=t.read(owner,'/api/ledgers/'+pid)
    for origin in ['API','owner_UI']:
        blobs={}
        for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
            if origin=='API':
                status,blob=t.req(owner,'GET',f'/api/ledgers/{pid}/export/{fmt}');assert status==200
                (OUT/(kind+'_API_export.'+ext)).write_bytes(blob)
            else:blob=(OUT/('owner_'+kind+'_actual_UI_export.'+ext)).read_bytes()
            blobs[fmt]=blob
        x=parse_excel(blobs['excel']);summary={row['field']:row['value'] for row in x['Summary']}
        assert summary==d['summary'] and summary['closing_balance']==bill(kind)['request']['grand_total']
        assert len(x['Entries'])==len(d['entries'])
        for exported,row in zip(x['Entries'],d['entries']):
            for field in ['row_id','entity_id','date','debit','credit','balance','site_id']:assert exported[field]==row[field]
        assert [row['source_id'] for row in x['Reconciliation Sources']]==d['reconciliation']['source_ids']
        text,compact=pdf_sections(blobs['pdf'])
        for key,value in summary.items():assert re.sub(r'\s+','',f'{key}{value}') in compact
        for row in d['entries']:assert row['entity_id'] in compact and row['row_id'] in compact

@pytest.mark.parametrize('kind',KINDS)
def test_existing_actor_source_exports_scope_readonly(owner,kind):
    before=t.bank(owner);pid=t.J['parties'][kind];bid=bill(kind)['response']['bill']['id']
    pp=t.J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
    for phone in ['9017532602','9017532604']:
        actor=t.session(phone);me=t.read(actor,'/api/auth/me')['user']
        d=t.read(actor,'/api/ledgers/'+pid,{'site_ids':t.A});assert d['summary']['closing_balance']==bill(kind)['request']['grand_total']
        assert t.read(actor,'/api/bills/'+bid)['bill']['grand_total']==bill(kind)['request']['grand_total']
        status,data=t.req(actor,'GET','/api/ledgers/'+pid,params={'site_ids':t.B});assert status==403 and 'detail' in data
        for fmt in ['excel','pdf']:
            status,data=t.req(actor,'GET',f'/api/ledgers/{pid}/export/{fmt}',params={'site_ids':t.A})
            assert status==(200 if 'operations.ledgers.export' in me['permission_keys'] else 403)
            if status==403:assert 'detail' in data
    bactor=t.session('9017532603')
    for path in ['/api/bills/'+bid,'/api/payments/'+pp]:
        status,data=t.req(bactor,'GET',path);assert status==403 and 'detail' in data
    assert t.bank(owner)==before

def test_journal_failures_successes_and_bank_preservation(owner):
    before=json.loads(frozen.read_text())
    for key,op in before['operations'].items():assert t.J['operations'][key]==op
    for kind in KINDS:
        op=t.J['operations'][kind+'-service-payment-UI192']
        assert op['status']==400 and 'Invalid payment_type' in op['response']['detail']
        assert DB.payments.count_documents({'company_id':CID,'reference_no':op['request']['reference_no']})==0
        assert DB.payments.count_documents({'company_id':CID,'party_id':t.J['parties'][kind]})==2
    assert t.bank(owner)==500-40.02-39.98-14==406
    assert t.bank(owner,t.OLD['bank_id'])==1140
    assert hashlib.sha256((t.ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest()==t.J['preserved_supplier_sha']==t.OLD['original_supplier_journal_sha256']

@pytest.mark.parametrize('kind',KINDS)
def test_live_settlement_list_must_expose_released_opening(owner,kind):
    data=t.read(owner,'/api/supplier-settlements/'+t.J['parties'][kind],{'site_id':t.A})
    (OUT/(kind+'_settlement_list.json')).write_text(json.dumps(data,indent=2))
    assert opening(kind,'supplier_retention') in [b['id'] for b in data['bills']], 'Released retention opening omitted from allocation list'

@pytest.mark.parametrize('kind',KINDS)
def test_original_full_native_UI_financial_gate(owner,kind):
    op=t.J['operations'][kind+'-service-payment-UI192']
    assert op['status']==200,f"Native source Pay still rejected: {op['response']}"
    rp=t.read(owner,'/api/opening-balances/'+opening(kind,'supplier_retention')+'/position')
    ledger=t.read(owner,'/api/ledgers/'+t.J['parties'][kind])
    assert rp['outstanding_amount']==0
    assert all(ledger['summary'][k]==0 for k in ['closing_balance','payable_now','unapplied_advance','held_retention','withholding_due'])

def test_original_bank31130_completion_goal_not_redefined(owner):
    assert t.bank(owner)==311.30,'500-(41.23+53.47+80+14) remains required; observed406 is incomplete'
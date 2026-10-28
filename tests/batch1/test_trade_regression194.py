"""GET-only settled source matrix; SYNTHETIC read-only Mongo literal expressions and pure permissions."""
import hashlib
import json
import math
import subprocess
from pathlib import Path
import pytest
import trade194_harness as h
from test_trade_final193 import DB, CID, javascript
from test_supplier_ledger_fix_readonly import parse_excel,pdf_sections
from supplier_settlement import unreversed_at,money

@pytest.mark.parametrize('kind',h.t.KINDS)
def test_public_cutoffs_scope_all_exports_canonical_zero(kind):
    s=h.t.session();pid=h.t.J['parties'][kind];matrix=[]
    for cutoff in [None,'9999-12-31','2026-04-30']:
        for site in [None,h.t.A]:
            params={**({'to_date':cutoff} if cutoff else {}),**({'site_ids':site} if site else {})}
            data=h.t.read(s,'/api/ledgers/'+pid,params)
            assert [data['summary'][k] for k in ['payable_now','unapplied_advance','closing_balance','held_retention','withholding_due']]==[0,0,0,0,0]
            for key in ['payable_now','unapplied_advance','closing_balance']:
                assert math.copysign(1,data['summary'][key])==1
            for fmt,ext in [('excel','xlsx'),('pdf','pdf')]:
                status,blob=h.t.req(s,'GET',f'/api/ledgers/{pid}/export/{fmt}',params=params)
                assert status==200
                name=f'{kind}_{cutoff or "alltime"}_{"selectedA" if site else "allsites"}.{ext}'
                (h.OUT/name).write_bytes(blob)
                if fmt=='excel':
                    parsed=parse_excel(blob)
                    assert {r['field']:r['value'] for r in parsed['Summary']}==data['summary']
                    assert [r['source_id'] for r in parsed['Reconciliation Sources']]==data['reconciliation']['source_ids']
                else:
                    _,compact=pdf_sections(blob)
                    for key in ['payable_now','unapplied_advance','closing_balance']:assert key+'0.0' in compact
                    for row in data['entries']:assert row['row_id'] in compact and row['entity_id'] in compact
            native=h.t.read(s,'/api/supplier-settlements/'+pid,{'site_id':site,**({'as_of':cutoff} if cutoff else {})})
            assert len(native['bills'])==3 and native['summary']['unallocated']==native['summary']['net_due']==0
            assert math.copysign(1,native['summary']['net_due'])==1
            assert all(row['outstanding_amount']==row['payable_now']==0 for row in native['bills'])
            matrix.append({'params':params,'summary':data['summary'],'native_summary':native['summary']})
    (h.OUT/(kind+'_194_zero_matrix.json')).write_text(json.dumps(matrix,indent=2))

@pytest.mark.parametrize('cutoff,case',[(cutoff,case) for cutoff in ['2026-04-30','9999-12-31'] for case in ['absent','null','future','equal','past'] if not (cutoff=='9999-12-31' and case=='future')])
def test_SYNTHETIC_Mongo_unreversed_literal_pipeline(cutoff,case):
    # $documents produces literal in-memory documents only: no collection insert/update.
    date={'future':'2026-05-01','equal':cutoff,'past':'2026-04-01','null':None}.get(case)
    doc={'label':'SYNTHETIC '+case,'_reversal':[] if case=='absent' else [{'payment_date':date}]}
    rows=DB.command({'aggregate':1,'pipeline':[{'$documents':[doc]},{'$project':{'_id':0,'label':1,'active':unreversed_at(cutoff)}}],'cursor':{}})['cursor']['firstBatch']
    assert rows==[{'label':'SYNTHETIC '+case,'active':case in ['absent','null','future']}]

def test_UNIT_signed_zero_money_frontend_currency_and_granular_permissions():
    for v in [-0.0,-0.00000001,0]:assert money(v)==0 and math.copysign(1,money(v))==1
    assert javascript({'mode':'money','values':[-0.0,-0.00000001,0,41.23,53.47]})==['₹0.00','₹0.00','₹0.00','₹41.23','₹53.47']
    result=subprocess.run(['node',str(Path(__file__).with_name('trade_permission_unit194.cjs'))],capture_output=True,text=True,check=True)
    assert json.loads(result.stdout)==[False,True,False,False,False]

def test_GET_only_sources_and_grants_before_after():
    before=json.loads((h.OUT/'primary_sources.json').read_text())
    for coll,documents in before.items():
        for doc in documents:assert DB[coll].find_one({'company_id':CID,'id':doc['id']},{'_id':0})==doc
    h.immutable()
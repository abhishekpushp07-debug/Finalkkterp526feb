"""Exact content of real browser partial cutoff exports; no financial writes."""
import re
import pytest
from trade_ui192_resume import t,OUT
from test_supplier_ledger_fix_readonly import parse_excel,pdf_sections

@pytest.mark.parametrize('kind',t.KINDS)
def test_partial_UI_export_exact_cutoff_rows_and_positions(kind):
    owner=t.session()
    d=t.read(owner,'/api/ledgers/'+t.J['parties'][kind],{'from_date':'2026-04-01','to_date':'2026-04-12'})
    x=parse_excel((OUT/(kind+'_partial_UI_export.xlsx')).read_bytes())
    assert {r['field']:r['value'] for r in x['Summary']}==d['summary']
    assert d['summary']['closing_balance']==(61.22 if kind=='labour_contractor' else 73.46)
    assert d['summary']['unapplied_advance']==20.01
    assert len(x['Entries'])==len(d['entries'])
    for ex,row in zip(x['Entries'],d['entries']):
        for key in ['row_id','entity_id','date','debit','credit','balance','site_id']:assert ex[key]==row[key]
        assert row['date']<='2026-04-12'
    text,compact=pdf_sections((OUT/(kind+'_partial_UI_export.pdf')).read_bytes())
    for key,value in d['summary'].items():assert re.sub(r'\s+','',f'{key}{value}') in compact
    for row in d['entries']:assert row['entity_id'] in compact and row['row_id'] in compact
    t.save()
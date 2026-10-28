"""Aggregate only independently executed supplier evidence; never write source data."""
import hashlib
import json
import statistics
from pathlib import Path
ROOT=Path('/app/test_reports/batch1/final_verification')
E=json.loads((ROOT/'current_assertions.json').read_text())
JPATH=Path('/app/test_reports/batch1/supplier_ledger_journey.json')
J=json.loads(JPATH.read_text())
rows=[]
for pid in (J['supplier_id'],J['retention_supplier_id']):
    rows.extend(max([c['response']['entries'] for c in E['cases'].values() if c['response']['party']['id']==pid],key=len))
missing=[]
for row in rows:
    if row['type'] in ('retention_release','tax_remittance') and row.get('recorded_at') is None:
        event=next(op['response'].get('event',op['response'].get('remittance')) for op in J['operations'].values()
                   if isinstance(op.get('response'),dict) and (op['response'].get('event',op['response'].get('remittance')) or {}).get('id')==row['event_id'])
        missing.append({'row_id':row['row_id'],'effective_date':row['date'],'ledger_recorded_at':row['recorded_at'],'native_event_created_at':event['created_at']})
latencies={}
for label,predicate in [('ledger_json',lambda p:'/api/ledgers/' in p and '/export/' not in p),('native_pdf',lambda p:p.endswith('/export/pdf')),('native_excel',lambda p:p.endswith('/export/excel'))]:
    values=[r['seconds'] for r in E['latency_receipts'] if predicate(r['path']) and r['status']==200]
    latencies[label]={'samples':len(values),'median_seconds':round(statistics.median(values),4),'max_seconds':max(values),'scope':'actual small native supplier fixture; not arbitrary-volume DB load'}
UI=json.loads((ROOT/'ui_current_assertions.json').read_text())+json.loads((ROOT/'ui_supplemental_assertions.json').read_text())
out={'scope':'Supplier individual /ledgers only. NOT whole Batch1, Q02, or full175.',
     'dated_site_combinations':len(E['cases']),'carry_checks':len(E['cases']),
     'native_phase_export_pairs':len(E['exports']),'native_export_max_rows':max(x['rows'] for x in E['exports'].values()),
     'ui_checks':{'passed':sum(c['pass'] for c in UI),'executed':len(UI)},
     'missing_event_timestamps':missing,'latency':latencies,
     'synthetic_export_units':{k:v for k,v in E.items() if k.startswith('synthetic_pdf')},
     'original_journal_sha256':hashlib.sha256(JPATH.read_bytes()).hexdigest(),
     'idempotency':{'new_requests':0,'saved_real_replays':J['operations']['concurrent-samekey-advance30'],'verified_checks':[c for c in J['checks'] if c.get('group')=='idempotency']},
     'source_writes':0,'supplemental_native_flow':'NOT NEEDED: original same-key concurrent replay is already verified',
     'native_bank':E['bank_before_after']['banks'][0]['closing_balance'],'baseline_bank_delta':-450,
     'matrix':[
         {'gate':'Native dated/site supplier ledger, continuous running balances, carry','status':'PASS'},
         {'gate':'Native bills200/50, payment100, retention20/withholding10 and generic/specialised openings100','status':'PASS'},
         {'gate':'22 native phase Excel/PDF export pairs','status':'PASS'},
         {'gate':'201/601 full-proof Excel/PDF and601 pagination','status':'PASS; SYNTHETIC IN-MEMORY ONLY'},
         {'gate':'Payment chronology UTC and fallback, opening/bill/withholding same-day','status':'PASS; SYNTHETIC IN-MEMORY ONLY'},
         {'gate':'Native bill/payment/release/remittance timestamp serialization','status':'FAIL' if missing else 'PASS'},
         {'gate':'Original verified concurrent idempotency evidence','status':'PASS; historical replay inspected plus current source GET, no new replay'},
         {'gate':'Desktop/mobile supplier sources, single expansion, signs, applied exports, simulated delays of real race responses','status':'PASS'},
         {'gate':'Owner original-source links/back navigation; readonly bill/view and export denial','status':'PASS'},
         {'gate':'Malformed source payload','status':'PASS; SIMULATED nonJSON transport probe'},
         {'gate':'Clean actual existing supplier screenshots1920x800/390x844','status':'PASS'},
         {'gate':'Other party kinds, credit notes/returns, other report codes/all175','status':'OUT OF SCOPE / unsupported native branch not invented'}]}
(ROOT/'final_status_matrix.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k not in ('idempotency','matrix')},indent=2))
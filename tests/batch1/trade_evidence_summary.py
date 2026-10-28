"""Summarize iteration190 actual execution, preserving original failure logs and source journals."""
import hashlib
import json
from pathlib import Path

ROOT=Path('/app/test_reports/batch1')
JPATH=ROOT/'trade_journey.json'
J=json.loads(JPATH.read_text())
S=json.loads((ROOT/'trade_primary_sources.json').read_text())
UI=json.loads((ROOT/'trade_ui_final/trade_assertions.json').read_text())
PROBE=json.loads((ROOT/'trade_source_ui_probe.json').read_text())
J.setdefault('verification_notes',[]).append({
    'iteration':190,
    'harness_corrections':'Initial export assertion used obsolete Closing Balance table; corrected to current Summary field/value. Initial advance oracle ignored generic unallocated opening cash; corrected explicitly to70/90 +25 before application and70/90 thereafter. Initial UI oracle used unicode minus while actual source uses ASCII minus. Original failed logs/XML retained; no app edits or source balancing.',
    'remaining_defects':['Native contra source_payment_id lost as null ledger reversal_of','Native payment source page bank_name absent despite actual dedicated bank_account_id'],
    'native_capabilities':'Direct labour is not an active party kind. labour_bill maps labour_contractor; subcontractor_bill maps subcontractor. Both can use active generic supplier payment code with explicitly chosen actual party_type. Generic party opening allocation rejected400; liability and unallocated cash stay gross, so zero net ledger does not mean gross positions automatically applied.'})
JPATH.write_text(json.dumps(J,indent=2,default=str))

summary={
 'company':'FU1750','bank_id':J['bank_id'],'bank_opening_id':J['bank_opening_id'],
 'source_counts':{k:len(v) for k,v in S.items()},
 'native_operations':len(J['operations']),
 'journal_request_receipts':len(J['requests']),
 'original_supplier_journal_sha256':hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest(),
 'supplier_journal_unchanged':hashlib.sha256((ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest()==J['original_supplier_journal_sha256'],
 'ui_assertions':{'pass':sum(r['pass'] for r in UI),'total':len(UI),'source_bank_failures':sum(not r['pass'] for r in PROBE)},
 'small_native_read_latency_seconds':J.get('latency'),
 'independent_input_math':{
   'labour_contractor':{'dated_opening_liability':70,'native_service_billed_gross':302,'withheld_tax':10,'party_cash_net':362,'tax_cash':10,'total_bank_outflow':372,'same_day_refund_and_repayment':20,'final_net_balance':0,'gross_generic_opening_liability_unallocated':70,'gross_unallocated_cash_after_advance_use':70},
   'subcontractor':{'dated_opening_liability':90,'native_service_billed_gross':398,'withheld_tax':15,'party_cash_net':473,'tax_cash':15,'total_bank_outflow':488,'same_day_refund_and_repayment':30,'final_net_balance':0,'gross_generic_opening_liability_unallocated':90,'gross_unallocated_cash_after_advance_use':90},
   'bank':'2000 - (70+230+47+25) - (90+310+63+25) =1140. Refund/repaid held20/30 net0. Tax remittance is bank cash but not second party liability reduction or service cost.'},
 'party_matrix':{
   'labour':{'capability':'Unavailable native kind in FU1750; no labour party/bill/payment created','tested':['live party/bill/payment masters','native ledger party-type picker absence'],'untested':['all direct-labour entry/lifecycle/date/source/export/scope gates; unsupported without native party kind']},
   'labour_contractor':{'party_id':J['parties']['labour_contractor'],'native_bill_type':'labour_bill','tested':['zero','dated party opening','before/effective/after dates','opening allocation rejection with no cash','native financial-only service bills','siteB distinct47','partial/full payable','retention release20','tax remittance10','unapplied advance25 then explicit allocation','same-day refund20 and repay','source rows/order/carry/proofs','XLSX/PDF values and IDs','two existing A-only actors allowedA/deniedB','crosscompany owner404','native replay same ID no extra cash','desktop1920x800/mobile390x844 source navigation/overflow'], 'blocked':['refund original source pointer','original payment bank-name display'],'untested':['UI-native bill/payment creation and mutation forms; writes were via real APIs','restricted actor browser navigation; API permissions tested','specialised supplier_retention/supplier_tax opening kinds for contractor','independent work-earned/measurement source and cost-report consumers; bills are recorded native liabilities, not independent earned-work proof','legacy cash-only contractor sources with unknown earned liability','attachment proof/content','separate return/credit-note unsupported routes','large native volume/concurrency (only small repeated API requests tested)']},
   'subcontractor':{'party_id':J['parties']['subcontractor'],'native_bill_type':'subcontractor_bill','tested':['same native gates as labour_contractor with opening90/billA310/retention30/tax15/siteB63/advance25/refund30 distinct amounts'],'blocked':['refund original source pointer','original payment bank-name display'],'untested':['same explicit untested gates as labour_contractor']}
 },
 'mocked':'NONE. Real public business APIs and read-only Mongo source proof; no third-party integration involved.',
 'complete':False
}
(ROOT/'trade_evidence_summary.json').write_text(json.dumps(summary,indent=2))
report={
 'summary':'Iteration190: native labour_contractor/subcontractor API source-to-ledger lifecycles exercised in FU1750 with isolated bank. 15 focused backend cases pass;2 added refund-lineage cases fail. Main UI94/94 assertions pass;2 source-bank probes fail. Direct labour unavailable. No app edits, reseed, credentials/grants changes, cleanup or source deletion; Batch1 NOT complete.',
 'backend_issues':{'critical':[], 'minor':[
    {'endpoint':'GET /api/ledgers/{party_id} and ledger exports','issue':'Both real refund rows expose reversal_of:null while native payments hold source_payment_id. labour contra627dd746-4ca9-4d12-9c58-3a4653ac4a5f links3b5f0778-7d61-4587-a3e3-811460f47bf9; subcon contra89469d06-ed61-461b-86f5-4301abc34193 links39c56f10-4d49-467f-bf79-b4b6cdfbc369. Amounts/order correct; original-source lineage missing.'},
    {'endpoint':'GET /api/payments/{payment_id}','issue':'Native detail DTO omits bank_name for known dedicated bank dcef9a74-77ef-46dc-b997-9cdf84e8f984. Source pages for both tested payments show Bank:- instead of B1TradeJourney Bank.'}]},
 'frontend_issues':{'ui_bugs':[{'component':'PaymentDetailPage Bank card reached through /ledgers original source','issue':'Known bank is displayed as dash for both contractor sources. API supplies bank_account_id but no bank_name.','selector':'PaymentDetailPage Bank informational card (no data-testid)','priority':'MEDIUM'}], 'integration_issues':[{'flow':'Refund source lineage in ledger/export DTO','issue':'trade_ledger reads reversal_of but native reverse_payment persists source_payment_id; reference number in remarks is not the original source ID.','affected_selectors':['ledger-ref-payment:627dd746-4ca9-4d12-9c58-3a4653ac4a5f:payment_reversal','ledger-ref-payment:89469d06-ed61-461b-86f5-4301abc34193:payment_reversal']}], 'design_issues':[]},
 'test_report_links':['/app/tests/batch1/trade_ledger_journey.py','/app/tests/batch1/test_trade_ledger_readonly.py','/app/tests/batch1/trade_ledger_ui.py','/app/tests/batch1/trade_source_ui_probe.py','/app/test_reports/pytest/iteration190_trade_final.xml','/app/test_reports/pytest/iteration190_trade_lineage.xml','/app/test_reports/batch1/trade_evidence_summary.json','/app/test_reports/batch1/trade_journey.json','/app/test_reports/batch1/trade_primary_sources.json','/app/test_reports/batch1/trade_ui_final/trade_assertions.json','/app/test_reports/batch1/trade_source_ui_probe.json'],
 'action_items':['Project native source_payment_id into ledger reversal_of (and exports); preserve contra IDs/date and original financial sources. Retest2 failing lineage cases.','Enrich tenant-authorized payment detail bank_name or resolve exact bank account in source detail; add bank card testid. Verify both source pages.','Do not certify Batch1: direct labour unavailable and explicit per-kind untested gates remain in trade_evidence_summary.json. Do not rerun full175/supplier writes or broaden grants.'],
 'critical_code_review_comments':['trade_ledger.py:29 maps reversal_of from nonexistent native field; supplier_report_sources.py already projects source_payment_id, so mapping loses available lineage.','transactions.py:get_payment enriches site/party but not bank; PaymentDetailPage.js:146 relies only on payment.bank_name, producing observed missing custody label.'],
 'updated_files':['/app/tests/batch1/trade_ledger_journey.py','/app/tests/batch1/test_trade_ledger_readonly.py','/app/tests/batch1/trade_ledger_ui.py','/app/tests/batch1/trade_source_ui_probe.py','/app/tests/batch1/trade_evidence_summary.py','/app/test_reports/iteration_190.json'],
 'success_rate':{'backend':'15/17 cases across final focused+lineage runs (88.2%); native amount/scope cases15/15','frontend':'94/96 assertions including separate2 source-bank probes (97.9%)'},
 'seed_data_creation':'Small native isolated B1TradeJourney fixture only: counts/IDs in trade_evidence_summary.json. Bank dated opening2000; final1140. Two parties; no reset/reseed, no cleanup/deletes. Original supplier journal SHA unchanged; no writes to supplier bank.',
 'retest_needed':True,'should_main_agent_self_test':True,
 'context_for_next_testing_agent':'Resume only from trade_journey.json stable keys. Run readonly pytest; do NOT rerun journey setup routinely. Generic party opening cannot receive bill allocation; gross70/90 liabilities and unallocated opening cash remain separate at net0. Native paid amounts are liability settlements, NOT direct expenses. Native service bills302/398 are separate from party cash362/473, remitted tax10/15 and dated openings70/90; no independent work-earned/measurement source certified. Main UI final94/94; original harness failures retained in initial logs/XML. Remaining gates and exact source IDs are in trade_evidence_summary.json. No APIs500, integrations MOCKED or credentials persisted.',
 'rca of the issue':'Refund reproduction: compare GET /api/payments/{contra_id} source_payment_id with GET /api/ledgers/{party_id} matching payment_reversal row reversal_of. Native field is already queried but wrong key mapped in trade_ledger. Bank reproduction: expand ledger partial-payment row→Open original→PaymentDetailPage Bank:-; known bank master exists and native DTO bank_account_id matches, but get_payment omits bank_name. No source or financial mutation needed for either fix.'
}
Path('/app/test_reports/iteration_190.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:summary[k] for k in ['source_counts','native_operations','journal_request_receipts','supplier_journal_unchanged','small_native_read_latency_seconds','ui_assertions']},indent=2))
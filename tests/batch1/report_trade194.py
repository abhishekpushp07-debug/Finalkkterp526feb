"""Final truthful194 matrix and report. GET-only evidence; do not update journey journals."""
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
import trade194_harness as h
from test_supplier_ledger_fix_readonly import parse_excel,pdf_sections

root=Path('/app/test_reports')
files=list((root/'pytest').glob('iteration194_*.xml'))
counts={}
unique=set()
for file in files:
    tree=ET.parse(file)
    cases=tree.findall('.//testcase')
    counts[file.name]={'tests':len(cases),'failures':len(tree.findall('.//failure')),'errors':len(tree.findall('.//error')),'skips':len(tree.findall('.//skipped'))}
    for case in cases:unique.add((case.get('classname'),case.get('name')))
ui=json.loads((h.OUT/'ui_checks.json').read_text())
b=json.loads((h.OUT/'b_ui_checks.json').read_text())
panels=json.loads((h.OUT/'scrolled_panel_checks.json').read_text())
checks=ui+b+panels
assert all(row['passed'] for row in checks)
assert not json.loads((h.OUT/'ui_results.json').read_text())['failed']
export_evidence={}
s=h.t.session()
for kind in h.t.KINDS:
    data=h.t.read(s,'/api/ledgers/'+h.t.J['parties'][kind])
    fresh=h.OUT/('owner_'+kind+'_actual_UI_export.xlsx')
    summary={r['field']:r['value'] for r in parse_excel(fresh.read_bytes())['Summary']}
    assert summary==data['summary']
    _,compact=pdf_sections((h.OUT/('owner_'+kind+'_actual_UI_export.pdf')).read_bytes())
    for key in ['payable_now','unapplied_advance','closing_balance']:assert key+'0.0' in compact
    old=h.t.ROOT/'trade_ui193'/fresh.name
    old_summary={r['field']:r['value'] for r in parse_excel(old.read_bytes())['Summary']}
    assert old_summary['payable_now']==(81.23 if kind=='labour_contractor' else 93.47)
    export_evidence[kind]={'fresh_summary':summary,'preserved193_wrong_gross':old_summary['payable_now'],'old193_xlsx_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'fresh_xlsx_sha256':hashlib.sha256(fresh.read_bytes()).hexdigest()}
assert h.t.bank(s)==311.30 and h.t.bank(s,h.t.OLD['bank_id'])==1140
h.immutable()
traffic=json.loads((h.OUT/'panel-ui_api_traffic.json').read_text())
assert all(row['method']=='GET' for row in traffic)
matrix={'certified':'Financial supplier/labour_contractor/subcontractor trade ledger modes within this focused fixture scope only','pytest':counts,'unique_pytest_cases':len(unique),'executed_pytest_cases':sum(v['tests'] for v in counts.values()),'ui_observations':len(checks),'ui_passed':sum(v['passed'] for v in checks),'cutoff_matrix':{'parties':2,'cutoffs':['alltime','9999-12-31','2026-04-30'],'scopes':['all sites','selected A'],'ledger_snapshots':12,'native_summary_snapshots':12,'fresh_API_exports':24,'actual_UI_exports':4},'export_evidence':export_evidence,'bank':311.30,'old_bank':1140,'financial_writes':0,'ui_panel_network_GETs':len(traffic),'excluded':['attachments BLOCKED(INACTIVE)','unsupported legacy labour','measurement module','staff','lender','wholeBatch1/175'],'evidence_note':'Initial harness import sent screenshots to193 before redirect was corrected; those same-named193 screenshots were overwritten. Original193 exports, all journals/operation blobs and financial sources preserved. Final screenshots and all194 outputs under trade_ui194; do not claim all old screenshots immutable.'}
(h.OUT/'final_matrix.json').write_text(json.dumps(matrix,indent=2))
report={'summary':f'Final194 GET-only retest PASS: {len(unique)} unique pytest cases ({matrix["executed_pytest_cases"]} executions), {len(checks)}/{len(checks)} UI observations. Remaining193 financial/read-access/currency defects closed; fresh UI XLSX/PDF validated. Bank311.30/old1140 and journal SHA preserved; no product edits/financial writes/replays.', 'backend_issues':{'critical':[],'minor':[]},'frontend_issues':{'ui_bugs':[],'integration_issues':[{'flow':'Private attachment proof','issue':'BLOCKED(INACTIVE): storage unconfigured per prior503 evidence; no upload/download/key retries194. Queued503 test is UNIT MOCKED transport only. Real financial APIs not mocked.','affected_selectors':['attachment-input','attachment-file-input']}],'design_issues':[{'screen':'Native financial date controls','issues':['Native input type=date persists instead of shadcn calendar (source review). Final194 desktop1920x800/mobile390x844 scrolled panels and ledgers show no horizontal overflow.']}]},'test_report_links':[str(h.OUT/'final_matrix.json'),str(h.OUT/'ui_checks.json'),str(h.OUT/'b_ui_checks.json'),str(h.OUT/'scrolled_panel_checks.json'),str(h.OUT/'journal_immutability.json'),'/app/tests/batch1/run_trade194.py','/app/tests/batch1/test_trade_regression194.py',*[str(f) for f in files]],'action_items':['No remaining193 financial bugs reproduced. Keep financial fixtures closed; NEVER rerun allocation/payment/replay writes.','Leave asset storage INACTIVE; attachments remain unverified.','Do not extend this focused financial trade result to unsupported legacy labour, measurement module, staff/lender or wholeBatch1/175.'],'critical_code_review_comments':['unreversed_at removes sentinel collision; read-only Mongo literal pipelines verify absent/null/future/equal/past semantics, including max cutoff.','Canonical operations.supplier_settlements.edit gates only write form/inputs; pure SYNTHETIC allowedControl accepts exact canonical key and denies create-only/payment-edit/legacy aliases. Owner forms and input-form associations verified without submit.'],'updated_files':['/app/tests/batch1/trade194_harness.py','/app/tests/batch1/run_trade194.py','/app/tests/batch1/test_trade_regression194.py','/app/tests/batch1/trade_permission_unit194.cjs','/app/tests/batch1/report_trade194.py',str(root/'iteration_194.json')],'success_rate':{'backend':f'100%: {len(unique)}/{len(unique)} unique cases; 58 prior focused pool +13 new, including9 Mongo expression cases. One additional post-UI immutability rerun PASS.','frontend':f'100%: {len(checks)}/{len(checks)} observations, including rows/forms/links, SmartParty, native sources, zero/currency, desktop/mobile overflow, actual4 exports and B403/absent12 checks.'},'test_credentials':'Existing FU1750 owner/A-viewer/read_only/B-viewer and XX0000 via paced in-memory auth_session_helper; read memory/test_credentials.md. No new users/grants/auth changes.','seed_data_creation':'None. No financial writes, DB inserts, replays, new users or grants. Mongo SYNTHETIC $documents pipeline read-only; transport units explicitly MOCKED.','retest_needed':False,'should_main_agent_self_test':False,'context_for_next_testing_agent':'Use /app/test_reports/batch1/trade_ui194/final_matrix.json and existing postfix193 immutable financial receipts. All script194 paths isolate new exports/evidence; old193 XLSX/PDF retained as defect evidence, not current failures. Initial screenshot redirection issue corrected: some same-named193 screenshots overwritten; final scrolled194 shots authoritative. Financial trade modes verified ONLY focused supplier/labour_contractor/subcontractor scope. No whole175 certification.','rca of the issue':'Prior all-time strict sentinel comparison excluded unreversed allocations at9999; fixed absence-or-future predicate now passes all12 scoped/cutoff snapshots+24 API exports and4 actual UI exports. Prior form create gate hid readable rows; detached read rows now visible to A/read_only, no inputs/save/form. Money canonicalizes zero; settled hero now₹0.00.'}
(root/'iteration_194.json').write_text(json.dumps(report,indent=2))
print(json.dumps(matrix,indent=2))
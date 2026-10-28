"""Summarise executed191 evidence only; never turns known failure probes into feature passes."""
import json
from pathlib import Path
from trade_ui_journey import ROOT,OUT,J,KINDS,save

matrix={}
for kind in KINDS:
    matrix[kind]={
        'party_id':J['parties'][kind],
        'tested':[
            'Earlier source bank/negative-margin fix and inline Reverses->exact original payment at1920x800/390x844;44 final assertions pass, no overflow',
            'Actual generic payment form saved20.01; request/response/nativeID persisted; source GET amount/date/site/party/bank/cost_basis exact',
            'Native specialised retention40 effectiveApr2 and tax7 effectiveApr3 created/posted/verified via existing APIs; original opening drilldowns own dates',
            'Actual opening UI retention release40 Apr11; no cash; released payable40',
            'Actual opening UI tax remit7 Apr14; one native cash event; taxdue7->0, partybalance unchanged',
            'Ledger cutoffApr1/2/3/11/12/14, carryApr12, excludedSiteB; gross payable40 vs unapplied20.01 vs net19.99 kept separate',
            'Real desktop Excel/PDF downloads and API exports contents match full source IDs/row IDs/exactpaise/summary; no download-only certification',
            'Existing A-only viewer+read-only browsers allowed A originals and excluded B rows desktop/mobile; direct B original403, no content or cash change',
            'New ledger/opening/payment source desktop/mobile layouts no overflow'
        ],
        'blocked':[
            'UI-native service bill41.23/53.47: no free-text service line; actual submit400 item_name required. No bill/native liability/sourceID created; no API fallback or stock fiction',
            'Apply generic20.01 payment: PaymentDetailPage hides settlement panel for both contractor kinds. Source remains unallocated; partial/full applied gate NOT passed',
            'Native opening Pay released amount19.99: actual UI request400 Invalid payment_type supplier_payment; no cash/allocation. Full retention payment remains outstanding',
            'Private attachment upload/view/download/access503 credentials not configured; attempted once on labour-contractor saved payment; shared storage blocker applies both'
        ],
        'N_A':[
            'Independent work-measurement/earned-work module absent; bills are recorded liabilities only',
            'Separate return/credit-note module absent; no fictitious source created',
            'Unknown historical cash-only balances not manufactured into bills/cost'
        ],
        'not_tested':['Mobile bill/payment financial submissions; actual creation attempted/performed desktop only','Large volume/concurrency; staff/lender Batch1 families remain separate'],
        'final_facts':{'retention_held':0,'retention_released_payable':40,'tax_due':0,'generic_cash':20.01,'unapplied_cash':20.01,'net_ledger':19.99,'service_bills_created':0,'native_retention_payments_created':0,'earned_work_certified':False}
    }
matrix['labour']={'N_A':['Native direct labour kind unavailable in FU1750; no unsupported party/master kind seeded']}
latest={r['label']:r for r in J['checks']}
J['final_latest_assertions']=list(latest.values())
J['final_gate_matrix']=matrix
J['final_fixture_cash']={'bank_id':J['bank_id'],'master_creation_opening':0,'dated_opening':500,'ordinary_payments':40.02,'tax_remittances':14,'retention_payment':0,'service_bill_payments':0,'expected_actual_bank':445.98,'equation':'500 - 2*20.01 - 2*7 =445.98','original_full311_30_plan_achieved':False,'old_trade_bank':1140,'supplier_journal_unchanged':True}
J['harness_corrections']=['Initial date assertion expected16/03/2026 instead of actual correctly formatted16 Mar2026; fixed test and44/44 final rerun passed','Native HTML bank option visibility wait corrected to attached; no app edits or repeated financial writes','Missing contractor allocation selectors are genuine absence, not a selector workaround; stopped affected branch']
J['complete']=False;save()
(OUT/'gate_matrix.json').write_text(json.dumps(matrix,indent=2))
report={
 'summary':'Batch1 trade191 only: old regression17/17PASS; new isolated UI/native source suite11PASS4FAIL. Verified fixed bank/lineage/layout44/44 and exact ledger/export/access journeys. Found three actionable journey defects; private attachment integration503 blocked. No application edits, auth/grant changes, source deletes, reseed or financial API fallback. Batch1 NOT certified.',
 'backend_issues':{'critical':[
  {'endpoint':'POST /api/opening-balances/{retention_id}/settlements','issue':'Actual native UI pay19.99 returns400 Invalid payment_type supplier_payment for BOTH kinds. opening_settlements.py:67 hardcodes supplier_payment but live FU1750 master uses supplier. Failed inputs/cash unchanged are retained.','priority':'HIGH'},
  {'endpoint':'POST /api/payments/9c34c69a-96b7-48f8-8309-0acc1493c601/attachments','issue':'Real UI TESTsupportPDF upload503 Document storage credentials are not configured. Runtime object_storage.session_key missing EMERGENT_LLM_KEY; existing known inactive integration. Viewing/download/access remain BLOCKED.','priority':'HIGH'}], 'minor':[]},
 'frontend_issues':{'ui_bugs':[
  {'component':'BillFormPage service-only bills','issue':'Both Labour Bill/Subcontractor Bill screens expose only material-master SmartItemSelector; cannot supply native free-text service item_name or opt out of inventory. Actual41.23/53.47 submissions400 item_name required. No bill IDs created.','selector':'[data-testid="bill-form-page"] [data-testid^="smart-item-"][role="combobox"]','priority':'HIGH'},
  {'component':'PaymentDetailPage contractor allocation','issue':'Saved UI20.01 payments cannot be applied: supplier-only render guard omits SupplierSettlementPanel for labour_contractor/subcontractor. Payable40 and unapplied20.01 remain gross; net19.99 is NOT full settlement.','selector':'[data-testid="supplier-settlement-panel"] (absent)','priority':'HIGH'}],
 'integration_issues':[
  {'flow':'Opening retention payment','issue':'Existing Pay released amount form sends valid action/date/bank/amount but adapter hardcodes invalid tenant payment type;400 before native payment creation.','affected_selectors':['opening-settlement-action','opening-settlement-submit','opening-specialised-error']},
  {'flow':'Private attachment support proof','issue':'Native upload503; no document metadata created, no view/download/access success claimed. No storage fallback.','affected_selectors':['attachment-input','upload-attachment-btn']}
 ],'design_issues':[]},
 'test_report_links':[
  '/app/tests/batch1/trade_ui_journey.py','/app/tests/batch1/test_trade_ui191_readonly.py','/app/tests/batch1/trade_ui191_report.py',
  '/app/test_reports/pytest/iteration191_trade_readonly.xml','/app/test_reports/pytest/iteration191_trade_UI_sources.xml',
  str(ROOT/'trade_ui_journey.json'),str(OUT/'gate_matrix.json'),str(OUT/'primary_sources.json'),
  str(OUT/'fixes_final.log'),str(OUT/'bills.log'),str(OUT/'remaining_final.log'),str(OUT/'tax.log'),str(OUT/'ledger.log'),str(OUT/'actors.log'),str(OUT/'attachment.log'),str(OUT/'pytest.log')
 ],
 'action_items':[
  'Expose real nonphysical/free-text service bill lines with explicit track_inventory:false; preserve material paths. Resume new party IDs for41.23/53.47 actual UI bill/save/source/export journeys after fix, no API fallback.',
  'Render contractor settlement allocation controls on native payment details with existing permission checks; apply existing saved20.01 (do NOT create replacements). Verify partial/full original dated allocations and no extra bank debit.',
  'Resolve active native tenant payment type in opening retention pay instead of hardcoded supplier_payment; retry only confirmed rejected intent with a NEW attempt key, preserving failed receipts. Current payable40 each needs actual settlement.',
  'Keep private attachment viewing/download/access marked BLOCKED while secure storage is inactive; do not request/change skipped keys or fake source documents.',
  'Do not certify wholeBatch1/all175; staff/lender remain. Preserve old bank1140, parties and immutable supplier journal.'
 ],
 'critical_code_review_comments':[
  'BillFormPage.js:403-411 + SmartSelectors.js:94-100 provide only master item selection. transaction_validation.py:35 requires item_name and43-46 treats item_id as stock. Native financial-only service is supported in API but not UI.',
  'PaymentDetailPage.js:187 compares party_type strictly to supplier, unlike BillDetailPage all payable-kind guard. This hides allocation and reconciliation on tested contractor sources.',
  'opening_settlements.py:67 hardcoded payment_type supplier_payment conflicts with transactions.py:670-673 active tenant master validation. Fix adapter resolution, not masters/grants.',
  'PreSubmitAttachments.js:202-207 ignores fetch response.ok and would count HTTP failures as upload successes (static finding; executed upload here used detail AttachmentManager and correctly surfaced503).',
  'BillFormPage caller data-testid bill-party/line-item-0 is not forwarded by SmartPartySelector/SmartItemSelector; used exact existing visible text and actual generated testids without app edits.'
 ],
 'updated_files':['/app/tests/batch1/trade_ui_journey.py','/app/tests/batch1/test_trade_ui191_readonly.py','/app/tests/batch1/trade_ui191_report.py','/app/test_reports/batch1/trade_ui_journey.json','/app/test_reports/iteration_191.json'],
 'success_rate':{'backend':'Old17/17PASS; new11/15PASS (73.3%),4 retained UI-gate failures; combined28/32 (87.5%). No unexplained500.','frontend':'Fixed source/lineage/layout44/44; actor40/40 + bank preservation; new financial gates service bills0/2, generic payment creation2/2, allocation0/2, opening release2/2, opening pay0/2, tax remit2/2, attachment0/1. Do NOT equate successful failure probes with feature coverage.'},
 'test_credentials':'Reused existing FU1750 owner and cached/paced existing A-viewer/read-only/B-viewer sessions from auth_session_helper; credentials file read. No new users/grants/tokens persisted.',
 'seed_data_creation':'Authorised isolated native fixture: TWO B1TradeUi parties, ONE B1TradeUi bank createdopening0 then datedopening500 Apr1; retention40 Apr2 +tax7 Apr3 each;2actualUIpayments20.01 Apr12,2UIretention releases40 Apr11,2UItaxremittances7 Apr14. No bills/retention payments created because failures. Failed TESTsupport upload created no attachment metadata. Bank445.98, payable40/advance20.01/net19.99 each; oldbank1140 +supplierjournal SHA preserved.',
 'retest_needed':True,'should_main_agent_self_test':False,
 'context_for_next_testing_agent':'Resume trade_ui_journey.json IDs, NEVER rerun fixture setup/replace posted successes. Failed400operations are frozen; add NEW explicitly-labelled retry attempt keys only after main fixes and confirmation no persisted source. Saved payments20.01 are unallocated and must be UI-applied, not recreated. Retention released40 still payable40 each, taxdue0. Proposed fullbank311.30 NOT reached; blocked-branch445.98 is500-40.02-14, not a changed golden goal. Original supplier SHA84fcf25877266f5d60b0da8c0467e56fb4059d29eff3b106dca149d79f3579cf unchanged. Existing17-case verifier includes same-intent replay but no new cash/source. Main app changes preexisted this testing run; no app edits made here. Screenshots and complete request/response evidence in trade_ui191; matrix distinguishes tested/BLOCKED/N_A.',
 'rca of the issue':{'service_bill':'No free-text item_name/track_inventory control in native form, so service attempts missing item_name correctly rejected400; selecting material master would invent stock, deliberately not done.','allocation':'Supplier-only UI guard hides panel, source GET allocations[] and gross payable40/unapplied20.01 prove incomplete application. No API fallback used.','native_opening_pay':'Hardcoded supplier_payment invalid against company active supplier master;2validUIinputs400, DBpaycount2only generic, no retentioncash.','attachment':'503 explicit missing storage credentials; backend.out.log42846 confirms native attachment upload503; object_storage.py24-26 fails closed. Initial date/nativeoption test mistakes archived and corrected, not app failures.'}
}
Path('/app/test_reports/iteration_191.json').write_text(json.dumps(report,indent=2))
print('REPORT /app/test_reports/iteration_191.json',flush=True)

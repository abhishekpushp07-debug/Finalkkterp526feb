"""Executed192-only report and matrix; preserve frozen191 and original completion oracle."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from trade_ui192_resume import t,OUT,frozen

results={}
for name,file in [('native','iteration192_native_sources_final.xml'),('pricing_UNIT','iteration192_pricing_unit.xml'),('partial_exports','iteration192_partial_exports_final.xml'),('old_trade','iteration192_old_trade17.xml'),('supplier_readonly','iteration192_supplier_readonly.xml')]:
    cases=ET.parse('/app/test_reports/pytest/'+file).getroot().findall('.//testcase')
    results[name]={'total':len(cases),'passed':sum(c.find('failure') is None and c.find('error') is None and c.find('skipped') is None for c in cases),'failed':[c.attrib['name'] for c in cases if c.find('failure') is not None or c.find('error') is not None]}

matrix={}
for kind,amount in [('labour_contractor',41.23),('subcontractor',53.47)]:
    bill=t.J['operations'][kind+'-service-bill-UI-retry192']['response']['bill']['id']
    retention=t.J['operations'][kind+'-supplier_retention']['response']['entry']['id']
    cash=t.J['operations'][kind+'-partial-payment-UI']['response']['payment']['id']
    retention_cash=t.J['operations'][kind+'-supplier_retention-pay-UI-retry192']['response']['payment']['id']
    matrix[kind]={
        'source_ids':{'party':t.J['parties'][kind],'service_bill':bill,'retention_opening':retention,'existing_cash2001':cash,'new_cash1999':retention_cash},
        'tested':[
            f'REAL browser free-text service bill saved{amount:.2f} Apr10; exact POST200 and GET source identity/line amounts; track_inventory=false; no stock_transactions',
            'Bill form defaults service/work and editable unit; two-decimal initial payable. Read-only edit load preserves service flag, name and rate; never resubmitted',
            'REAL opening UI pay19.99 Apr13 through existing bank/master; POST200 before DOM wait; one native payment allocated19.99; old400 receipt retained and no failed-payment source persisted',
            'Existing20.01 original cash payment retained Apr12; amount/date/bank/site/party and source IDs unchanged; currently allocations[]',
            'API dated opening positions Apr2/3/11/12/13/14 separate held/released/tax; current retention20.01, tax0, servicebill fully unpaid',
            'Input-derived ledger cutoffs Apr1/2/3/10/11/12/13/14, carry Apr12, continuous row amounts, source IDs, matched reconciliation, SiteB exclusion',
            'REAL browser partial cutoff Apr1-Apr12 Apply and final all-date Excel/PDF downloads; parsed every row/ID/date/site/paise/summary matches scoped native data',
            'Owner, existing SiteA viewer and read-only browser ledger->exact bill/payment popup->return journeys desktop/mobile; opposing-site originals403/no exposed content',
            'Existing actor API source and export permission-positive/negative contracts and SiteB source403; no grants changed',
            'Ledger, payment detail, visible allocation panel, service bill detail/form, opening-pay and source-Pay form at1920x800/390x844: no horizontal page or testid-element overflow',
            'Existing old Reverses->exact original source bank/date/party/paise/site links desktop/mobile;44 assertions passed; old bank1140 preserved'
        ],
        'blocked':[
            'Apply EXISTING20.01 to retention opening: panel now renders, but GET supplier-settlements/{party} returns only new service bill, not specialised opening; allocation input absent. No allocation PUT/fallback or replacement cash attempted',
            "Native bill Pay autofill sets invalid labour_payment/subcontractor_payment; REAL source form POST400. No payment persisted; no manual type override, new master or financial API fallback",
            'Original source bill totals/rates/payable and settlement panel amounts round away paise (41.23->₹41,53.47->₹53,20.01->₹20)',
            'Settlement API net_due ignores dated openings while subtracting opening cash:1.23/13.47 rather than ledger41.23/53.47; distinct from UI formatting error',
            'Private attachment actual upload/view/download/access remain BLOCKED(INACTIVE). Prior503 retained; zero live upload retries and no secret requests/changes'
        ],
        'N_A':['No independent earned-work measurement certification; source bills record liabilities only','No invented material receipts or stock for service work','Absent separate return/credit-note module not manufactured','Native direct labour kind unavailable; no unsupported master/party created'],
        'not_tested':['Successful service bill payment+allocation and fully closed positions (blocked)','Mobile financial SUBMIT (submissions desktop only; mobile forms/layout tested)','Live queued attachment503 transport; UNIT function test only, explicitly SIMULATED','Staff/lender Batch1 families and whole175 certification'],
        'final_facts':{'service_bill_amount':amount,'service_bill_unpaid':amount,'retention_held':0,'retention_payable':20.01,'tax_due':0,'cash_party_total':40,'unapplied_cash':20.01,'gross_payable':round(amount+20.01,2),'net_ledger':amount,'settlement_API_net_due':round(amount-40,2),'full_original_zero_goal_achieved':False}
    }
matrix['UNIT']={'tested':['Production priceBillLine/priceBill: two qty0.1×rate0.05 lines each0.01/subtotal0.02; perline50%tax each0.01; rounded charges0.03,flat/percent discount0.01,GST0.01,grand0.07; exact native BillRequest create/edit validator match','Material line explicit true/false and omitted physical flag preserved/inferred in production native schema (UNIT, not a DB stock journey)','SIMULATED production uploadQueuedFiles HTTP503 transport yields success0/failed1; NO live upload or storage integration certification']}

cash={'bank_id':t.J['bank_id'],'opening':500,'ordinary_cash2001':40.02,'retention_cash1999':39.98,'tax_cash':14,'service_bill_cash':0,'actual_bank':406,'original_required_bank':311.30,'target_equation':'500-(41.23+53.47+80+14)=311.30','remaining_missing_service_cash':94.70,'current_equation':'500-40.02-39.98-14=406','old_bank':1140,'supplier_journal_sha':hashlib.sha256((t.ROOT/'supplier_ledger_journey.json').read_bytes()).hexdigest(),'complete':False}
latest={c['label']:c for c in t.J['checks'][len(json.loads(frozen.read_text())['checks']):]}
layout=[c for c in latest.values() if 'overflow' in c['label']]
t.J.setdefault('postfix192',{}).update(final_gate_matrix=matrix,final_fixture_cash=cash,pytest=results,latest_checks=list(latest.values()),complete=False,served_asset='main.f212a03f.js',historical191_fields_notice='Top-level final191 fields are frozen historical intermediate facts. postfix192 is current; original goal311.30 is unchanged.')
t.J['current_evidence_key']='postfix192';t.save()
(OUT/'gate_matrix.json').write_text(json.dumps(matrix,indent=2))
(OUT/'final_cash.json').write_text(json.dumps(cash,indent=2))

report={
 'summary':'Trade192 RESUME only: REAL UI saved2service bills41.23/53.47 (no stock) and2native retention payments19.99. Existing20.01 allocation still blocked by missing opening rows; native source Pay rejects invalid legacy types400; source paise display still wrong. Original zero/311.30 goals NOT met (bank406). Final pytest53/58PASS: new11/16,UNIT6/6,partial exports2/2,old trade17/17,supplier17/17. No app edits, auth/master/grant changes, financial API fallback, deletes, reseed or live attachment retry. WholeBatch1 NOT certified.',
 'backend_issues':{'critical':[
  {'endpoint':'GET /api/supplier-settlements/{party_id}?site_id=SiteA','issue':'Omits posted supplier_retention/tax opening DTOs. Contractor panel now exists but no opening allocation rows, so saved20.01 cannot be applied. Same endpoint computes net_due1.23/13.47 versus true ledger41.23/53.47 (missing40 opening liability each).','priority':'HIGH'},
  {'endpoint':'POST /api/payments (native source Pay forms)','issue':"REAL bill->Pay UI41.23/53.47 receives400 Invalid payment_type labour_payment/subcontractor_payment; FU1750 active codes lack both. Backend correctly rejects stale frontend autofill; no persisted payment/cash. Do not change tenant masters to pass.",'priority':'HIGH'}],
  'minor':[{'endpoint':'POST /api/payments/{id}/attachments (prior191 evidence only)','issue':'Known503 storage credentials unconfigured; remains BLOCKED(INACTIVE). Not retried192; no keys requested/changed.'}]},
 'frontend_issues':{'ui_bugs':[
  {'component':'PaymentFormPage source bill Pay','issue':'linkedBillId effect hardcodes legacy labour_payment/subcontractor_payment instead of active tenant master. Exact existing source navigation and submit400 reproduced both; service payment/allocate/full-settlement gates fail.','selector':'[data-testid="bill-pay-released"], [data-testid="payment-type"], [data-testid="payment-save-error"]','priority':'HIGH'},
  {'component':'BillDetailPage/BillLiabilityPanel/SupplierSettlementPanel','issue':'Shared services/api.js formatCurrency has0fraction digits. Original41.23/53.47 sources and payable/rate show₹41/₹53; panel20.01 shows₹20. Ledger/payment amount are exact.','selector':'[data-testid="bill-total"], [data-testid="bill-position-payable-now"], [data-testid="settlement-unallocated"], [data-testid="payment-allocation-remainder"]','priority':'HIGH'},
  {'component':'BillFormPage SmartPartySelector','issue':'Caller now passes testId=bill-party but SmartPartySelector ignores that prop and emits no data-testid. Stable bill-party/search/option IDs still absent. Actual visible controls worked; no application edits made.','selector':'[data-testid="bill-party"] (absent)','priority':'LOW'}],
  'integration_issues':[{'flow':'Apply existing20.01 to released retention opening','issue':'Visible SupplierSettlementPanel is fixed for contractors, but underlying list excludes specialised openings; settlement-allocate-{opening_id} never exists. Saved payments remain unallocated. No fallback/replacement payment used.','affected_selectors':['supplier-settlement-panel','settlement-allocate-b1ee92e9-e590-4013-aa37-6f92d547e13b','settlement-allocate-e7ed63c8-9f8b-44b0-8cb2-a520fbd8d028']},{'flow':'Private attachment proof','issue':'BLOCKED(INACTIVE), prior503 only. UNIT queued-upload503 counting is SIMULATED, not a working upload/download integration.','affected_selectors':['attachment-input','attachment-file-input']}],
  'design_issues':[]},
 'test_report_links':[str(OUT/'gate_matrix.json'),str(OUT/'final_cash.json'),str(t.FILE),str(frozen),str(OUT/'primary_sources.json'),str(OUT/'native_sources_final.log'),str(OUT/'readonly_ui.log'),str(OUT/'partial_ui_corrected.log'),str(OUT/'old_links.log'),'/app/test_reports/pytest/iteration192_native_sources_final.xml','/app/test_reports/pytest/iteration192_pricing_unit.xml','/app/test_reports/pytest/iteration192_partial_exports_final.xml','/app/test_reports/pytest/iteration192_old_trade17.xml','/app/test_reports/pytest/iteration192_supplier_readonly.xml'],
 'action_items':[
  'Include authorised posted specialised opening DTOs in settlement list AND summary with consistent scope/date/cursor semantics. Expose native opening allocation inputs; opening links must route to opening source, not invented /bills/{opening_id}.',
  'Resolve bill-linked PaymentFormPage autofill through current active tenant payment master, preserving original bill/party/site/date/ref. No master/grant changes or manual selector bypass.',
  'Use exact two-decimal currency display on native bill/position/allocation source pages; forward stable testId in SmartPartySelector.',
  'Resume existing20.01 allocations from saved payment details; do NOT recreate successes. Existing19.99 payments and41.23/53.47 bills already saved. Retry only service-payment400 using NEW attempt keys, retain old receipts; then verify all gross positions/unapplied/ledger0 and bank311.30.',
  'Keep actual attachment view/download/access BLOCKED(INACTIVE); no upload retries or previously skipped-key requests. Staff/lender and wholeBatch1 remain pending.'
 ],
 'critical_code_review_comments':[
  'routers/supplier_settlements.py:55-105 reads/aggregates db.bills only; unlike supplier_settlement.resolve_allocations it never calls opening_adapters.supplier_openings. Missing opening list +summary is root cause, not missing contractor panel or permissions.',
  'PaymentFormPage.js:195 uses legacy constant map in linkedBillId effect even though active paymentTypes load separately. Actual tenant uses supplier; native opening adapter resolver now works without master writes.',
  'services/api.js:424-430 rounds to0fraction digits; BillDetailPage/BillLiabilityPanel/SupplierSettlementPanel import it. BillFormPage local two-decimal payable and ledger/payment helpers do not fix original source displays.',
  'SmartPartySelector signature/components/SmartSelectors.js:367-376 does not receive or render caller testId; correct caller prop alone does not provide stable selectors.'
 ],
 'updated_files':[str(p) for p in Path('/app/tests/batch1').glob('*192*')]+[str(t.FILE),str(frozen),str(OUT/'gate_matrix.json'),str(OUT/'final_cash.json'),'/app/test_reports/iteration_192.json'],
 'success_rate':{'backend':'Final53/58 (91.4%): native11/16 incl5genuine blockers; UNIT6/6; partial2/2; oldtrade17/17; supplier17/17. Initial harness failures archived, corrected separately.','frontend':f'Actual new financial save gates4/8 (50%): bills2/2,openingpay2/2,existingallocation0/2,servicepay0/2. Old source-link44/44. Layout{sum(c["pass"] for c in layout)}/{len(layout)} no overflow. Source paise and stable selector checks FAIL; no full financial certification.'},
 'test_credentials':'Read memory/test_credentials.md; reused existing FU1750 owner/A-viewer/read-only/B-viewer and XX0000 via paced in-memory auth_session_helper. No new users/auth changes, grants or persisted tokens.',
 'seed_data_creation':'No new masters/parties/banks/users/grants. Only authorised browser financial continuation:2service bills Apr10 (41.23/53.47,track_inventoryfalse) +2native retention payments Apr13 (19.99 each). Existing20.01/release40/tax7 sources reused. New service Pay400 attempts created no payments. No live attachment files/uploads or source deletes.',
 'retest_needed':True,'should_main_agent_self_test':False,
 'context_for_next_testing_agent':'Authoritative current journal key postfix192; frozen191 snapshot +all oldoperations unchanged. New bill IDs567911c6-1241-4528-8f05-9abcd591a7b1/cc949fbe-5cd9-4059-9fe4-73cf0fe10808. Native19.99 pay retries192 succeeded; do NOT resubmit. Existing20.01 IDs9c34c69a-96b7-48f8-8309-0acc1493c601/fcb7e780-1c6a-4a34-83e5-25177dc7e417 remainallocations[]. Apply to retention opening IDsb1ee92e9-e590-4013-aa37-6f92d547e13b/e7ed63c8-9f8b-44b0-8cb2-a520fbd8d028 once list fixed. Service native Pay keys *-service-payment-UI192 are confirmed400; retry only withNEWattempt labels. Bank406 observed,311.30 still required. Each retention20.01+unapplied20.01 gross NOT closed; servicebillexact unpaid41.23/53.47. Source operations INPUT journal remains truth. No auth/newusers/reseed/deletes/source DBwrites; frozen191test remains untouched.',
 'rca of the issue':{'opening_allocation':'Panel fix is effective; list uses onlydb.bills, omits postedopening adapter sources accepted by resolver/ledger. GET200onlyservicebill +absent input reproduced both. No PUT attempted. API summary also misses40 opening yet subtracts40cash.','source_pay':'Active tenantcodes exclude labour_payment/subcontractor_payment. Native source form autofill still sends them; POST400 both, DBpaymentcount2each (original20.01+new19.99) and bank406 unchanged by failedPay. Backend log lines43471/43491 confirms400.','paise_display':'0fraction currency formatter causes originalbill/payable/settlement amounts to disagree with native precise data; screenshots and exact text assertions showrounding.','harness_only':'Initial party testId timeout exposed genuine missingIDs; visible exact-text selection recovered actual UI save. Ledger test initially used retention_held instead of native held_retention; corrected. Partial date test initially omitted native Apply; corrected once,2/2 export content passes. All first failures retained in logs/XML; no financial success replay.'}
}
report['updated_files'].append('/app/tests/batch1/trade_bill_pricing_unit.cjs')
report['test_report_links'].extend(str(p) for p in Path('/app/tests/batch1').glob('*192*.py'))
report['test_report_links'].append('/app/tests/batch1/trade_bill_pricing_unit.cjs')
Path('/app/test_reports/iteration_192.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'results':results,'layout_checks':len(layout),'layout_failures':sum(not c['pass'] for c in layout),'bank':cash,'report':'/app/test_reports/iteration_192.json'},indent=2))
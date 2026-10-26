# SitePe ERP — Product Requirements Document

## Original Problem Statement
Build a world-class construction ERP (SitePe) with comprehensive site, bill, challan, payment, expense, salary, inventory, loan, and reporting modules. Historical sessions reported extensive audit/test coverage; these claims are NOT current proof of complete business journeys or production capacity. The user explicitly rejected surface/random-data testing and requested complete connected entry journeys and millions of records/photos. Latest message restates **2,000 simultaneous users**: use this as the first measured capacity gate, retaining earlier **200,000+** as a later scale objective; neither is certified. User explicitly requests autonomous deep audit→plan→build, no questions or approval, features first then reports one-by-one. Source business contracts: `/app/plan/plan.md`; latest code-backed impact/risk/execution register: `/app/plan/CONNECTED_AUDIT_116.md`.

## Current execution priority — resumed fork
- User approved: P0 Phase 1 verification/fixes and documentation → P1 remaining Phase 2 journeys → Phase 3 canonical reports → P2 Site Lifecycle/CEO Dashboard. Continue autonomously; do not repeat product/approval questions.
- Phase 1 materials-to-settlement scoped E2E acceptance is now **verified** (iterations112/113, historical regressions reconfirmed115); this is not whole-ERP/capacity certification. Preserve JO2026 historical sources/expected figures; no global reset, production mutation, load-test bypass, or new auth provisioning authorized for routine verification.
- Save safety actual files: `backend/business_commands/{context,journal,service}.py`, `backend/deps.py`, command middleware/router. Handoff reference `backend/db.py` does not exist. Standalone Mongo uses durable preimages + serialized company writes + compensation/fail-closed recovery locks, **not native multi-document ACID** or high-throughput certification.
- Current material journey services: `supplier_settlement.py`, `stock_receipts.py`, `material_movements.py`, `transfer_service.py`, `consumption_service.py`, `stock_periods.py`; routers and frontend expose connected allocation/transfer/return flows. Evidence and scoped numbers below supersede the fork's unverified handoff claims.
- Backups/private attachments remain **BLOCKED/INACTIVE** pending secure runtime configuration; do not re-request skipped/uneditable keys. Capacity remains blocked on an authorized external test path/resources; do not repeat gateway-challenged ramps.

### Verified Phase 1 fixes and Phase 2 start — 2026-10-26
- Corrected inventory-transfer alias to canonical scoped/paginated lifecycle. Fixed actual dashboard `/api/kpi/pack` internal-voucher exclusion, actor/site cache boundary and date-scoped activity. JO January222380/October0/all-time222380 are external purchases; original internal ₹8000 source/evidence preserved. Scope amendment: `PHASE1_INTERNAL_TRANSFER_SCOPE.md`.
- Fixed direct material→service edits leaving stale receipt rows; preserve movement identity but zero items/value. Mixed material/service bill receipt now uses tracked-material carrying value, not whole invoice total; shared create/edit receipt sync.
- Mobile dashboard real1920x800/390x844 screenshots passed with no right overflow; mobile main client/scroll390/390. Actual payment save, partial transfer receipt/source return and consumption return verified by iteration112.
- Iteration113 **27/27 backend passed**: connected suite7, historical/source regressions16, command rollback/idempotency4. Actual advance300→challan1000→conversion→allocation300→payments200+500 leaves supplier0, bank9000 from10000, stock10/value1000; Feb opening700 then closing0. Rollback-failure/uncertain-ack proofs use **MOCKED injected failures**, not mocked application integrations. Standalone compensation is not native ACID or capacity proof.
- Test harness now explicit WRITE_SETUP=1 for isolated write runs; use WRITE_SETUP=0 for verification. Original failed manifest preserved with SHA256; PH1V113R2 is latest completed fixture, not a deletion of earlier diagnostic evidence. Restored real actor sessions instead of tester's owner aliases.
- Phase2 **first slice verified**: generic payment form previously treated loan principal as interest and allowed salary-source mismatch/overpayment. Now generic source-linked payments call the native salary/loan command (`payment_sources.py`, `linked_payments.py`); native salary-v2/loans-v2 writes share the save journal and browser intent-key protections. Full Phase2 and Phase3 are NOT complete.

### Phase 2 first-slice acceptance and final checkpoint — 2026-10-26
- Generic loan repayments require source + explicit principal/interest splits; generic salary payouts require a linked slip. Party/type/site/bank identity and overpayment guards run before posting. Both sources at once, supplier allocation mixed into salary/loan, missing source and wrong source identity fail closed. Main/native payment reverse pointers and audits are preserved; bank/cash posts once. Old duplicate source-write branches removed.
- Loan principal reduces only by principal; paid interest comes from actual payment allocations, not schedule buckets. Detail and list show the same paid interest. Unapplied interest is exposed separately; full interest-credit/accrual lifecycle remains part of remaining Phase2 work. Loan GET/detail/schedule no longer generate/update schedules; explicit POST `/{loan_id}/schedule/refresh` is journal-protected.
- Salary canonical balance comes from source payment rows; equal legitimate instalments allowed with distinct intents, replay same intent protected. Native response includes main payment pointer. Largest-remainder paise split conserves salary cost; remaining ₹0.01 stays partial, not paid. Wrong or incomplete staff-party/site setup fails safely instead of silently dropping cash/cost effects.
- Payment UI exposes principal/interest inputs and computed total, inline rejection, resets stale source when switching type, and auto-selects correct loan/slip site. Fixed missing site projection in `/api/loans-v2/by-party/{party_id}` (root cause of iteration115 UI failure); lookup returns original site and `payment_site_id` (office fallback where relevant). Loan list/lookup respect site scope; lender lookups stay tenant-scoped.
- Iteration115 initial acceptance: **9/9 Phase2 backend tests passed**; real loan split saves at1920x800 and390x844 with source/bank verification; salary overpay inline error and stale-link clearing proven. Remaining autosite failure corrected by main and independently retested at both exact widths: loan auto-site, salary replaces deliberately wrong site, split1000+100=1100, overflow empty. Screenshot log `/root/.emergent/automation_output/20261026_063649_3c502933b3e7/console_20261026_063649.log`.
- FINAL combined rerun: `/app/test_reports/pytest/iteration115_main_final_readonly.xml` **32 passed, 8 intentionally skipped**, zero failures. Includes preserved Phase A/B/C, Phase1 saved sources, Phase2 exact salary balances990/700/989.99; loan outstanding3400/2800/2000; interest150/20/0; bank1650 vs cash0; bidirectional mirrors; site-source lookup and canonical list/detail consistency. Eight opt-in mutation tests were not repeated to avoid duplicate fixtures; initial mutation evidence above remains separate (do not sum counts into a unique coverage claim).
- Test-integrity fixes: real in-memory actor sessions reused with bounded pacing, no owner impersonation aliases and no auth weakening/token persistence. Testers initially accepted404/405 in a saved-record verifier; main tightened this to actual DB identity existence + exact200 supported API details + independent financial expectations. Latest Phase2 manifest: `/app/test_reports/phase2_linked/phase2v114_manifest.iter115.json`; **WRITE_SETUP=0** is mandatory for routine reruns. No credentials created/changed.
- Frontend build succeeded (`phase2_payment_sources_build.log`), Python compile/ruff passed. Tests include **MOCKED fault injections** for rollback/uncertain acknowledgements and summary-trust stubs; public business APIs/integrations are NOT mocked. No production rollout or infrastructure load certification was performed.

### Latest deep-audit implementation checkpoint — 2026-10-26 (iterations116–119)
- Audit identified real source-flow gaps rather than inferring correctness from existing report names: detached staff advances/recovery, salary net/payment counted as cost, missing FD closure bank credit, unrestricted wallet overdrafts, unbounded cash history and P2 cancellation erasing source evidence. Impact register maps20 surfaces per family with explicit no-effect rules; scope is not a formal security audit or whole-ERP certification.
- Staff advances: native and generic Payments entry now share `staff_advance_service.py`, validated site/staff/bank/dates, one linked payment; explicit cash/bank refund or salary recovery, no free-form/excess settlement. Legacy unlinked advances fail closed for reviewed reconciliation. `staff_advance_settlements` stores source identities/date/audit; recovery no extra cash, refunds signed cash contra not income. Read paths bounded/cursor + aggregate totals in `staff_advance_reads.py`.
- Payroll: `payroll_recoveries.py` binds actual outstanding advances to month-end recovery; additions beyond sources blocked. New V2 gross accrued cost separate from net salary payable/cash. Checked edits require reason, before-image/revision and rechecking; paid salary cannot be reduced below payouts; original cost allocations preserved. Native payout cannot predate its new V2 payroll. Exact-paisee cost conservation retained. UI bank selection fixed to real `accounts` response, native salary forms now require bank/slip rather than disconnected optional advances; mobile cards replace overflowing tables.
- `staff_financials.py` / `payroll_summary.py`: shared staff ledger/cost/AS-OF dues; January dues no longer consume February cash. Staff-specific summary filters avoid combining unrelated test staff. Legacy namedAdvanceRecovery added back to entitlement before subtracting original advance (fixed Deepak3000 double counting, preserved JO expected65200). Historical legacy salary cost remains explicitly labelled cash basis, not silently migrated. Ledger export fails closed on incomplete preview rather than exporting truncated rows as full history. Report catalogue redesign still pending.
- FD/BG: `fd_lifecycle.py`, FD source→active guarantee guard→release→closure creates one `fd_cash_movements` bank receipt principal+actual interest and interest-only income. Original FD active account/site/date/number checks; duplicate close prevented, bank principal never profit. Signed cash source included by `bank_ledger.py`; FD/BG mutations journal-protected. Principal-loss/penalty closure remains fail-closed pending explicit loss/reconciliation flow.
- Cash: `wallet_sources.py` uses authoritative aggregate entries and daily future-prefix availability. Admin cannot overdraw or spend future funding / consume cash already committed to later payments. Wallet/site/party identity, precision/dates, cash-only expense guards; funding/paired transfers not cost. Opening amount/ownership immutable; nonzero wallet cannot deactivate. `wallet_ledger.py` gives period opening/movement/closing and stable page balances without loading full history into Python. `/api/roznamcha` journal protection covers paired entries, expenses, adjustments and audit.
- Inactive-wallet UI defect discovered during actual testing: setup previously requested active-only wallets, making reactivation impossible. Added explicit include_inactive list query for setup; controls now surface state. Transfer UI stacks on390px; hidden Radix form mirrors cannot overflow grid. Desktop and mobile money submissions verified, not only component presence.
- Shared `ServerSelect` bug fixed: dropdown outside Radix Dialog inherited pointer-events:none/focus trap. Portal now stays inside modal when needed, receives actual keyboard input; selection-outside-first-page no longer triggers an infinite request loop. Real keyboard typing verified by iteration118. Changed frontend calls use configured REACT_APP_BACKEND_URL.
- P2 only **defensive evidence preservation**: cannot cancel a received deal; unreceived cancellation preserves original expense plus source-linked contra, never deletes history. Legacy module wording/purpose needs a lawful underlying-source contract before any expansion; no new paper-invoice/commission workflow is approved. Earlier tester mistakenly exercised public P2 diagnostic creates; these are not proof of business validity. Preserve audit; do not repeat them—tests now use isolated record-preservation fixtures only.

### Concrete closed stories and acceptance
- PHAUD116 staff: bank10000 → advance600 → payrollcost1100/recovery400/net700 → payout700 → refund200 => bank8900, advance0, salary0, partyledger0. January ledgerclosing500 carries toFebruary; January advance200; January unpaid salary700 excludes February payment.
- PHAUD116 FD: bank5000 → FD2000 → BGcharge50 → active-lien guard → BG release → FD principal2000+interest100 => bank5050; sourceincome100, chargecost50, one closurecash2100. Fault-injected blocked-lien and close rollback tests label **MOCKED failures**, not mocked public APIs.
- PHAUD117 actual UI branch completed at1920x800 and390x844: configured base220+10%HRA=gross242; advance40/recovery20; payouts100+100+22; bankrefund20 => bank758, salary/advance/party balances0, cost242. Original tester arithmetic was wrong and preserved; correction before remaining UI writes documented in `memory/PHAUD117_EVIDENCE_CORRECTION.md`. Generic/native cash10 test branches both fully refunded; no silent expectation change or source deletion.
- PHAUD119 cash: Aopening1000/B0 → transfer1000 → Bexpense400 → return600 => A600/B0, companycash600, cost400. Real desktop additional A→B100May06 and mobile B→A100May07 round-trip (IDs in manifest) conserved same final totals; B inactive only at zero and remains visible for reactivation. UI console/screenshots `/root/.emergent/automation_output/20261026_090930_51502266b795/` show both200 responses and **OVERFLOW []** at both exact viewports.
- FINAL AFTER UI: `/app/test_reports/pytest/iteration119_main_final_bundle.xml` **58 passed,9 intentionally skipped,0 errors/failures** (26.45s). Nine mutation/setup tests skipped to avoid new duplicate financial records; earlier actual setup/UI evidence separate. This includes historical A/B/C, Phase1, prior Phase2 and new stories plus rollback tests. No additive/blanket percentage of whole ERP coverage.
- Test harness corrected: async Motor tests share session loop (previous module/function loop caused event-loop-closed failures); wallet fault hook patches `JournalCollection.raw.name` not nonexistent `.collection.name`, uses real command_handler. Controlled failure on second transfer side now proves both sides/counters/audit rolled back, source balances restored, lock released. Isolated T119 test-only records left by failed probes were removed by exact company+wallet IDs after verifying no actual company/user; no business collections dropped or customer data deleted.
- No permanent login accounts or credentials created/changed. Fault tests no longer insert temporary authentication users; in-memory actor only. All persistent story records live in preview XX0000; JO2026 remains verify-only. No production deployment/mutation.

### Scale evidence / unresolved infrastructure (not certification)
- Added compound indexes for staff recovery/cursors, settlement links, salary source balances, FD unique closure/bank movement and wallet dated entries. Reused existing equivalent salary index name; no destructive index replacement. Actual staff cursor explain now LIMIT→FETCH→IXSCAN on `advance_staff_cursor`, no blocking SORT,3 keys/3 docs examined for3 rows (small fixture only).
- Old unbounded payrollhome/cashbalance/ledger downloads replaced with bounded responses + server aggregates. This does not establish every API is bounded or that large date-range window aggregations meet a latency SLA. Keep date scopes/count limits and audit remaining paths.
- Previous20 paced reads and tiny-fixture explain are **NOT a2000-user benchmark**. Current per-company serialized save journal/read fences are an identified throughput limitation. Need native transaction-capable topology and deliberate per-entity conflict/outbox design plus measured p50/p95/p99, errors and recovery under an authorized workload before capacity claims. Do not remove locks to fake throughput.
- Millions-of-photo storage, private thumbnail/download throughput and off-server backups remain BLOCKED/INACTIVE pending runtime storage configuration; do not report uploads/backups successful. No gateway-challenged load ramp repeated, no storage secrets re-requested from sleeping user.

### Current next action items (approved order, no new approval question)
- P0 resolved for this slice: Phase1 documentation, connected verification, reported stock/KPI/transfer/UI defects and Phase2 payment-source issues. User hands-on verification remains not yet received; do not claim it occurred.
- P1 NEXT: labour/subcontractor retained bills→withholdings→advances→payments/release; loan accrued/paid/prepaid-credit reconciliation/reversals; lawful government receipts→deductions/retention→bank; vehicle/fuel usage→stock/cost. Remaining edge families: payroll statutory liabilities/employer cost and recovery reversals, legacy advance migration, FD principal losses/penalties and partial guarantees, cash bank funding/reversals and full report scopes. Completed scoped flows above are not every edge case.
- P1 AFTER Phase2: Phase3 canonical report definitions/design and reporting/source reconciliations. Do not skip ahead or claim current reports all use the new contracts.
- P1 BLOCKED: secure off-server backups/private attachments (inactive configuration), authorized infrastructure capacity test path/resources (2000 first gate, earlier200000+ stretch both uncertified; preview edge challenge unresolved). P2 legacy commercial source semantics remain on hold for compliant source-model clarification; preserve records, no fake/paper-bill workflow expansion. Do not hammer/bypass preview gateway or re-ask skipped credentials without necessity.
- P2: Site Lifecycle V1 and CEO Performance Dashboard. Suggested enhancement: source-linked reconciliation exception alerts for unmatched/duplicate effects, not another detached dashboard number.

## Architecture
- **Backend**: FastAPI (Python 3.11) + Motor (async MongoDB driver)
- **Frontend**: React 19 + Tailwind CSS + Shadcn/UI
- **Database**: MongoDB (local + Atlas for production)
- **Background Jobs**: Existing APScheduler nightly CI. Unsafe on-pod backup timer removed in iteration107; secure daily platform schedule is NOT configured/active yet.
- **Frontend Server**: Custom Node.js static server with GZIP compression

## Core Modules
1. Authentication & Multi-tenant isolation (RBAC with 53 permissions)
2. Projects & Sites management (lifecycle states)
3. Party management (Suppliers, Labour, Subcontractors)
4. Challans, Bills, Payments, Expenses (full financial cycle)
5. Government Receipts & Other Income
6. Salary Management (V2)
7. Inventory & Stock Management
8. Loans & Fixed Deposits
9. Bank Guarantees
10. Work Programme
11. Roznamcha (Daily Expense Wallet)
12. 60+ Reports (Simple, Comprehensive, Detailed)
13. CEO Dashboard & Multi-company management
14. Budget Management
15. CI/CD Pipeline Dashboard

## 15-Stage Deep Audit — COMPLETED (2026-03-31)

**Historical report only. Do not treat scores/percentages below as current acceptance. Current campaign found missing runtime imports, incorrect edit validation, test fixture contamination, unbounded lists, local private uploads and mobile overflow. Replacing every to_list limit with None does not establish scalability.**

### Scorecard
| # | Stage | Score |
|---|-------|-------|
| 1 | Backend Core Architecture | 91 |
| 2 | Router Architecture | 93 |
| 3 | Database Layer | 92 |
| 4 | Authentication & Security | 91 |
| 5 | Business Logic | 94 |
| 6 | Frontend Architecture | 93 |
| 7 | API Performance & Optimization | 93 |
| 8 | Error Handling & Resilience | 92 |
| 9 | Testing & Quality Assurance | 93 |
| 10 | Data Validation & Integrity | 93 |
| 11 | Logging & Monitoring | 91 |
| 12 | Configuration & Environment | 94 |
| 13 | Code Quality & Maintainability | 92 |
| 14 | Deployment & DevOps | 94 |
| 15 | Documentation & Knowledge Base | 94 |
| **AVG** | **Overall** | **92.7/100** |

### Key Fixes Applied
1. **server.py refactored**: 1190 → 684 lines (CRUD routes extracted to routers/settings.py)
2. **Stock service extracted**: update_stock moved from deps.py to stock_service.py
3. **406+ data truncation bugs fixed**: .to_list(10000/5000/50000/100000) → .to_list(None) across 40+ files
4. **CEO credentials secured**: Moved from hardcoded source to .env
5. **Account enumeration prevented**: Generic "Invalid credentials" on login failure
6. **Rate limiting expanded**: Signup endpoints now rate-limited with proxy-aware IP detection
7. **Auth cache invalidation**: User suspend/reject immediately invalidates cached sessions
8. **12 production indexes added**: salary_payments, salary_slips, roznamcha, budgets, stocks, etc.
9. **100% data-testid coverage**: 94/94 frontend pages have test IDs
10. **Timezone-naive datetime eliminated**: 100% use datetime.now(timezone.utc)
11. **Bare except: clauses fixed**: Specific exception types used
12. **KPI drilldowns parallelized**: asyncio.gather for 80% latency reduction
13. **Middleware error boundaries**: ServiceIsolation and Perf middleware now catch exceptions

### Test Results
- 418 mutation/schema tests: ALL PASS, 0 FAIL
- 673 functional tests: ALL PASS (7 data-volume checks N/A after factory reset)
- 116 frontend tests: ALL PASS
- Zero code regressions from 440+ audit fixes

## Prioritized Backlog

### P0 — Active: connected-business verification and measured backend capacity
- User approved reset of business data/masters across **all preview companies**, preserving company/user access and leaving production untouched.
- Replace random seeds with 24 connected internal/external fictional people over two sites + office and three months. Detailed blueprint: `/app/memory/CONNECTED_JOURNEYS_PLAN.md`.
- Backup verification before deletion; execute through real role-based APIs; compare independent expected journal against stored documents and reports. Preserve story data for user inspection.
- Millions-of-documents and 2,000-concurrent-user target: isolated synthetic scale workload, ramp/stop gates and measured evidence. Not certified yet.
- Initial inspection contradicted the empty-DB handoff. The approved preview reset and subsequent isolated JO2026 story/LO2600 capacity setup have since run. Do NOT reset again. Historical audit scores do not establish journey correctness or capacity.
- Astra clarified as AI coding model, NOT database; MongoDB retained.

### Current verified checkpoint — 2026-10-24
- Verified Mongo backup/restore and preview business reset recorded by iteration89. Existing owners preserved. Earliest backup manifest: `test_reports/connected_journeys/run_20261024_210728/backup_manifest.json`. Historical agent repeated reset during debugging; its destructive pytest entry is now disabled. No further reset authorized/needed for routine tests.
- 24-role blueprint and partial real dated scenario data created. Real limited-role tokens tested in iteration90 (10 targeted tests). **Complete 24-person/three-month reconciliation is NOT finished.** Initial agents' COMPLETE/percentage claims are not reliable; see qualification notes in `CONNECTED_JOURNEYS_PLAN.md` and `CONNECTED_JOURNEYS_CHECKPOINT.md`.
- Corrected shared negative/nonfinite and paise-level invoice arithmetic validation for create/edit, including line taxes and zero totals; bill-edit audits; immediate auth-cache invalidation; scoped transaction access; stable BSON cursor pagination on five modules with optional counts and 13 supporting indexes.
- Added `stock_receipts.py` synchronization of stock receipt source rows on direct-bill/challan edits; duplicate-name stock ledger filtering by real item IDs. Stock concurrency/valuation and multi-document atomicity still require full measured tests.
- Private upload router now uses managed object storage + Mongo metadata, authenticated tenant/entity reads, limits/type guards and soft deletion. Frontend downloads use authenticated blobs. **Real uploads currently return 503: EMERGENT_LLM_KEY is not configured. No successful persistent upload test yet.** Legacy disk reads are authenticated; no new local upload writes.
- Latest focused regression: **11/11 passed**, foreground command `pytest -v /app/backend/tests/connected_journeys/test_iteration92_patch_regression.py --tb=short --junitxml=/app/test_reports/pytest/iteration92_verified.xml`. Includes arithmetic rejection, zero total, actual stock deltas/ledger receipt sync, separately identified contamination and storage failure-mode guards. This is not 100% ERP coverage.
- Latest frontend build succeeded. Actual ₹48,380 bill verified at 1920x800 and 390x844; mobile 100 bags/₹400/₹40,000 visible, no horizontal-overflow offenders. Static server serves build files, not source hot reload: run `yarn build` after frontend edits; no restart needed for those files.
- Ruff E721/F821/F811/E722 passes across backend. Removed previously reported duplicate imports/bare catches and missing KPI timezone import. No production deployment or reset performed.

### Immediate next actions (still P0)
0. User said continue after secure card. Key is platform-managed/read-only and still absent at runtime; do NOT ask again for an uneditable key or hand-code it. Storage remains blocked; proceed with independent financial work. New clean review-company specification: `/app/memory/CLEAN_STORY_SPEC.md`, planned JC2026, avoiding further global wipes and isolating earlier diagnostic probes.
1. Secure storage credential setup, then real authenticated upload → entity attachment → download equality → cross-tenant/site/role denial → delete verification. Missing credentials must remain explicitly blocked, not mocked.
2. Curate story vs regression probes into distinct datasets; preserve backup/audit and original expected journal. Do not silently modify expected figures to make tests green. Current Suresh ledger is ₹21,080 = original ₹18,380 + explicitly identified ₹3,000 stock test bill − three ₹100 test payments; not a formula failure, but not a clean review dataset.
3. Finish true actor-specific report/export/checkpoint assertions, salary/loan interest/FD-BG/P2/month openings/bank/cash/site-company reconciliation. Prior tests often asserted only record counts. Freeze source IDs (never first name match among duplicates), correct script idempotence, and keep setup separate from verification.
4. Isolated 2,000,000 tagged business documents are now seeded; 10/50/100-VU stages have run. The 2,000-user target remains NOT REACHED; latest external 100-VU attempt hit gateway challenges. See the 2026-10-25 checkpoint below. Preview reports 2 CPU quota/8 GiB RAM with co-located generator; do not certify production from it.

### Loan and financial authorization findings resolved — 2026-10-24
- Iteration93 reproduced genuine quarterly/half-year schedule errors, leap-day crash, mid-period repayment interest errors, negative/invalid loan commands, cross-tenant loan children/override access, and read-only writes to salary/FD/P2.
- Added `loan_calculations.py`, `loan_models.py`, `financial_access.py`; fixed value-date accrual, annual day conventions, month-tenure horizon, unpaid-interest subtraction, finance permission gates, loan input/FK validation and tenant checks. Existing paid-period frequency/tenure changes explicitly rejected to preserve history. Concurrency/retroactive paid-period recalculation still need further verification.
- Exact post-fix API regression **8/8 passed**: `/app/test_reports/pytest/iteration93_postfix.xml`; test file `/app/backend/tests/connected_journeys/test_financial_logic_regression.py`. Old intentionally corrupted baseline loan retained, new deterministic POST-FIX loan under XX0000 proves SAME expected arithmetic. Setup now default OFF (`CJ93_ALLOW_SETUP=1` used only for explicit initial provision).

### Clean story Phase A and atomic stock — 2026-10-24
- Created isolated **JO2026** Journey Construction (automatic JO prefix; prior JC shorthand was a planning error, not authbug). Owner9000000201, seven limitedstaff9000000202..208. Credentialfile updated. OriginalGC/XX diagnosticdata notresetagain.
- Real role-based A01–A15 sources: cementadvance/challan/check/conversion/transfer/consumption/settlement; multirate steelreceipts/correction/partialpayment; unconverted sand. Main corrected defective testroute/envelope parsing and ensuredactualDev reads, exactitemIDs, and hardfailonmismatch.
- Found/fixed steel valuation overstatement3330: stocknowatomicquantity/valuepipeline, valuesnotreconstructedfromroundedavg, receipteditsapplyNETqtyandoriginalcostdelta. Audited `/api/inventory/reconcile-receipts` repairsreceipt-onlymaterializedvaluesfromsourceledger; refuseshistorywithissues/transfers. JOsteelreconciled106000withoutchangingsourcequantities/documents.
- CurrentcleanPhaseA19numeric/roleevidencechecks pass, strictverifypytest1/1: `/app/test_reports/pytest/iteration94_verified.xml`. Suresh18380,Farida76000,bank440000(prefixcheckpoint),cement50A15B/value26000,steel1450/value106000,sand200/value20000.
- Isolatedatomicregressioniteration95: stockneteditafterconsumption,20-billfunctionalburst(finalstock200/value2000,20uniquebills),two-loan-paymentprobe(one200one400). Report5/5passedbutoptionalstageprobeonlyfoundonestage, NOTtwo-stageisolationproof. Verify-onlyrerunoverwrotebursttimingmanifestwithzeros; originalthroughputmax-inflightmetricsarenotretained, so DO NOTclaimmeasuredcapacity.
- Billfree-textservice lines nowdefault non-inventory, selectedmaterialID defaulttracks; optionaltrack_inventorypreserved. This newestserviceclassificationchange stillneedsPhaseBactualverification.
- Phase B was frozen before execution in `/app/memory/CLEAN_STORY_PHASE_B.md` and subsequently executed (next section). Full 24-person/report coverage and capacity goals remain IN PROGRESS.

### Phase B verified; next measured capacity — 2026-10-24
- PhaseB sources nowcreated throughactualroles, sixJan/Feb/Mar salaryslips, Lataloan,services/contractorpayments,FD/BG,clientreceipt,P2,scrap. Servicebilllinesnoimaginarystock. Strictverify-onlysuitepassed afterfixes: `/app/test_reports/pytest/iteration96_verified.xml` (1pytestfunction withmultiplehardassertions; seeevidence.json foractualassertiondenominator).
- Realbank-bookgapfixed in`bank_ledger.py`: SQL-styleMongoaggregationsforpostedcashacrosssources, skipduplicatemirroredsalary/loanpayments,excludeunreceivedFDinterest/BGlien,correctperiodopening. BGcashuses**bg_charges**, NOTprofitmirrorbg_expenses (diagnosedaftertwofailedmappingattempts).
- Exactbankproof: Janopening500000,debit214400,credit280000,closing565600; Febopening565600,debit45000,credit7500,closing528100; Marchopening/closing528100. Poojasalarydues98000,Deepak65200,Lata75000principal/1942.46unpaidinterest; source-linkedstock/dues remaincorrect.
- P2overreceiptblockwasNOTabug: modelwithholdscommission. Specamendment `/app/memory/PHASE_B_NATIVE_P2_AMENDMENT.md`: gross20000−withheld15000=actualreceipt5000. Wrongextrapayment15000wasreversedthroughnewauditedidempotentmanual-paymentreversalAPI; original+contra retainedimmutable,noharddelete. Bankexpectation528100unchanged. Originalfailedspecartifactsretained.
- Reversalinitial500(missinghookimport)fixedusingrebuild_day+idempotentfinalization; existinginsertedcontra finalizedonretry, noduplicate. Newreversalpermissions/idempotency requireadditionalfocusedtests.
- Capacity protocol subsequently executed through 100 VU, not 2,000; see newest checkpoint. Auth playbook for fixture provisioning was already obtained. Do NOT change MONGO_URL/DB_NAME/JWT keys or substitute owner-token load.

### Dashboard correctness, bank-read performance and evidence hardening — 2026-10-25
- Source-rebuilt LO2600 daily summaries cover exactly 2,000,000 tagged synthetic business documents. Corporate/site dashboard aggregation, zero-total handling, edit/date/site/checking deltas, native payment hooks, cache invalidation and bounded aggregate summary reads were repaired. Independent source/API checks passed in iteration99.
- Added `bank_read_cache.py`: shared Mongo revision/pending fence around API writes, single-flight versioned bank reads, explicit cash-only expense exemption. Real isolated API create/update/reversal freshness and reversal idempotency passed. Unfinished writes conservatively disable caching; global revision is safe but couples tenants and needs operational monitoring. Direct maintenance writers must fence/flush. No production capacity guarantee.
- Monetary responses are server-side cached only with invalidation; HTTP response `no-store` prevents browser/shared-cache reuse. The preview gateway returns `no-store,no-cache,must-revalidate`, which is safe under RFC9111; iteration100's literal `private` header assertion was corrected, NOT the cache safety requirement weakened.
- Fixed Phase-A verifier's checkpoint scope: original three payments still total60,000 and yield the preserved440,000 A-only prefix. Full January includes B: opening500,000 +credits280,000 −debits214,400 =565,600, with explicit source-component assertions. March remains528,100. No JO money/source records changed to fit expectations.
- Main verify-only Phase A+B+bank-fence run: **10 pytest tests passed**, `test_reports/pytest/iteration99_main_postfix.xml`. Evidence currently has **31 A / 81 B assertion rows** (includes source-presence/role checks, NOT112 independent financial journeys). Full actor/workflow coverage remains partial.
- Latest focused bank-fence/measurement/header regressions: **17 passed**, `test_reports/pytest/iteration100_main_postfix_verified.xml`. Fault-path unit tests use MOCKED transport only; application APIs and live smoke are real, not mocked.
- Capacity measurement v2 fixes: count each failed request once; separate transport failures from wrong-data evidence; successful-response timings include JSON validation; exclude recovery from throughput; halt on gateway challenge; require completed stage; verify persisted write IDs/unique operation tags; compare SHA256 source/master contents of JO before/after load. Retained all older artifacts with qualification, not rewritten.
- Historical 50-VU baseline:705 requests, zero unexpected errors, original SLO passed. 100-VU baseline:989 requests/zero HTTP errors, but read/write p95 missed targets. Optimized 100-VU attempt:948 requests with **20 actual429 responses (2.11%)**, not51 failed requests. The old counter counted51 diagnostics (5.38%); do not repeat that as a request failure rate. HTML challenge was upstream; exact protection policy/threshold is unknown. No bypass attempted; no higher ramp run.
- Latest corrected **1-VU/30s smoke**:14 requests, zero failures, read p95≈647ms, JO SHA256 fingerprints unchanged. Zero writes were sampled, so this is NOT write throughput or capacity proof. Artifact: `test_reports/capacity/CAP97_20261024T232915Z/load_stage_measurement-v2-smoke-1vu_vu1_20261025T013754Z.json`.
- Full evidence/limitations: `/app/memory/CAPACITY_CHECKPOINT_2026-10-25.md`. Frontend login smoke renders; no UI redesign, production action, reset or new credentials in this checkpoint.

### Immediate next actions — current priority
1. **P0 / blocked:** obtain an explicitly authorized external load-test path/policy before resuming100→250→500→1000→2000. Do not bypass challenges, spoof identities/IPs, weaken SLOs or call a local/component test public-capacity certification. Preserve LO fixture for reproducible retests.
2. **P0 / remaining business coverage:** complete Iqbal/Ravi/Mohan/Priya source/role/report assertions plus cash/petty cash, budget/work programme and profit matrix. A04/A10 converted-bill manifests show October bill dates although the planned story is January; confirm live date-scoped invoice/ledger behavior and repair the fixture through audited allowed operations if needed. Passing all-time dues/bank assertions does NOT close this date-scoped gap.
3. **P1:** attachment upload/download/delete E2E still blocked by unavailable managed storage credential/configuration (503), not mocked. Do not re-request an uneditable managed key.
4. **P1:** bank-write cache fence monitoring/recovery for abandoned pending markers, tenant-specific invalidation optimization, and bank-changing/multi-tenant load profiles remain unverified. Keep fail-safe live reads; never blindly reset active pending markers.
5. **P2:** Site Lifecycle V1 / CEO Performance Dashboard remain backlog. Production actions require explicit instruction; this campaign is preview-only.

### Requested deployment-readiness health check — 2026-10-25
- User explicitly requested the deployment agent and readiness health check, NOT deployment. Final readiness scanner result **PASS**, findings empty. No publish, production change or data reset performed. This is technical startup/config readiness, not completion of the remaining ERP/capacity work above.
- Reproduced real frontend failure: public `/` returned502, backend health200, supervised frontend FATAL because ignored `frontend/build` was absent and old env-inject tried writing a nonexistent build directory. Fixed repo-level startup bootstrap (`frontend/scripts/prepare-runtime.mjs`, `env-inject.sh`) to generate missing/incomplete production assets, validate public runtime URL, support environment-only config without `.env`, and avoid unnecessary rebuilds. Production-static/gzip serving and readonly supervisor configuration preserved. Static server now requires an explicit valid configured port.
- Cleaned duplicate `.gitignore` entries WITHOUT exposing secrets. Actual `.env` files remain ignored; runtime environment supplies deployed values, local frontend `.env` remains an optional preview fallback. No credentials created/changed.
- Testing iteration101 independently verified frontend/root/assets/SPA/login and11 startup contracts but correctly found `/api/readyz` stuck503. Root cause: readiness depended on an unwritten `/tmp/erp_api_ready` file.
- Added `backend/readiness.py`: process-local startup state, bounded live Mongo ping, startup/index failure propagation, shutdown reset, no stale cross-worker file trust. Readiness and metrics share the check; HTTP503 remains on actual unavailable dependencies, not falsely bypassed.
- **Testing agent iteration102:21/21 passed**, including strict public readyz200/ready:true, root/health/livez200, real login/read-only dashboard, runtime config/assets, plus controlled startup/DB-failure/timeout/recovery/shutdown regressions. Reports: `/app/test_reports/iteration_102.json`, `/app/test_reports/pytest/iteration102_deployment_readiness.xml`. Unit fault/build cases use MOCKED dependencies; real application integrations were not mocked.
- Final deployment readiness agent rerun after fixes: **PASS / no reported blockers**. Do not interpret scanner's broad assurances as a security audit, a running production deployment, or2,000-user certification.
- Remaining feature limitations unchanged: attachment storage503/config/E2E blocked, high-load gateway restriction, remaining date-scoped/actor proofs. Optional maintenance: move deprecated FastAPI startup hooks to lifespan and split remaining large server module. Suggested enhancement: run this startup/readiness smoke suite automatically as a release gate.

### Active live-auth investigation/fixes — 2026-10-25 (not yet published)
- User reports login/signup failure on **Sitepe.app** and wants reliable complete ERP. Production deployer debug confirmed Sitepe.app/www and canonical `ceo-auth-refactor.emergent.host` are the SAME deployment, DNS/SSL/routes healthy, old bundle`main.a8dc2a89.js`. Do not diagnose the wrong host or assume a domain outage.
- Production login401 for JO2026/LO2600 is expected: these companies and supplied9000000201/0208/9000999000 phones are ABSENT in production. Production contains unrelated test fixtures; preview story data was NEVER migrated. Do not silently import/reset production data. Live signup endpoint existence did not prove its frontend works.
- Reproduced actual Join Team defect on preview AND live: required6-character AA0000 code was truncated to4 by both frontend layouts. Fixed code entry/normalization and form Enter submission; clear string-only inline errors handle FastAPI422 arrays without React crashes. Login supports normalized code/paste and Enter. New test IDs added.
- Company signup used to set authenticated state immediately, causing PublicRoute to hide the code-confirmation screen. Now registration result stays local until the user sees/copies the exact6-character code and explicitly continues; then session activates and dashboard opens.
- Auth session calls moved off page-cancellation/dedupe queues onto dedicated axios; stale/cancelled requests cannot erase a newer session. Initial reload503 had still redirected to/login: fixed with explicit SessionRecovery retry/signout UI, preserving route/token but withholding protected data until successful real validation. Actual401/403 still clear invalid sessions.
- Fixed invalid CORS combination: this existing app uses explicit Bearer tokens, not cookie auth, so`allow_credentials=False` pairs validly with configured origins. Did NOT introduce a cookie/CSRF/password migration. Generic test assumptions (HttpOnly cookie/bcrypt/five-failure lockout) were incorrect for this established contract; tests now verify actual Bearer/CORS and10-attempt/60s/300s in-process limiter policy. Cross-worker/persistent limiting and session-storage redesign remain separate hardening work, not certified here.
- Auth playbook consulted before edits; `/app/auth_testing.md` records applicable contract and test plan. New preview-only real signup users are documented in`memory/test_credentials.md` (TE4676,TE7134,TE1475). No production auth records created/changed.
- Testing iteration103: real company/employee signup→pending→owner approval→login/refresh/me flows passed on desktop/mobile; caught transient session restoration bug. Iteration104: **13/13 backend PASS**; recovery503/network/real retry, invalid-token/logout, CORS all verified. Fault injection was MOCKED only for error paths; happy signup and retry APIs REAL.
- Iteration104 caught spaced autofill/paste (`'  te1475  '`→`TE14`) because native maxlength6 acted before normalization. Removed native maxlength on login/join-team company-code inputs; `companyCodeInput()` sanitizes then enforces6. Build`main.9ac7df49.js` succeeded (`test_reports/auth_input_build_20261025.log`).
- **Iteration105 independently PASS:** exact spaced/lowercase normalization, six-character bounds, real Enter-login for owner/approved employee, tenant-correct/me, real Join Team pending signup, real company-code confirmation/Continue, and recovery with real retry passed at1920x800 and390x844.3/3 targeted backend tests pass; no blocking frontend/backend findings. Report:`test_reports/iteration_105.json`. Strict OS clipboard forcing was denied by automation permissions; fill/autofill/typing and handler paths passed. No claim of universal OS clipboard coverage.
- All newly created preview auth identities recorded in`memory/test_credentials.md`, including TE1475 pending MobileEmp9394308105, new pending9348749539 and IT5105 owner9348751676. No production user created. Error-path503/network responses were MOCKED only for resilience tests; happy signup/login/approval/me/retry used real APIs.
- **User approval received:** “Publish aur live test karo” (additional“World best banao na sab”). Authorized publishing the verified auth fix and creating a separate clearly labelled TEST company/users for live signup/login verification; existing records must remain untouched. This does NOT authorize JO2026/LO2600/2m-data migration or resets.
- Deployment dispatched once via deployer on2026-10-25; response queued/running, job/client-ref`0386b5e4-8ca9-41c2-9d34-4be9c1d3b26e`. Do NOT re-dispatch or poll/spin; await platform completion notification. No live-fix claim yet. After completion, testing_agent must verify actual Sitepe.app flows before finishing (user explicitly requires agent verification).
- Live test plan: `/app/memory/LIVE_AUTH_VERIFICATION.md`. Preserve new LIVE credentials separately from preview in`test_credentials.md` and provide only genuinely verified live credentials. JO2026/LO2600 remain preview-only; code publishing does NOT create those accounts.

### Re-requested deployment health check — 2026-10-25
- User again explicitly requested deployment-agent readiness health check. Ran readiness scanner ONLY; result **PASS**, no remaining startup/config blockers reported. No new deployment dispatched and no app/credential changes applied in this check.
- Scanner wording mentioned “auto-fixed” supervisor configuration, but its own resolution said no change needed. Independently read readonly supervisor file: existing static/bootstrap command is UNCHANGED and correct. Do not report a new configuration fix or substitute development-server startup.
- Verified auth fixes remain supported by testing_agent iterations104/105. Previously authorized publication was queued; completion has not been confirmed in current conversation. Actual post-publication Sitepe.app signup/login tests remain REQUIRED before a live-fix claim. Static readiness PASS cannot establish production rollout or live account existence.
- Remaining limitations unchanged: storage configuration/E2E blocked, JO/LO data preview-only,2,000-user certification and broader ERP journey checks incomplete. Optional improvement: make the existing readiness smoke suite a release gate.

### P1 — Upcoming
- Any production reset requires fresh explicit authorization and a verified recovery procedure. Global reset/restore HTTP endpoints are now hard-disabled in preview; do not re-enable the retired delete implementations.

### P2 — Future
- Site Lifecycle V1
- CEO Performance Dashboard
- Module-level business logging in routers
- CompanyReportPage.js component splitting
- Seeder data quality improvements

## Key Files (Post-Audit)
- `/app/backend/server.py` (684 lines — orchestrator + system routes)
- `/app/backend/routers/settings.py` (849 lines — Projects/Sites/Parties/Items/Banks)
- `/app/backend/stock_service.py` (75 lines — inventory stock management)
- `/app/backend/deps.py` (333 lines — shared dependencies)
- `/app/backend/report_logic_canonical/oracle.py` (787 lines — core business logic)
- `/app/test_reports/deep_audit_FINAL_all_15_stages.json` — Complete audit report

## Credentials
- Preview: Phone=9000000001, Company=GC0001; phone/company-code authentication (no password). See `/app/memory/test_credentials.md`.
- Production: Phone=7004186276, Company=KK5524
- CEO: From .env (CEO_PHONE, CEO_CODE)

### Current fork checkpoint — 2026-10-25: live access and data-loss safety
- User approved order live-auth verification → connected journeys/capacity → lifecycle/dashboard; additionally explicitly requested lightning-fast interconnected ERP and **one secure automated backup every day**. No new reset/migration authorized. Daily backup alone can lose changes since last snapshot (up to24h); never promise zero loss, whole ERP completeness, or2,000-user certification.
- Deployer cannot inspect production from this fork: current job maps to no deployment, so internal rollout state remains unavailable. **Public live testing is independent evidence**, not a rollout-status claim. No new deploy dispatched this fork.
- **Iteration106 LIVE:** https://sitepe.app serves main.5c3a4705.js with normalized6-char input. Created exactly one authorized labelled TEST company **ZZ3639**, owner9792953639 and nonadmin employee9892953639. Real signup→pending403→owner approval→employee login/me/refresh PASS; company confirmation persists until Continue.3/3 live API tests pass, no mocks. Credentials stored separately in test_credentials.md; this is an empty signup-test company, not JO2026 story data.
- Live mobile menu evidence is mixed: iteration106 failed visibility; main fresh390x844 regular click/menu/logout passed with token removed; iteration107 standard clicks intermittently failed, JS click passed. Do NOT call that JS fallback proof of normal mobile interaction. Troubleshooter suggested compositor/stacking issues; those explanations are hypotheses, not conclusive production trace evidence.
- **Actual P0 security defects found in code:** any company owner/admin could read global backup metadata or invoke global wipe/restore/factory-reset; backups claimed AES/dual-location SUCCESS but were plaintext tar.gz copies in TWO FOLDERS ON SAME POD; daily timer was process-local. No malicious/destructive probes executed and no company/financial data erased.
- **Preview safety containment implemented:** backup health is typed/redacted, staff denied; history/run/cleanup/restore/wipe require established require_ceo; all restore/reset/wipe/cleanup implementations hard-disabled (409) and unsafe delete/extract/restore functions removed. Manual creation503 pending secure replacement; legacy archives/logs preserved. History bounded50 entries and explicitly LEGACY_UNVERIFIED, no paths/errors. Legacy plaintext backup timer removed. **No new working encrypted backup or platform cron implemented yet.** Owner UI clearly says Setup required/Not active/Not verified; destructive controls removed.
- Consulted auth and object-storage playbooks; scheduled-recurring-tasks skill loaded. Existing phone/company Bearer login unchanged. Shared frontend services now source REACT_APP_BACKEND_URL via public runtime config or build env, not an empty relative base. Added backendUrl.js; no host hardcoded in product code.
- **Iteration107:10/10 tests across four suites passed**: seven backup/authorization tests + PhaseA verify-only + PhaseB verify-only + connected-role logins. Owner/auditor/second tenant/CEO guards, anonymous denials, bounded history, no backup-log mutation and readyz200 checked. No setup/reset/load/business writes. Frontend owner status/refresh, auditor denied with ZERO backupAPI calls, correct API host pass. Report test_reports/iteration_107.json; no mocked application APIs.
- Focused mobile hardening in preview: opaque header (removed overlapping blur rules), explicit header40/overlay50/drawer60 stacking, named close/overlay/sidebar testIDs+aria, smaller scroll region with non-shrinking logout footer, bounded company headings; narrowed broad overflow GPU selector to explicit scroll selectors. **Main real standard-click test5/5 open-close cycles (close button + overlay) and logout/token-removal PASS**,1920x800/390x844 screenshots with empty overflow lists. Builds mobile_navigation_build.log and backup_safety_build.log succeed. New mobile/security changes **NOT published/live-verified**.
- **Credential blockers:** runtime lacks EMERGENT_LLM_KEY, BACKUP_ENCRYPTION_KEY, WEBHOOK_CRON_SECRET; INTEGRATION_PROXY_URL exists. Universal-key retrieval is available but no key value was placed in source/reports; secure persistence/setup remains needed. Do not edit protected environment keys or request uneditable managed keys repeatedly. Existing attachments still503 pending runtime storage setup. No new .emergent/crons.yml yet.

### Immediate next steps after this checkpoint
1. P0: securely configure backup encryption and platform-cron authentication + managed storage access. Then implement bounded compressed/encrypted snapshot → remote upload → independent checksum/readback and isolated restore drill. Persist job/idempotency/lock state, immediate202 ack, .emergent/crons.yml once daily; no in-app backup timers. Do not claim active until actual endpoint and stored artifact/recovery verified. No auto physical deletion: managed storage playbook has no delete API. Retention/RPO/recovery-consistency need explicit truthful documentation.
2. P0: publish new safety/mobile fixes only via authorized correct deployment mapping and verify normal live mobile click/logout; current live verified signup credentials above remain usable. Existing production deployment has NOT received the backup safety guards from this fork.
3. P1: resume remaining24-person actor/date/report proofs (October-converted bill dates vs January plan, cash/petty cash, budget/WP/profit matrix), preserving independent expected figures and IDs.10/10 checkpoint does not cover those gaps.
4. P1: authorized external load path needed for100→2000; no edge bypass or capacity guarantee. Secure attachment upload/download/delete/isolation E2E after storage configuration.
5. P2: Site Lifecycle/CEO Performance Dashboard, backup failure alerts and regular non-destructive restore drills. No production reset is scheduled or authorized here.

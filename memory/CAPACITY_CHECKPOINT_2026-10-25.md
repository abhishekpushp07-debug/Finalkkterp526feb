# SitePe ERP verification checkpoint — 2026-10-25

## Scope/status
Approved connected 24-person construction story + millions-of-records / 2,000-user target. This is a verified incremental checkpoint, **not complete ERP certification or production/2,000-user readiness**. Production untouched; no further reset. Retain JO2026 (story), XX0000/GC0001 (diagnostics) and LO2600 (explicitly synthetic load data) separately.

## Verified changes
- Dashboard summaries rebuilt from real source collections after bulk fixture seeding. Corporate/site summary queries aggregate all matching summaries without the old1,000-row cap. Edit/date/site/checking changes invalidate the materialized dashboard appropriately.
- Bank-book repeated reads share cached source calculations. Mongo `report_versions` revision/pending fence invalidates across API workers; requests after completed bank-affecting writes cannot select the old cache version. Pending writes bypass cache. Only validated-shape cash-only expense creation is exempt (cannot affect bank balance).
- Actual API payment create→edit→reverse fresh bank totals tested in isolated XX0000. Duplicate reversal retry does not create another contra; cross-company/read-only request denied in targeted checks.
- Cash-source semantics unchanged: loan/FD/BG/receipt flows included, mirrors deduplicated, unreceived interest/lien/withheld commission not invented as cash.
- Browser/shared cache storage prohibited by `no-store`. Backend emits `private,no-store`; gateway's `no-store,no-cache,must-revalidate` is equally storage-prohibiting. Literal-header test failure corrected using RFC9111§5.2.2.5, not a weaker caching guarantee.

## Corrected financial checkpoint scope
Phase-A prefix: opening500,000 −original payments10,000/20,000/30,000 =440,000. Those exact source IDs and amounts remain independently asserted. It is **not** the final January closing once later-entered B events are present.

Full January: payments163,400 +FD50,000 +BGfee1,000 =214,400 debit; loan drawdown100,000 +government receipt180,000 =280,000 credit. Closing565,600. February debit45,000, credit7,500 →528,100. March unchanged528,100. No source numbers changed to fit the test.

## Evidence
- `test_reports/pytest/iteration99_main_postfix.xml`:10 pytest tests pass (Phase A, Phase B,8 fence units).
- `test_reports/pytest/iteration100_main_postfix_verified.xml`:17 focused tests pass (measurement/error-path/header/fence checks).
- `test_reports/clean_story/evidence.json`:31 mixed assertion rows pass; Phase B evidence81 mixed rows pass. Includes presence/role checks, not112 separate numerical proofs. Full planned actor/report matrix still partial.
- `test_reports/iteration_99.json`, `iteration_100.json` retained as historical findings. Closed: Phase-A checkpoint assertion; public no-store header semantics. Still open: protected public gateway prevents high-load acceptance.
- Fault-path unit tests use MOCKED transport/database doubles. Real API correctness and1VU smoke use the actual application. Storage integration is blocked, **not mocked**.

## Dataset and measurements
Run:`CAP97_20261024T232915Z`; LO2600 only. Exactly2,000,000 tagged source documents:600k bills,600k stock transactions,400k payments,200k receipts,200k cash expenses. Additional API-created load cash expenses are tracked separately.2,000 distinct approved nonadmin identities provisioned; provisioned≠served concurrently.

| Stage | Evidence/outcome |
|---|---|
| Historical50VU baseline |705 requests;50 distinct users; zero errors; original latency targets passed. Pre-v2 timing limitations below.|
| Historical100VU baseline |989 requests;100 users; zero HTTP failures; read p95~3.30s/write~4.91s, latency targets failed.|
| Optimized100VU attempt |948 requests;20 HTTP429 HTML challenges; reliability FAILED/aborted. Never count this as a passing100-user stage.|
| Corrected v2 smoke |1VU,30.620s measured workload,14 real requests,0.457rps,zero failures, read p95~646.96ms. JO source/master SHA256 unchanged. Zero write samples: no write-capacity inference.|
|250/500/1000/2000 |NOT REACHED.|

### Historical metric correction
Old driver counted status/non-JSON/missing-payload diagnostics as separate failed requests:51 diagnostics was wrongly presented as51 failures/948 (5.38%). Actual status map contains20/948 challenged requests (**2.11%**, still above1% gate). Historical raw files preserved. Old throughput denominator included recovery wait, and raw latency mixed successful/error responses and excluded JSON validation. Do not present before/after figures as fully comparable capacity certification.

### Measurement v2
- One failed request counted once; transport errors distinguished from data-integrity errors.
- Stop immediately on upstream429 HTML challenge; never solve/bypass/spoof it.
- Completed-stage gate; successful-response p95 includes JSON validation; recovery time excluded from workload throughput.
- Persisted write IDs must equal acknowledged IDs; amounts/cash flags and operation uniqueness verified. Unknown committed writes are failures, not ignored.
- SHA256 of27 named JO source/master collections compared before/after stage, not just row counts.
- Raw first/subsequent-response timings are NOT guaranteed cold/warm cache measurements. Actual server concurrency is not instrumented; client inflight and served-user counts remain separate.

## Gateway limitation
HTML `Just a moment...` responses and Cloudflare gateway headers identify an upstream challenge, not this app's JSON auth throttling. Exact rule/threshold is **unknown**; no access to gateway policy. Do not infer a fixed26–30rps limit or claim all backend capacity is proven. Protected preview testing cannot establish2,000-user acceptance. No further high-load run until an explicitly authorized testing path/policy exists.

## Remaining work
P0: authorized external load path; resume defined ramp safely and compare current-code correctness/per-route metrics. Include bank-changing writes, multi-tenant/query diversity and longer hold before broad capacity claims. Existing resources observed2CPU/8GiB and generator co-location are not production equivalents.

P0: finish remaining actor/source/date-scoped report proofs, cash/pettycash, budget/work programme/profit matrix. A04/A10 manifest bill dates are October despite intended January: confirm live sources, then apply audited fixture corrections if required, not silent expected-value changes. All-time party dues do not prove date-filtered ledgers.

P1: storage credential/configuration unavailable; genuine upload/download/delete E2E unverified (503). Global bank revision couples tenants; abandoned pending markers intentionally disable caching until safely investigated. Background/direct-DB maintenance writers require fence/flush discipline.

P2: Site Lifecycle V1 and CEO dashboard only when requested. Potential usability enhancement: source-by-source reconciliation panel alongside monetary reports.
# Iterations139–150 — verified scoped-access/drilldown slice

## Final checkpoint
- Full regression149:157pass10skip0fail; independent148 and final browser150
  verify portals, valid description IDs, resize-persistent record history,
  unique responsive controls and1920x800/390x844 overflow[]. Not whole-ERP proof.
- Final snapshot1660 source/event identities,1708 occurrences including Enter,
  blur and change handlers. Same-file API-write scan closed BG/wallet/filter/
  widget gaps; remaining Set.delete finding is local selection state only.
- ResponsiveTable mounts one active DOM variant and keeps hook order stable.
  ReportModal uses the existing Radix portal instead of fixed positioning inside
  transformed cards. HistoryOverlayProvider survives row layout changes and
  dismisses on route/access-scope changes.
- Budget access/zero-row usability tested; category cost overlap and canonical
  financial definitions remain separate originating-family audit work.
- IMPORTANT actual preview serves a static build: run yarnbuild after UI edits
  and compare external index with local assetmanifest. Earlier BG failures used
  stale servedJS; runtime aliases were correct. No auth/request-manager
  broadening was applied from the speculative RCA.
- Controlled BG fixtures144–147 are all CLOSED with zerocharges, restored active
  liabilities and bank9990.147 ACTIVE create/edit UI matrix passed beforeclose;
 148/150 then verified corrected modal/layout/history on retained sources.
  Do not recreate/reopen sources for read-only regression reruns.
- Source-effects lookup never asks operators for duplicate entry or writes
  accounting/stock data. Registered links only; empty/history-only means exactly
  that, not certification that every downstream family is complete.

User: “Complete kro yaar” — finish legacy explicit controls and scoped payroll/
report queries, then remaining source journeys, record history and reports.
Clarification answered: source→effects→history uses EXISTING entries; operator
does not re-enter the same transaction/effects. Never fabricate downstream rows.

## Contracts implemented and verified in documented scopes
- Payroll staff/slips source access requires ALL allocated sites. Lists, counts,
  pending-slip picker, staff dropdown, month dropdown, reports and salary CSV use
  identical authorized-source predicates. Salary payments join actual parent slip;
  a copied primary site alone cannot authorize a multi-site salary payment.
- Staff CRUD checks both old and new site allocations, linked sites belong to
  tenant; payroll selection validates whole requested batch before first write.
  Staff with historical payroll cannot be physically deleted. Legacy salary
  posting validates posting site/bank/dates before source+payment writes.
- Site-restricted legacy/comprehensive `/api/reports/*` use read-only query
  scope before aggregation/paging and scope-versioned cache. Exact collection
  shapes are enumerated; unknown collections fail closed. Shared projects need
  complete project-site authority for whole project budget/WO reports. Bank
  scope shows site movements, never claims company opening is site balance.
- Source-matching export view grants remain required. Comprehensive blank/fake
  Excel/PDF path replaced with serialization of the real report payload.
- Explicit control migration snapshot:960 unique reviewed source/event identities
  (998 occurrences), frozen in frontend controlPolicyManifest.json. Build-time
  binding removes actions before rendering; no DOM MutationObserver/text guessing.
  New/unclassified event identities fail build. Shared primitives and routing
  retain native semantics; manifests are not runtime business action selectors.
  Controls also receive instance-unique generated testids when absent; input and
  navigation elements are covered by explicit local/navigation adapters.
- Existing endpoint identities/login/grants untouched; containment removed only
  for routers now guarded by actual scoped queries. No financial history rewrites.

## Required test contract
- Existing real frozen PHAUD116/117 payroll and GC foreign slip. XX scoped employee
  read/report/CSV/summary/picker/payments must200 for permitted sources and absent
  for other sites; cross-site IDs fail before any mutation/audit/counter effect.
- Use real report manifests for bill/payment/challan/salary/fuel/receipt totals.
  Owner cache then narrow actor, disjoint actors in both orders; cold/warm/cache/
  export totals cannot include forbidden source IDs/names/amounts.
- Sweep all mounted legacy/comprehensive report routes with deterministic
  source filters and scope.200 alone not proof: compare known authorized source
  rows/numbers and forbidden sources. Explicitly classify no-source report cases.
- Browser matrix view/create/edit/approve/export actors across payroll, masters,
  checking, P2, FD/BG, workprogramme and native financial controls; no denied DOM
  or focus targets, Enter cannot submit a denied action. View-only filters work.
- Desktop1920x800/mobile390x844, no horizontal overflow. Owner regression intact.
- Restore real employee assignments/grants in finally. No new financial fixtures
  without a source-to-close contract. No whole-ERP/capacity assertions.

## Follow-on source→effects→history implementation
- `/api/global-audit/effects` uses existing audit.history.view plus exact source
  view and full source-site authorization. New reviewed registry649; no new role
  grants. Cross-module effects are redacted without their own view permission.
- Read-only `global_audit/effects.py` enumerates REAL reference fields checked
  against services/stored schema: challan→source_challan_id bill/stock, salary→
  payments/settlements, loan draw/payment/cash/rates, receipt→govt_receipt_events
  and mirrored govt_receipts, transfer→transfer_id stock, FD/BG/P2 cash records.
- UI Effects & history uses source recorded values and actual linked rows, not
  invented balances. Groups may reference one cash event; NO cross-group sum.
  Empty group is explicitly not certification of complete downstream effects.
  First50rows indicated, no silently computed/truncated totals.
- Existing detail-route affordance plus explicit loan detail, salary rows,
  FD/BG rows. Record modules without mapped effects show history-only coverage.
  Operator enters NO additional data; lookup never writes source/bank/stock.
- Record history now authorizes actual source rather than guessing resource from
  module text. Full salary-site authorization handles audit rows without site_id.
  Deleted records use authorized company audit snapshot, not unrestricted lookup.
- Iteration140 salary payroll shortcut bug fixed through exactpermission+dynamic
  navigation checks. Main browser retest passed both1920x800/390x844: no denied
  payroll shortcut/pay controls; direct `/reports/loan-interest` Apply works,
  exact reports.loan_interest.export toggles actual CSV download, nooverflow.
  This route already had selectors; prior140 tested `/reports` instead.
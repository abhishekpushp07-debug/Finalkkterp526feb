# Permission coverage audit — iterations 136–138 (verified slice; rollout ongoing)

## Approved priority
User: “Haan, isi priority mein”; “World best banao”. Finish permission review
before unverified source families, history rollout and canonical report migration.
Existing login, tenants and frozen financial manifests are preserved.

## Reproducible inventory, NOT whole-ERP acceptance
- 648 registered method/template pairs: frozen in
  `backend/access_control/route_policies.json`, with endpoint identities and legacy
  codes. Exact mappings replace runtime path-word inference. The baseline preserves
  policy identities; it does not certify every handler's tenant/site query.
- `rules.py` contains reviewed corrections. Future unknown routes have isolated
  unreviewed permissions; no collision with existing role grants. Super Admin
  remains unrestricted, but ordinary roles cannot receive unreviewed keys.
- Frontend `pagePolicies.js` explicitly maps mounted company pages. Unknown paths
  deny; legacy status alone no longer allows all pages/actions. Navigation uses the
  same policy. Remaining untagged legacy controls still use the old DOM fallback:
  this is a documented migration gap, NOT complete per-button coverage.
- `frontend/scripts/audit-access-controls.cjs` inventories interactive elements and
  missing selectors/explicit metadata. Counts are review signals, not bypass proof.

## Implemented changes (targeted independent verification completed)
1. Correct actual `/api/readyz` and `/api/livez` public health boundaries. Other
   endpoints cannot become public by sharing a path with another HTTP method.
2. Challan conversion has its own `.convert`; salary lock `.approve`, unlock `.edit`,
   loan rate changes `.edit`, cash-expense review `.approve`, quick-complete transfer
   `.approve`. Opening the checking countdown uses existing checking `.view`.
   No existing user grants are silently rewritten or broadened.
3. Generic report exports require the specific source's view permission as well
   as export. Source-report exports also require their own source-view grant.
4. Salary lock/unlock validate source identity and every allocated site before
   mutation. Salary export filters complete permitted records, requires view,
   rejects unauthorized site selection and fails rather than truncating >5000 rows.
5. Legacy `/api/reports/*` contains unscoped aggregates/shared caches. Until each
   branch is migrated, site-restricted users are denied these legacy reports.
   Company-wide authorized users retain them. New source reports keep their
   independently scoped contracts; company bank book is explicitly company-wide.
   Older payroll branches are also fail-closed for site-restricted actors until
   allocation-scoped reads/writes are completed. Source-validated native payout,
   lock/unlock and filtered salary export remain allowed with their proper grants.
6. FD/BG, stock count, market, audit trail, report and settings page/resource
   mismatches corrected. Selected financial action controls are removed during
   React rendering (including portals) using exact keys, not hidden after paint.

## Verification evidence — 2026-10-26
- Testing reports136/137/138 cover exact route/method registration, grant isolation,
  source+export requirements, foreign-tenant and out-of-site salary denials,
  exact mounted-page/catalog consistency and protected controls at desktop/mobile.
- Actual salary source and both automatic/legacy audit remain unchanged after a
  denied lock. Scoped export includes permitted1100 source and excludes protected
  rows when actor site changes. No actual mixed-site payroll fixture was created;
  this does NOT certify every payroll allocation branch.
- Fixture-contract `PERMISSION_FIXTURE_138.md` closes the false137 skips. Exactly
  one100-limit, zero-drawdown/rate/payment loan was created, UI action matrix tested,
  then officially closed. Bank opening10000/closing9990 preserved before/after.
  Original salary/loan/receipt/fuel sources were never reset or rewritten.
- Latest main full regression: **141 passed,9 intentional setup skips,2 dependency
  warnings**,146.82s. XML `test_reports/pytest/iteration138_full_paced.xml`.
  Earlier all-in-one attempt hit auth429/timeout; a second legacy batch also hit
  auth429. Fixed TEST-ONLY pacing (9.2s between real cache-miss logins, serialized
  in-memory session reuse); no app auth limit/env/session logic was changed.
  Preserve earlier failed/incomplete evidence rather than overwrite it.
- Builds succeed; report Apply/export and financial UI matrices verified at
 1920x800 and390x844. Immediate-resize sidebar screenshot looked transitional;
 stable-state normal menu/open/close tests passed in136/137. Unknown-route redirect
 fixed with explicit unavailable state and both-width acceptance.
- Static inventory138:1468 interactive JSX openings,657 without a directly
 specified test ID,12 explicit policy attributes plus control registry/parent gates.
 These include reusable wrappers and UI-library components: counts are migration
 candidates, NOT proof of657 security holes or full UI coverage.

## Remaining P0/P1
- Expand explicit per-control rendering to all legacy pages, including native
  buttons and report pickers. Complete unscoped salary/list/report and other
  handler-by-handler tenant/site query review. Inventory is not completion.
- Remaining originating-family contracts, record-history affordances and report
  migrations stay in the previously approved sequence.
- 2000-user capacity blocked by preview gateway limits; private uploads and secure
  off-server backups inactive. No production deployment, resets or key changes.
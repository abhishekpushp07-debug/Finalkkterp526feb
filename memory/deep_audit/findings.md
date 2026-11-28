# Deep Audit — working findings (read-only audit, started 2026-11-29)
Tools + raw results: /app/memory/deep_audit/ (a1_inventory, a2_get_sweep, a2b_census, a3_probes, a3b_bodies). No app code changed.

## Done so far
- A1 inventory: 872 routes (GET 569, POST 206, PUT 60, PATCH 19, DELETE 18), all 872 have an access policy. 771 frontend literals naming /api paths.
- A2 GET sweep (owner ST7301, real ids): 491 x 200, no 5xx except /readyz in-process warm-up, no Mongo _id, no NaN, no internal leaks.
- A2b field census: money always JSON numbers (int/float mix only), dates YYYY-MM-DD / ISO; nothing alarming.
- A3: no-token 401 everywhere except intended public; wrong method 405 (774 paths); cross-company GET with FU1750 ids: no leak (404/403 or empty); wrong query values: 29 x 500.
- A3b: 763 wrong-body probes on write routes (fake ids, TEST-AUDIT labels): 422/404/410/400, 0 x 500, 0 leaks; 90 routes read by code instead.

## Findings (draft, to be graded)
1. WP pages call routes that do not exist (confirmed): WP_StageDetailPage (boq lock/unlock, boq delete, prerequisites POST/PUT/DELETE, history GET, PUT stage (backend has PATCH), GET single material), WP_ApprovalsPage (approvals/{id}/decide), WP_ReconciliationPage (sites/{id}/reconciliation, achieved/{id}/reconcile). Pages are routed in App.js.
2. First-PIN creation (/api/auth/pin/create) needs only company code + phone (rate limited): after an Owner PIN reset, anyone with code+phone can set the PIN first and sign in.
3. Unauthenticated info endpoints: /api/admin/feature-flags (flags + internal doc paths), /api/service-info, /api/metrics (if flag on), /api/health (commit).
4. 200-with-{"error"} bodies: dashboard/company-report *_v2/contract/registry (flag disabled), simple-reports/kpi-drilldown unknown type, ci/run not found. CompanyReportPage relies on it (falls back) — do not change silently.
5. 500 on wrong query values: page/limit=-1 on /projects, /sites, /bank-accounts, /checking/audit, /market/item-rates, masters/smart/*, detailed-reports/salary-payments, p2/deals, p2/receipts, other-income/entries, support/tickets; bad dates on reports/projects/monthly-review, simple-reports/suppliers/unchecked, simple-reports/company/detailed-analysis.
6. CEO routes answer a broken token with 403 (others 401).
7. WP site actions (auto-progress, cascade-check, run-alerts) answer 200 for a site that does not exist.
8. Inline error text: 4 screens put response.detail straight into state and render it (SiteTransferDetailPage, LedgersPage, CeoCompanyPage, AccessControlPage) — a 422 list would crash the render (toast.error is already made safe in index.js).
9. Login/DB errors include exception class names in detail (503 'Database connection error ... (TypeName)').
10. CORS_ORIGINS falls back to '*' (no credentials, bearer only).
11. CONFIRMED (screen check, nothing saved): Stock Adjustment (/inventory/adjustment/new) and Inventory Transfer (/inventory/transfer/new) read `res.data.stock` from GET /api/inventory/stock, which answers `{"stocks": [...]}` (components/SmartSelectors.js:944 useSiteStock). Unit box says "Is site par stock nahi" even when the site holds stock (TEST P14 Screen Site: 1 bag TEST P10 Cement) -> Decrease / transfer lines cannot pick a unit.
12. CONFIRMED by call: WP stage history GET 404, BOQ lock POST 404, stage edit PUT 405 (backend PATCH); stage page opens from WP Overview / Matrix; 'WP Approvals' is in the sidebar and its decide call is 404.
13. SiteTransferFormPage shows '(… )' site name from latest-purchase-rate, which never sends site_name (cosmetic).
14. Tenant isolation: 123 unscoped filters fed by function arguments all sit behind a company-scoped read (own_session, site_of, scoped find) or are internal ids; db writes are also guarded by JournalDatabase._assert_company. No cross-company path found.
15. Rights (A3c): limited users Step Checker (15 keys) and S1 Site Supervisor (20 keys) called all 569 GET routes: every route outside their permissions answered 403 (only /livez 200, intended). No rights leak. The guard (access_control/guard.py) checks every /api route centrally.
16. Correction to 3: /api/admin/feature-flags, /api/metrics, /api/service-info, /api/ need a token (guard); only /api/health (commit hash) and /livez, /readyz are open.
17. object_storage.py: session_key KeyError / put_object ['path'] KeyError would surface as plain 500 if the storage answer changes shape (low).
18. Old open tabs after a deploy: lazyRetry re-asks the same (now missing) chunk; no 'new version, reload' prompt (low).

## PAUSED 2026-11-29 (owner: 'Deep audit aaj rhne do kal krenge')
Done: A1, A2, A2b, A3 (P1/P2/P3/P4/P6), A3b, A3c, A4a tenant scan, A4b field check (partial, noisy — only #11/#13 confirmed), A4c error-text scan, third-party adapters read.
Next when resumed: finish A4b manual pass (remaining candidates), money/checking/report paths deep read, then grade all findings (urgent/high/risk/low/ignorable) into /app/plan/deep_audit_report.md with exact fixes + contract tests. Nothing in the app was changed by the audit.


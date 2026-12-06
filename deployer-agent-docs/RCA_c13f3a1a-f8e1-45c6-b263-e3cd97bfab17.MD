# SitePe (ceo-auth-refactor) — Read-only Production RCA

Scope: investigation only. No deploy, no data edit, no secret change.
App: https://ceo-auth-refactor.emergent.host | active run c13f3a1a-f8e1-45c6-b263-e3cd97bfab17 | frontend_type = cloudflare (static served from R2) | tier_4.
Prod DB: labour-bill-preview-test_database.

## Important tooling limitation (affects log-based asks)
- The log reader caps history at 24h (you asked for 2 days) and this app's Loki stream is **saturated by `/api/health` probes** (fired every few seconds, all 200). Within the window the ONLY non-health lines retained were app startup/deploy events. I could NOT retrieve per-request 4xx/5xx/423/401 PERF lines for Settings, Universal-Report, or POST /api/roznamcha/expenses. No error lines were visible, but given the retention/volume this is NOT proof that none occurred.

## Deploy / restart timeline (UTC) — for matching against Issue A
Five deploys landed on 2026-12-06 (run completions): 08:52, 11:14, 15:13, 17:10, plus 2026-12-05 21:25. Startup logs for the active run show:
- `DEPLOY|ERP_API|2026-12-06T17:09:54|startup` and `...17:09:56|startup` (two worker starts)
- `WARM|server_warm|5010ms|pool+plans+indexes precompiled` / `5302ms`
So each deploy triggers a cold start that takes ~5s to warm connection pool + query plans + indexes before the first request is fully served.

---

## ISSUE A — "error box first, OK after refresh" on Settings & Universal Report
### Evidence
- Health is green: `GET /api/health` 200 in ~42ms. No persistent backend error observed.
- Frontend is Cloudflare/R2 (static bundle). High deploy cadence on Dec 6 (5 deploys).
- Cold-start warm of ~5s on first request after each restart (WARM logs above).

### Most likely cause (circumstantial — not reproduced in logs)
This is the classic **stale-JS-chunk-after-deploy** pattern, which matches the symptom exactly:
1. A browser tab open before a deploy holds old hashed JS chunk names. After a new R2 bundle is published, a lazy-loaded chunk (Settings / Universal-Report pages) 404s **once** → React shows an error box.
2. A refresh pulls the new index/chunks from R2 → page loads fine.
Secondarily, the ~5s post-restart warm can make the very first Settings/Universal-Report API call after a deploy slow or time out once, then succeed on retry/refresh.

### What I could NOT confirm
- No specific 423 "company locked" / 401 / 500 / >10s line on the Settings or Universal-Report routes is retrievable (retention limit above). Needs a DevTools capture of the failing request to pin the exact status.

---

## ISSUE B — supplier Roznamcha wallet spend "did not show on Checking"
Flow verified against data: roznamcha_expenses (spend_type 'individual' + party_id) → mirror row in db.payments (source_module 'wallet_spend', checked_status 'unchecked'), expense.wallet_payment_id = payment.id. Checking list = db.payments where checked_status in [unchecked, flagged], sorted OLDEST first, cap 500/type.

### Per-company (last 14d, party_id present; counts only, names masked)
| Company | expenses w/ party_id | supplier | subcontractor | labour_contractor | pending payments (unchecked+flagged) |
|---|---|---|---|---|---|
| EG55** (9c1089ed) | 6 | 2 | — | — (other 4) | 3 |
| WA26** (3a2dec9e) | 10 | 10 | 0 | 0 | 41 |
| EG90** (3036c5f7) | 15 | 7 | 5 | 3 | 1 |

Note: observed party_type values are supplier / subcontractor / labour_contractor. There is NO `individual` or `lender` party_type — "individual" is the **spend_type**, not the party_type.

### (1)-(4) findings
- (2) Expenses with NO wallet_payment_id in last 14d: **0**. Every party spend stored a mirror payment id.
- Mirror payment rows for all 19 recent supplier spends: **all 19 exist**, all `source_module='wallet_spend'`, `payment_type='wallet_spend'`, company_id matches the expense, and **none is_deleted** (wallet_spend is_deleted count = 0).
- (3) checked_status of those mirror payments:
  - EG55**: both unchecked (incl. most recent e916d9a4 @ 2026-12-06T15:25, and d2cfa904 @ 12-05) → correctly PENDING, they DO qualify for Checking.
  - WA26**: original(unchecked) + reversal(checked) pairs — originals are pending, reversals correctly hidden.
  - EG90**: all `checked` or `rejected` → already reviewed, correctly NOT pending.
- (4) Pending totals: EG55**=3, WA26**=41, EG90**=1. **No company is anywhere near the 500 PENDING_CAP**, so nothing is being hidden by the cap.
- (5) No POST /api/roznamcha/expenses error lines retrievable (retention limit). None visible.

### Conclusion for Issue B
**No data-level defect found.** The mirror-payment pipeline is working: every supplier wallet spend in the last 14 days created a valid, non-deleted mirror payment with correct company and source_module, and the unchecked ones are in pending state. The cap is not a factor. Therefore the reported "did not show up" is NOT an orphaned/missing/mis-statused mirror.

Plausible non-data explanations (ranked, tied to behavior observed):
1. **Sort order (code/UX):** Checking list sorts OLDEST first, so a brand-new payment lands at the BOTTOM of the list, not the top — easy to miss, especially WA26** which has 41 pending rows.
2. The specific row was already marked `checked` by a reviewer (several supplier mirrors are already checked), so it legitimately drops off pending.
3. The user may have been viewing a different company than where the wallet (and thus the mirror payment's company_id) resides.
I could not single out the exact reported transaction from counts alone; need the company/date/amount to locate it.

---

## Suggested fixes
- ISSUE A (Code/E1): add stale-chunk resilience on the R2/Cloudflare frontend — retry failed dynamic import()/chunk load and auto-reload on chunk-load error, plus cache-bust index.html — so a post-deploy stale chunk self-heals instead of showing an error box. Consider reducing deploy frequency and/or prewarming to cut the ~5s cold-start first-call penalty.
- ISSUE A (User/verify): after any deploy, hard-refresh / incognito; and capture the failing Settings/Universal-Report request in DevTools (status + path) so the exact error can be confirmed — logs could not surface it.
- ISSUE B (User/decide): provide the exact company + date + amount of the missing payment; check whether it was already marked checked or whether you were on a different company. Data shows it should be present and pending.
- ISSUE B (Code/E1, optional): default the Checking list to newest-first (or add a "newest" toggle / unseen indicator) so freshly created pending payments are not buried at the bottom.

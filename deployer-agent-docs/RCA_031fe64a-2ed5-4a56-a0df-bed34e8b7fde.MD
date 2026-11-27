# RCA — "Cannot add an individual lender in the Loans/Lender area" (ceo-auth-refactor / sitepe.app)

Read-only production diagnosis. Nothing was written, deployed, or modified.
Deployment: ceo-auth-refactor | active run: 031fe64a-2ed5-4a56-a0df-bed34e8b7fde
Production DB (resolved from MONGO_URL server-side): `labour-bill-preview-test_database`

## Problem statement
Owner reports that on the LIVE app, in the Loans/Lender area, he cannot add the NAME of an individual (a common person, not a bank) who gives a loan in cash or via a bank account.

## Answers to the 5 requested checks

### 1) party_types "lender" (is_active) per company
`party_types.company_id` is the company **UUID** (`companies.id`), NOT `companies._id`. Mapping:
- 9743828b… = JO2026 Journey Construction
- c3e85d16… = ST7301 Step One Test Co
- 3a2dec9e… = WA2606 Wallet Kharch Test Co
- 2db64047… = TE2571 TEST PIN Co
- ba520f66… = FU1750 Full175 Fictional Company
- 87c3619e… = NI0901 Nine Final Co
- 5fbcd4b8… = TE2520 TEST IT252 Co

**Every one of the 7 real companies has code `lender` with `is_active:true`.** JO2026 (the main one, closest to the owner's "live" company) has the full set: supplier, staff, government, subcontractor, **lender (is_active true)**, bank, labour_contractor — all active.
(119 party_types total; the many `pytest-kharcha26-*` company_ids are orphaned test fixtures with no matching `companies` doc.)
=> The "lender" party type is NOT missing/inactive. This is not the cause.

### 2) parties with party_type "lender" per company + status
Only **3** lender parties exist in the whole DB, all `status:"active"`:
- JO2026: "Lata" — active (1)
- FU1750: "Full175 Lender", "B1StaffLender Lender" — active (2)
- ST7301, WA2606, TE2571, NI0901, TE2520: **0 lenders**
(parties use a `status` field, not `is_active`; no inactive lenders exist.)

### 3) Non-2xx on POST/PUT /api/parties, POST /api/loans*, GET /api/loans/lenders — last 7 days
**Could not cover the full 7 days.** `fetch_app_logs` caps `since_minutes` at 1440 (24h), and the current pods only exist since the replacement deploy at 2026-11-27 ~10:40 UTC. Within the reachable ~24h window on the active run:
- Logs show **only** `GET /api/health 200` (health-probe traffic). **Zero** lines for /api/parties, /api/loans*, or /api/loans/lenders, and **no non-2xx** of any kind.
=> No error evidence captured, but the window is limited — I cannot positively confirm the full 7 days had no errors. No stored stack traces or 4xx/5xx detail strings were available to quote.

### 4) FF_VALIDATE_PARTY_TYPE_V1 in production
- **ENABLED.** It is hardcoded `("ENABLED", …)` in `backend/feature_flags.py` (FLAG_REGISTRY).
- `flag_enabled()` (feature_flags.py:233) reads ONLY the registry — it does **not** consult any environment variable. There is **no env override mechanism** for flags.
- No `FF_VALIDATE_PARTY_TYPE_V1` secret/env var is set in production anyway (confirmed via list_secrets).
=> Validation is on, but for JO2026 `lender` is an active party_type, so `create_party` validation PASSES.

### 5) Live company (JO2026 Journey Construction, UUID 9743828b…)
- bank_accounts: **1**
- roznamcha_wallets: **0 documents** — there is NO wallet doc at all for this company, so no `is_factory_cash:true` (active or otherwise) exists.
- loans_v2: **1** loan — `lender_type:"PARTY"`, `status:"active"`, `lender_party_id` = Lata's id (8e131783…).

## Root cause (what actually blocks the owner)
This is a **frontend/product gap, not a backend failure.** Verified via source + DB (not via a live API call — no prod secrets in sandbox):

1. `routers/settings.py::create_party` would accept a new individual lender for JO2026 (party_type `lender` is active; FF validation passes) — i.e. POST /api/parties returns 200, exactly as in preview. So the backend CAN create the lender.
2. But the Create Loan modal (frontend `LoansPage.js`) has **no inline "add lender"**. It only lists existing lenders from `GET /api/loans/lenders` (`routers/loans.py:155`), which returns bank_accounts + parties where `party_type:"lender"` AND `status:"active"`. For JO2026 that is exactly one person ("Lata"). There is no field in that modal to type a brand-new individual's name — so from the Loans screen the owner literally cannot add a new person; he can only pick Lata.
3. Secondary blocker for the "in cash" case: `loan_commands.draw_loan` (loan_commands.py:87) hard-requires a bank account — `if not req.bank_account_id: raise HTTPException(400, "Drawdown requires a bank account; opening debt uses opening balance basis")`. So disbursing/drawing a loan purely in **cash** (no bank) is rejected by the backend by design. JO2026 has only 1 bank account.

## Notable data/environment flag
Production MONGO_URL resolves to a DB literally named `labour-bill-preview-test_database`, and it contains only test/fictional companies (Journey Construction + several "Test Co" + pytest fixtures). There is **no company "JEELIVE"**. Either "JEELIVE" was only an example, or production is pointed at a preview/test database instead of the owner's real production data. The owner should confirm which company/environment he is actually using — if his real data isn't among these 7 companies, that is a separate and serious issue to raise with support.

## Suggested fixes
- **Code (E1):** In the Create Loan modal (`LoansPage.js`), add an inline "Add new lender" affordance that POSTs to `/api/parties` with `party_type:"lender"` and refreshes `GET /api/loans/lenders` — OR clearly route the user to create a lender party in Masters first. Backend already supports this. If cash loans from individuals are intended, also reconsider the `draw_loan` bank-account requirement so a cash drawdown is possible (today it 400s without `bank_account_id`).
- **User:** Workaround today — create the person in the Parties/Masters area as a party of type **Lender** (that succeeds, returns 200); the individual then appears in the Create Loan modal's lender dropdown. Also confirm which company/environment is live — no "JEELIVE" company exists in the production database (`labour-bill-preview-test_database`), which holds only test companies; if the owner's real data is missing, raise a support ticket.

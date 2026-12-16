# Preview test access (updated 2026-11-14 after user-approved cleanup)

Login = company code + phone + 4-digit sign-in PIN (PIN added 2026-11-24; no password). CEO credentials live in env CEO_PHONE/CEO_CODE (never copy values). Never store tokens here.

**2026-11-14 cleanup (user approved):** GC0001, XX0000, LO2600 (synthetic load), TE4676, TE7134, TE1475, IT5105, PE9301 and orphan test residue were HARD-DELETED from preview (2,037,505 docs). Backup: `/var/backups/pre_cleanup_20261114` (mongodump --gzip). Only **FU1750** and **JO2026** remain. Old tests that log in to the deleted companies will fail by design.

## Sign-in PIN (added 2026-11-24, preview test accounts only)

TEST_LOGIN_PIN: `4643`

- Every fictional preview account uses this one PIN. `backend/tests/auth_session_helper.py` reads this line (or env TEST_LOGIN_PIN) through `preview_pin()`.
- An account that has no PIN yet answers the sign-in with "create your PIN": make it with this same PIN (never another one), on the Create PIN screen or `POST /api/auth/pin/create`.
- PIN already set (2026-11-24): WA2606 WK Owner 9111102606 and WK Checker 9111102607. Others get it the first time they sign in.
- 5 wrong PINs lock that person's PIN for 15 minutes (then 30, 60 ...). Do not guess. Owner resets an employee PIN at Settings -> Users (needs the Owner's own PIN); an Owner PIN is reset only from the CEO panel (company page -> Reset Owner PIN).
- CEO sign-in (env CEO_CODE / CEO_PHONE) has no PIN: leave the PIN boxes empty.
- Also PIN set (2026-11-24): NI0901 9111100902 S9 Data Entry. WA2606 9111102650 "TEST PIN Emp" = signed up with the PIN, left PENDING approval on purpose (sign-in says "pending approval").
- Throwaway company TE2571 "TEST PIN Co" (owner 9111102571, PIN set) was made by the normal sign-up screen to test PIN at sign-up; empty, preview only.
- LIVE accounts (ZZ3639 ...) have no PIN until the PIN feature is released; after release each one creates a PIN at its first sign-in.
- In-process tests that mint a token must add `"pv": user.get("pin_version", 0)` to the token data.

## ST7301 create-only person (Pipeline 4.1, added 2026-12-11)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| TEST v41 Create Only | ST7301 | 9111107341 | the 7 app Create rights only (no View): names-only lists, own photos, Jaanch + Save. Same TEST_LOGIN_PIN. User id 9ed56e3c-bd67-4e26-a74e-b29600c5c4b5 (probe.py `who`). Made by tests/owner_app_v4/make_create_only.py (normal sign-up + owner access save). |
| TEST v42 Create Only Six | ST7301 | 9111107342 | (Guide 4.2, added 2026-12-12) only the 6 new app Create rights (site transfer, labour, trip, kiraya, fee, other income) + finance.bill.create (Fee needs it): names-only lists, Jaanch + Save. Same TEST_LOGIN_PIN. User id 2ea338ed-6ee7-4632-9119-507b97486aa9. Made by tests/owner_app_v4/make_create_six.py. |

## Full175 fictional company FU1750 (main audit company)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| Full175 Owner | FU1750 | 9017532522 | owner |
| F175 site_a_viewer | FU1750 | 9017532602 | site-scoped viewer A |
| F175 site_b_viewer | FU1750 | 9017532603 | site-scoped viewer B |
| F175 read_only | FU1750 | 9017532604 | read-only with SiteA report access (NOT a no-permission actor) |
| Full175 payroll staff master | FU1750 | 9017532601 | salary staff master (not a login user) |

- User rule (2026-11-14): FU1750 must contain only complete 0→end journeys. New entries are allowed only through the app's normal APIs and each entry must be taken to its full end (e.g. Batch 5 P2 missing cases). No random seeding; if more data is needed, max ~200 entries total, each journey complete.
- Use `/app/backend/tests/auth_session_helper.py` (paced in-memory sessions, ~9.2s per cache-miss login). Never relax auth limits.

## Clean story JO2026 (kept, fictional preview)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| Arjun Fictional Journey | JO2026 | 9000000201 | owner |
| Meera Accountant | JO2026 | 9000000202 | accountant |
| Iqbal Checker | JO2026 | 9000000203 | checker |
| Ravi Supervisor | JO2026 | 9000000204 | supervisor_a |
| Nisha Supervisor | JO2026 | 9000000205 | supervisor_b |
| Mohan Storekeeper | JO2026 | 9000000206 | storekeeper |
| Kavita Cashier | JO2026 | 9000000207 | cashier |
| Dev Auditor | JO2026 | 9000000208 | auditor |
| Neha No-Access Employee | JO2026 | 9000000209 | approved employee with NO roles/grants (replaces deleted XX0000/9000000126 "nogrant" actor; every report path → 403). Created 2026-11-15 via normal signup + owner approve |

- Cross-company actor for FU1750 tests = JO2026 owner 9000000201 (replaces deleted XX0000/1).
- Client Portal (2026-12-03): FU1750 TEST client 'TEST CP Alpha Infra Pvt Ltd' is tagged to Full175 Site B (portal On, 5 ready reports, keys revoked, company switch Off). Client keys are made by the Owner in Settings → Client Portal and shown once; never write a key here. Tests: `tests/test_client_portal_p1.py` (+ `_extra`, `_guard`).

## Throwaway step-test company ST7301 "Step One Test Co" (created 2026-11-20 by normal signup, preview only)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| Step1 Owner | ST7301 | 9111107301 | owner |

| S1 Site Supervisor | ST7301 | 9111107302 | site supervisor, limited to one site (do NOT reuse this phone for other test users) |
| Step Checker | ST7301 | 9111107303 | checker made 2026-11-22 by normal employee signup: Checking view + check, FD & BG view (NO edit), Receipts & Income view, **P2 view (finance.p2.view, direct grant added 2026-11-28 for pocket 9; NO P2 create / edit, so he cannot cancel a deal or a collection)**. Entries made by Step1 Owner are checked by this person (maker-checker). |
| Step Checker Two | ST7301 | 9111107304 | second checker made 2026-12-04 by normal employee signup + owner approval (`backend/tests/tools/so_second_checker.py`), SAME rights as Step Checker. Gives the **2nd Opinion** (Checking golden rule, Phase 1): a first Reject/Flag by Step Checker waits in "2nd Opinion" and only a different checker (not maker, not first checker) decides. |
- 2026-12-05: Step Checker + Step Checker Two also have `operations.inventory.view` (Owner access save via `backend/tests/tools/so_grant.py`) so they can check Stock entries (Phase 2.5), and `operations.stock_count.view` (Stock counts, Phase 3). Stock count tests `tests/test_rejected_stock_counts_iter401.py` (+ `_t2t_iter402`, `test_stock_count_race_t2t_iter402.py`) leave one final Rejected TEST count per run on purpose (snapshot twin).

- Phase 2 Rejected fixtures (2026-12-04, keep): bills BILL00227, BILL00009, BILL00261, BILL00008 are final Rejected (`tests/tools/rj_fixture.py`); BILL00228 waits in 2nd Opinion (first reject only). Tests `tests/test_rejected_bills_iter364.py` / `_iter365.py` read them.
- 2nd Opinion fixtures (2026-12-04, `backend/tests/test_second_opinion_iter363.py`): each run makes 2 TEST challans of ₹1 as S1 Site Supervisor (remark "TEST second opinion"); one ends Checked, one ends final Rejected (left on purpose under "Correct and send again"). WA2606 has only one checker, so its first-rejected entries wait in 2nd Opinion (by design). Old journeys `tests/tools/p9_*` predate this rule: a single reject now goes to 2nd Opinion, a final reject needs 9111107304.


- Pocket 9 (P2 in Checking, 2026-11-28) fixtures in ST7301, all kept: supplier "TEST P9 P2 Supplier", office cash wallet "TEST P9 Office Cash" (P2 cash collections go in / out of it), office site "OFFICE". P2 deals P200001 onward are test deals of `backend/tests/tools/p9_p2_checking_journey.py`, `p9_p2_collection_cancel_journey.py` and `backend/tests/test_p2_checking_iter299.py`. State after the 2026-11-28 runs: nothing of P2 waits for the checker (0 unchecked / flagged). Left on purpose: the rejected cash collections of P200005 and P200006 sit under "Correct and send again". A few other collections also read "rejected" because they were cancelled after being rejected (history is kept; they are no longer under correction). Each run of journey 1 leaves one more rejected collection; the journeys and the test file measure from the count they find at the start. Second cash wallet "TEST P9 Spare Cash" (S1 Site, balance 0) belongs to `p9_wallet_short_cancel.py`. `tests/test_p2_cancel_guards_iter300.py`, `test_p2_cancel_edges_iter295.py` and `p9_wallet_short_cancel.py` leave their entries waiting: run `python tests/tools/p9_pass_waiting.py` (from /app/backend, in the background, about 32 s per entry) so the Step Checker passes them. Two cancel entries dated 2026-12-28 (P2R00036, P2R00042) were made before the "not after today" rule and stay.
- Site "TEST P13 Photo Site" (code P13PH) in ST7301 is the photo-delete rehearsal site (pocket 13): `backend/tests/test_site_photo_purge_iter304.py` uploads TEST photos on its TEST challans, turns the ST7301 photo-delete switch on, makes the site inactive and really deletes those TEST photos (real Supabase). It must end ACTIVE with the switch OFF. `python tests/tools/p13_rehearsal_night.py 8` (from /app/backend) lets the night run stand 8 days later for ST7301 only; it refuses if any other site has a count running. Never turn the photo-delete switch on in any other company.
- Site "Lock Test Site" (code LOCKT) in ST7301 is the inactive-site test site: `backend/tests/test_phase2_lock_recheck_iter247.py` makes it inactive and active again; it must end ACTIVE.
- All write tests of the 26-step plan (Step 1 onward) happen here, never in FU1750/JO2026 and never on live. Each run of `/app/tests/step1/journey.py` makes its own site / parties / item (names end with the run tag).
- NOT deleted yet: the owner must say so (no hard delete without the owner's explicit action). It can be archived from the CEO panel.

## Throwaway Step 9 company NI0901 "Nine Final Co" (created 2026-11-21 by normal signup, preview only, started EMPTY)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| Step9 Owner | NI0901 | 9111100901 | owner |

- Phase 3 (Drive / red alert) test people in NI0901: 9111100902 S9 Data Entry (Drive add + rename, NO delete), 9111100903 S9 Checker (Checking view/approve + Drive View tick → Drive files reach his Checking), 9111100906 S9 New Joiner (plain employee, Drive view only). UI automation: get the token by `POST /api/auth/login`, then `localStorage.setItem('token', ...)` (login page rejects scripted typing).
- Phase 1 end-to-end journey (Step 9) and Phase 2 audit write-tests run here. Employees are added by normal employee signup (`POST /api/auth/signup/employee` or `/signup/employee` page) + owner approval; suggested phones 9111100902–9111100909.
- NOT deleted: owner decides.

## Wallet & Daily Kharch test company WA2606 "Wallet Kharch Test Co" (preview only, created 2026-11-21 by normal signup)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| WK Owner | WA2606 | 9111102606 | owner (maker of most test entries; may reverse) |
| WK Checker | WA2606 | 9111102607 | checker: workflow.checking.view/approve, finance.roznamcha.view/create/approve, finance.expense.view/create, masters.party.view, masters.site.view, finance.payment.view — NO edit right (cannot reverse) |
| WK Checker Two | WA2606 | 9111102608 | second checker made 2026-12-05 by normal employee signup + owner approval (`backend/tests/tools/so_second_checker.py WA2606 9111102608 "WK Checker Two" 9111102607 9111102606`), SAME rights as WK Checker. Gives the 2nd Opinion / final Reject in WA2606 (Phase 2 wallet + Daily Kharch fixtures). Same TEST_LOGIN_PIN. |

- Wallets: WK Staff Wallet (STAFF), WK Site Wallet (SITE), WK Factory Cash (OFFICE, never offered in Daily Kharch). Site: WK Site A. Party: WK Supplier.
- Maker-checker: an entry made by WK Owner can only be checked by WK Checker (and vice versa).

## LIVE test accounts (production, untouched by preview cleanup)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| TEST LIVE OWNER 106 | ZZ3639 | 9792953639 | owner |
| TEST LIVE EMP 106 | ZZ3639 | 9892953639 | non-admin employee |

- Frontend preview serves `build` via static_server.mjs: after UI edits run `yarn build`.
- Login page (preview only) has a "Demo IDs" panel: tap a chip to fill code + phone, then press Sign In.

## Iter-252 throwaway signup verification company TE2520 "TEST IT252 Co" (created 2026-11-23 via normal /signup/company mobile flow, preview only)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| TEST IT252 Owner | TE2520 | 9111125201 | owner (signup verification only) |

- Created during iteration_252 regression (Create Company card + royal-blue mobile signup verify). Login re-verified end-to-end. No further writes planned; NOT deleted (owner decides).

## Party bank / challan tests (2026-11-24)
- Company WA2606 (owner 9111102606, checker 9111102607 has no party-master right). Party "TEST PB Supplier" carries several test bank accounts (one main). Item "OPC WK" (unit bgwk), bank "WK Bank", site "WK Site A".

## CA Master Book test access (added 2026-11-25, preview company WA2606)

| Name | Company code | Phone | Role intent |
|---|---|---|---|
| CA Verma | WA2606 | 9111102677 | CA-only sign-in (`ca_only`): opens ONLY the Audit (CA) desk, read-only, shared period 2026-10-01 to 2026-11-30, all sites, download allowed. Same TEST_LOGIN_PIN. |

- `backend/tests/test_ca_book.py` puts this sign-in back to the shared period at the start of every run and reuses ONE secret link named "TEST_ca_book link" (renewed each run, so the list does not grow).
- Secret link: Owner makes it at Audit (CA) -> "Share with CA" (`/audit-book?view=share`); the link (`/ca/<token>`) and the 6-digit access code are shown ONCE. 5 wrong codes lock the link for a while (429): never guess a code, renew the link instead.
- WA2606 company tax details saved for tests: GSTIN 09ABCDE1234F1Z5 (fictional, Uttar Pradesh).
- CA sign-ins are not employees: they never appear in Settings -> Users or Role Access.
- Other links in WA2606 (state on 2026-11-25): "TEST_iter264 link" OFF; "TEST_ca_book link" ON (its test turns it on again at the end of each run); "View only CA" and "CA Sharma & Co" ON from hand testing (codes not kept anywhere; renew a link to get a fresh code). All expire 2026-12-24.
- A person without the Audit right who opens `/audit-book` gets the app-wide panel `page-access-denied` ("Access not assigned"), not `audit-no-right`.
- Screen sign-in selectors: `login-company-code`, `login-phone`, `login-pin` (click it, then type the 4 digits), `login-submit`.
- Universal Report tests (2026-11-25): FU1750 owner 9017532522 is the main account (4 sites; "Full175 Site A" is the inactive one); FU1750 staff 9017532604 has no access (403 / denied panel). A person keeps only 3 prepared books and a company prepares 2 at once: tests that need an earlier book's file must take it before making 3 more. `tests/test_universal_cards_usual_iter266.py` clears FU1750's saved usual chapter order before and after its run; never leave one saved in WA2606.
- Sites "TEST P14 Archive Site" (code P14AR) and "TEST P14 Screen Site" (code P14SC) in ST7301 belong to the 120-day archive (pocket 14). `backend/tests/test_photo_archive_iter305.py` uploads TEST photos on TEST challans of the first one and, in its last test, deletes them for ever (switch ON only inside that test). `backend/tests/tools/p14_rehearsal.py` leaves 3 archived TEST files + 1 fresh photo on a TEST challan of the second one for screen checks; no test makes that site inactive.

## Payment me TDS fixtures in ST7301 (2026-11-28, pockets 15-19; nothing to log in with, all under Step1 Owner)
- Party 'TEST P15 TDS Supplier' (supplier): used by tests/test_payment_tds_save_iter306.py, _show_iter307.py, _ca_iter308.py; each run cancels its own payments at the end. Kept examples: PAY00150 (Payment + TDS 99,000 + 1,000, challan TESTCH310A), a TEST P18 Payment + TDS 1,00,000 and Only TDS 500.
- Parties 'TEST P19 Bechin <time>' (supplier, bill 3,00,000 each), 'TEST P19 Labour <time>' (labour contractor) and salary staff 'TEST P19 Staff <time>' (slip month 2026-10) are made by tests/test_payment_tds_milaan_iter309.py and kept.
- Pockets 22-23: parties 'TEST P22 Register <time>' (labour contractor, PAN ABCPT####Q, one Only Individual TDS ₹777 kept from the first run) and 'TEST P23 Milaan <time>' (Payment + Individual TDS ₹5,000 incl. ₹50, cancelled in the same test).

## Owner 8-point round fixtures in ST7301 (2026-11-29, all kept, under Step1 Owner)
- Govt receipts REC00026/2026-27 (cfd37299-..., gross 10000, other 600 = seigniorage 300 + time ext 100 + cess 100 + misc 100) and REC00027/2026-27 (034cb06c-..., gross 1000, net 950, TEST PDF TEST_G4_iter320.pdf attached) — both left waiting in Checking.
- BG charge on S4T47004-BG: STAMP ₹10, remarks 'TEST G5 iter320'. Test file: backend/tests/test_owner8_round_iter320.py (logs in Step Checker, Step1 Owner, JO2026 owner).



## Phase 1 fixtures (2026-11-29, preview only)
- WA2606: office wallet "TEST W1 Disabled Cash" (id bfb49af8-82cb-465d-bef2-c232fe35977c) holds ₹4,200 and is left DISABLED on purpose (shows the "Disabled wallets (not in total)" line). Factory Cash "WK Factory Cash" (id ba922f80-84a4-4f50-a7ea-d3b5b50bc638) stays active.
- ST7301: salary suites add "TEST ..." staff + slips with part payments; TEST staff are made inactive at the end, salary payouts are never deleted.
- Old suites that sign in without the PIN (e.g. tests/test_wallet_kharch_maker_checker.py) cache `None` tokens in /tmp/wk_tokens.json. Seed that file first with tokens from `auth_session_helper.login_session('WA2606', phone)` for keys `owner` (9111102606) and `checker` (9111102607), and export REACT_APP_BACKEND_URL.
- tests/test_iteration119_cash_family.py uses a company (XX0000) that does not exist any more: it cannot run; not an app fault.


## Salary TDS / Slip PDF / Labour deals fixtures in ST7301 (2026-11-29 night, preview only, nothing to log in with)
- No new account. S1 Site Supervisor 9111107302 has NO direct permission keys (state after every run). `backend/tests/test_labour_deals_iter333.py` gives him the three `operations.labour_register.*` keys for its run and takes them back; for a screen check use `cd /app/backend && python /root/munshi_grant.py give` ... `take` (always run `take`).
- Deal fixtures: contractors "TEST Deal Petidar ld<time>" (suite, each run adds one + 2 TEST kist bills) and "TEST Screen Petidar sc74565" (screen run: deal on "S1 Site 230741", Plinth Fixed 1,000 with BILL00221/2026-27 ₹472 unchecked, 2 unchecked register entries).
- Salary TDS screen fixture: staff "TEST Screen TDS sc74565", checked Oct 2026 slip 65186dee-85bc-486c-8111-ec06eeddf79a with Salary TDS ₹250 still "To deposit"; STD00071 (cancelled) + STD00072 (cancel entry) wait in Checking; bank "S4T19358 Bank" (id 655a7ef4-1c96-4f8e-9ea6-37d462d5d757). Ids in /root/screen_prep.json.
- Run the Phase-1 suites (iter325-iter333) one at a time, never together (423 = another save of the same company is running, by design).

## Emergency Lock test codes (owner app Phase 3, 2026-11-30) — preview test company WA2606 ONLY

TEST_LOCK_CODE_WA2606: `730146`
TEST_OPEN_CODE_WA2606: `8203914657`

- Fictional codes of the preview test company WA2606 "Wallet Kharch Test Co" only (set through Settings -> Security). The real owner's codes are never written anywhere.
- `backend/tests/test_owner_app_p3.py` reads these two lines. It locks WA2606 for about 2-3 minutes and always opens it again. Run it alone.
- If WA2606 is ever left locked in preview: type the Open code in the PIN box of the sign-in screen (company code and phone may stay empty).
- Android app links of WA2606 are unlinked at the end of every run (Settings -> Android app shows none).
- A sign-in now also carries the company's lock count (token claim `ce`; it goes up at every Lock, so sign-ins made before a lock stop). `test_owner_app_p3.py` puts WA2606's count back to its starting value (0) when it ends, so in-process tests that mint a token for WA2606 keep working. If a test ever leaves it above 0, such tests answer 401 "Please sign in again.": add `"ce": <company_emergency.epoch>` to the minted token (as with `pv`).

## Phase 1 of plan 2026-12-01 (paise / BG-FD / masters) — test data, preview ST7301 only
- `backend/tests/tools/p1_fdbg_journey.py` and `p1_masters_journey.py` (run from /app/backend; token in /tmp/tok = ST7301 owner 9111107301) make TEST FD/BG/master rows and delete them again; FD/BG deletes leave "FD / BG delete" lines in ST7301 Checking (archive `fd_bg_deleted`), master deletes leave status "deleted" rows. Nothing else is touched.
- New BG needs a free FD of the same site (any bank) and a BG Purpose. Old tests that made a BG without FD were changed to link a record-only FD and close the BG before the FD.
- Android app page Yes/No + Download guide (.zip): use WA2606 owner 9111102606 only (Owner-only page).

- Subcontract fixtures (2026-12-03, ST7301, site "TEST P13 Photo Site", contractor "Ramesh hz24270"): theka on work "TEST WP 7F2B Foundation" (Fixed 5,00,000 + milestones, plan 35 bag) and theka on "TEST S4 Fixture Work" (plan 100 bag) used by `tests/test_subcontract_s4.py`. Both have only cancelled TEST entries, so they cannot be deleted (expected). Closed TEST i352 thekas on that site are residue of iteration 352.

## Phase 7 P2 fixtures (ST7301, 2026-12-05/06, kept)
- /app/test_reports/p2rj/fixture.json: D1..D4 deals + C1 (Rejected bank collection), X2 (Rejected cancel of cash C2), D3 (Rejected deal cancel -> live), D4 (Rejected deal, its 200 collection C4 counts). Do NOT edit them (snapshot twins).
- tests/test_p2_rejected_edit_iter386.py and tests/test_p2_edit_extra_iter386b.py make fresh "TEST iter386" deals each run (two 31 s Reject rounds by 9111107303 then 9111107304); their edited entries are left Unchecked in Checking.

## Phase 11 Day-1 rehearsal company (2026-12-05, preview only, fictional)
| Name | Company code | Phone | Role | Status |
|---|---|---|---|---|
| TEST Day1 Owner (company "Day One Rehearsal") | DA2698 | 9313144262 | Owner (signed up through /api/auth/signup/company) | approved |
- Sign-in PIN = the same preview TEST_LOGIN_PIN as every fictional preview account. Company info for tests: /app/test_reports/day1_company.json.
- tests/test_day1_fresh_company_iter408.py makes its own "Day1 ... TAG" masters, one challan -> bill, one bank payment per run (left Unchecked).

## Throwaway Phase 12 probe company PR1212 "Probe Audit Co" (fictional, created 2026-12-05 by normal signup, preview only)
| Name | Company | Phone | Role |
|------|---------|-------|------|
| TEST P12 Probe Owner | PR1212 | 9313112120 | Owner (attacker company of tests/tools/p12_write_probe.py) |
| TEST P12 Site A Person | PR1212 | 9313112121 | employee limited to "P12 Site A ...", holds every grantable right (tests/tools/p12_site_write_probe.py fixture) |
- PIN = TEST_LOGIN_PIN above. Ids of its sites / entries: /app/test_reports/p12_probe_company.json. Its masters were edited to "probe"
  by the probes on purpose (junk company: never use it for business checks).

## धर्म app — Preview test website (owner-given 2026-12-13; app testing ONLY here)

App server during development and testing (TEST data, random figures — judge filters / features / logic, never the numbers):
`https://construction-books-5--6d50sbnr.preview.emergentagent.com` → pipeline `/api/owner-app/v1` (guide 5.0.1 confirmed 2026-12-13, CORS `*`).
Release build (Play Store) server = Live `https://sitepe.app` (same deployment as ceo-auth-refactor.emergent.host). These test logins do NOT exist on Live; never use any real company.

Website sign-in = `POST /api/auth/login {"company_code","phone","pin"}` → `token`. Same PIN for all: `4643`. Never guess a PIN (5 wrong = 15 min lock). 10 sign-ins / minute / machine, then 5 min lockout.

| Who | Company code | Phone | PIN | user_id |
|---|---|---|---|---|
| Owner "Step1 Owner" (everything) | ST7301 "Step One Test Co" | 9111107301 | 4643 | 45fbf981-8219-4500-9e50-68038372c987 |
| Site Supervisor "S1 Site Supervisor" (one site only) | ST7301 | 9111107302 | 4643 | db7d6974-9a0d-41b8-aa99-6fad071fb972 |
| Checker "Step Checker" | ST7301 | 9111107303 | 4643 | 1bffb689-df9d-447e-a2f1-3b4a88bfcec1 |
| Owner (second company, cross-company check) | WA2606 | 9111102606 | 4643 | — |
| Owner "TEST APP Owner" (Phase 26 app sign-up, empty new company; made 2026-12-14 from the app's New company tab) | TE3200 "TEST APP Co 1955" | 7494850876 | same PIN | — |
| Join "TEST APP Join 1955" (Phase 26 app join request into ST7301, 2026-12-14; REJECTED by the ST7301 Owner via POST /api/users/{id}/reject → sign-in answers 403 "Your account has been rejected") | ST7301 | 7150160437 | same PIN | 33908e0d-f568-4403-9ac0-0147db4472b5 |

Phone link for the app (Owner only): website token → `POST /api/owner-app-links {"user_id": "<who>"}` → `code` (8 digits, 10 min, single use; max 5 phones per company) → app keypad (8 digits) or `POST /api/owner-app/v1/phone/link {"code","device_name"}` → `device_key` → `POST /api/owner-app/v1/phone/open {"device_key","pin":"4643"}` → token (8 h).
List / unlink: `GET /api/owner-app-links` (`phones[]`), `POST /api/owner-app-links/{link_id}/unlink`, `POST /api/owner-app-links/unlink-all`. Always unlink test phones at the end (0 phones linked on 2026-12-13).
Writes (masters, Checking decisions) ONLY in ST7301 or WA2606. Never Emergency-Lock ST7301; lock tests only by intercepting responses (451) in the browser.

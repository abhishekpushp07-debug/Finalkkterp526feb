# Lean audit notes (pocket log; for the next worker, not a report)

## Phase 1 — 2026-12-06 (Preview only)
- P1 kit: tests/tools/lean/{mask,census,ledger,wait,fnlines}.py + /app/memory/lean/KIT_CARD.md.
- P2 census: 1,642 files (backend 470 / 86k lines, frontend 544 / 71k, tests 596, tools 32); 13 frozen files. Ledger: all "pending".
- Trial 1 Final-Rejected (bills / payments): trial_rejected.py — ST7301 + WA2606, 13 parties, 48 Rejected, 141 counting:
  ledger rows / ledger Excel / Site-parties balance / list all right (naapa). Static: 19 candidate functions read; 2 real:
  * FIXED profit_site_batch._gross_receipts read govt_receipts without the Rejected rule (fast Profit-by-site path). Proof: S1 Site
    29 Nov 2026 gross 18,200 (fast) vs 8,200 (one-site) = REC00026 10,000 Rejected; after: equal on every figure, 3 companies.
  * FIXED async-export bills / payments CSV had no Checking column (rule: plain list exports keep a Rejected row and say so).
  Guard: tests/test_lean_trial1_iter417.py (4).
- Trial 2 Checking: all 4 decision paths (checking verify, roznamcha check, opening verify, pc check) call assert_not_maker +
  second_opinion.decide. Stored data (861 decisions, 32 modules): violations only before the rules (old_own 4: bg_charges x2,
  REC00001 FU1750, OI00002; old_same2 4: P2R00002/12/15, one pc entry) — history, untouched. trial_checking.py.
- Trial 3 Site privacy: p12_site_scope_probe ST7301 S1 supervisor 0 hits; PR1212 site-A person 1 hit:
  * FIXED /api/audit-logs (Audit trail) had no site scope: a site-limited person with the right saw every site's history
    (272 rows; BILL/CH/PAY of other sites). Now his sites' rows + his own actions (60); Owner unchanged. Probe: 0 hits.
  Guard: tests/test_lean_trial23_iter418.py (3, also runs trial_checking).
- Trial 4 Client portal: routes /v1/* behind the client session + views/guard; pack/book links: hash + 30 days + 30 opens + portal on.
  Last stored Client Portal Check (FU1750 client, 14 reports) all ok. No change.
  Note (not changed): the portal's after-change fingerprint covers only owner_app/ + client_portal/ code; report-engine changes
  elsewhere wait for the nightly check. Link opens: check-then-increment (a burst may pass 30 by a few).

## Phase 2 pocket 1+2 - Money + Checking (2026-12-06)
- naapa: 9 companies, 758 party ledgers: 0 problems (opening + rows = closing, running balance, summary sums, due/advance).
  Dues Book 536, Site parties 536, Total party dues 536, Party aggregate 420 parties = -ledger closing, 0 differences.
- naapa: 430 bills + 987 payments (all counting ones): each in its party ledger exactly once with its own amount; 0 Rejected /
  cancelled rows. Payment = sum of its rows (cash + payment_tds; salary may split in 2 rows); row kinds advance / refund / reversal.
- naapa: Site trace 69 (9 grand + 60 sites), 993 lines, 207 bridges: 0 problems AFTER fix.
  * FIXED routers/site_trace.py bridges used the OLD card formula: Total Expense = Bill + Total expense excl suppl;
    Status = Revenue + Income +/- Transfer Net - Total Expense. The live card (dashboard_widgets, owner rule 2026-11-26) is
    Bill + Advance to Supplier + Total expense excl suppl + Site transfer kharcha; Status = Revenue + Income + Site transfer income
    - Total Expense. Before: 7 site traces + 2 grand showed false 'not matching' (ST7301 S1 Site 191,374.81 = advance + transfer).
    Card numbers untouched (trace only).
- naapa: Checking: 0 decided entries kept their decision after a content edit (91 decided rows have no decision time: old data).
  162 drill-downs / 4959 rows: no final Rejected counted; 25 2nd Opinion rows listed and counted; 2 Rejected P2 deals listed at 0
  named REJECTED in the reference-only p2_receivables list (by design; P2 frozen F4).
- anumaan: money_sites.py Bill Value differs from plain bills because the v26 live rule builds Bill Value from challans / bill
  difference (not a fault). Old tests/test_backups_lender_trace.py 4 failures = fixed status numbers from an older data/rule
  (same 4 as speed regression); bridges now match there (siteA all_match True).
- Guard: tests/test_lean_money_checking_iter420.py (6 passed, 62s).

## Phase 2 pocket A - Permissions / privacy (2026-12-06)
- naapa: route policies = live routes 1023/1023 (now 1024 with /api/rejected-counts). No sign-in: 987 routes, 1974 calls, 0 bad.
  Other company: 599 routes, 454 canaries, 0 hits. Denied rights: 25 non-owners, 547 routes, 8599 checks, all 403.
  14 site-limited people x 599 GET routes: 0 other-site canaries. Limited ledgers/dues = owner filtered to their sites, 0 problems.
- anumaan (by design, not changed): Staff ledger hides a salary record that touches ANY site the person can't see (4 cases narrower
  than owner-filtered). Universal Report write routes are owner/super-admin only inside the handler (boss()). /livez /readyz public.
## Phase 2 pocket B - Reports vs ledgers (2026-12-06)
- naapa: outstanding reports 9 companies 333 numbers / 518 parties = gross ledger families; 5 rows 'not verified' (None, old loan /
  receipt history) kept separate. 1 old WA2606 staff party: generic salary payments without slips (-210 vs ledger -290) = legacy,
  not changed (new code blocks that path). Registers: 430 bills / 976 payments / 144 history numbers, 0 problems.
  JSON vs Excel: 114 reports, 79,426 numbers, 0 problems (2 need a filter: both refuse). Ledger Excel 101 ledgers / 974 numbers, 0.
- Guard: tests/test_lean_perm_reports_iter421.py (6 passed).
## Phase 2 pocket C - Rejected badge, last 30 days (2026-12-06)
- NEW GET /api/rejected-counts (routers/rejected_counts.py): final Rejected entries whose own entry date is IST today-30 .. today,
  only modules the person may view, own sites (salary: whole-record rule). 26 modules. Count only, no money.
- UI: Bills/Payments/Challans/Expenses/Govt receipts badge opens the list filtered to those Rejected (rejectedFromUrl, address
  cleaned). Other 21 modules: count pill beside the list title (RejectedBadges, no click). Checking page: module-wise strip.
- naapa: 77 badge-vs-list checks (9 owners + 14 limited): 0 problems. iteration_412 passed (no retest).
## Phase 2 pocket D - Owner app pipeline (app not built yet; pipeline only) (2026-12-06)
- naapa: lean/app_milaan.py: every report + every next level reachable by a tap, with ?raw=1 sources re-read on the website as the
  same person: 9 owners = all numbers are the website's own (money strict; counts = list lengths / group counts; footers = website
  column sums). Site-limited 14 people: same + 0 other-site canaries in app answers. Report Check (/check) ok for 9 owners + 4 limited.
- FIXED owner_app/r_dues.py kind(): 'Total Party Dues -> one type' asked the Party Types master for the type's name, so a person
  without masters.party_type.view got 403 on a tap the website opens. Now uses the report's own type label (load first). Numbers same.
- anumaan (not changed): Real Stock Status app tiles 'Aaya maal / Gaya maal (value)' = exact sum of the website rows; website has
  no such tile. 'Recognised Income' = website screen's own sum (effective revenue + income from source).
- Guard: tests/test_lean_badge_app_iter422.py (4 passed, 111s); owner app p1/p2/p3/s9 suites 25 + 31 passed.

## Phase 2 pocket A2 - Client Portal + CA doors (2026-12-06)
- naapa: Client Portal (FU1750 client, Owner preview session): 19 report pages (14 ticked + tap levels), 1,929 strings: 0 other-site
  name / id / entry no, 0 PII, 0 internal column (3 other-site names only inside Site-transfer lines, by design). Client token on
  611 website GET routes: all 403; writes 403/405; no token 401; Owner token cannot open /v1/me.
- naapa: CA secret link (ST7301, one site, downloads Off; made by the probe and switched Off at the end): 16 reads, 1,440 rows,
  27,958 strings: 0 other-site data; other site / mixed sites / earlier dates 403; left-out part 400; 4 downloads 403; link session
  as a sign-in token: 621 routes refused; after Off the session is refused. CA sign-in (WA2606, ca_only): 608 website routes 403,
  Audit book inside the period 200, before/after 403, Share page 403. No change.
## Phase 2 pocket E - Files, backups, schedules (2026-12-06)
- naapa files: 200 file rows (29 live with bytes, 163 purged by the inactive-site rule = 410 by design, 8 register rows of entries
  that never existed = old fixtures, untouched). Every live file's bytes = stored size + sha256 (supabase 14, archive 13, drive 2);
  27 thumbs open. 13 non-owners x 200 files: 0 opened outside the rule; other company 404; no sign-in 401.
- FIXED documents/service.py load_entity: salary payment photos had no site wall (site=None), so a site-limited person with the
  salary right opened the photo list of payments his Salary payments list hides (FU1750: 9-10 of 10, 3 people). Now the same
  wall as the list (salary_payment_pipeline: whole parent slip inside his sites). After: 28 hidden -> 403, 5 allowed -> 200, Owner 164/164.
- naapa backups: 9 companies health 'protected'; newest nightly ready (server + verified off-server); holds every list the company
  had at copy time; recovery test passed 9/9 (88,741 records reopened, counts match, both copies ok); nothing kept past 30 days.
- naapa schedules: crons.yml 5/5 enabled, contract ok; 7 cron routes check the secret first + hand off; 21 bad-secret calls 401.
  Preview nights: backup 8 of 14 nights; 9 runs left 'running'. anumaan: the preview pod is cut/paused at night (monthly book
  waits 1 hour in memory; the 7 AM catch-up does it - 11 succeeded). Production nights not seen from here.
- Guards: tests/test_lean_portals_iter423.py (2 passed), tests/test_lean_files_backups_iter424.py (4 passed, 201s).

## Phase 2 pocket R - Rejected pill opens its entries (Loans, P2, FD, BG) (2026-12-06)
- NEW GET /api/rejected-counts/{module} (9 modules: fd_master, fd_cash_movements, bg_master, bg_charges, loan drawdown /
  repayment / rate change, p2_deals, p2_receipts): same window, walls and query as the pill count; first 200 newest first.
- UI: pills on /fd /bg /loans /p2 are buttons: the list area shows only those Rejected entries (RejectedRows) with 'Sab dikhao';
  'Kholo' opens the entry's own place (FD original view, BG detail, loan detail, P2 deal). Checking strip chips of these 9
  open the same panel (?rejected=<module>, address cleaned). FD original view: position 'movements' JSON -> 'Movements counted'.
- naapa: rejected_rows.py 23 people (9 owners + 14 limited): 129 pills, 84 rows, 0 problems. iteration_415 passed (no retest).
- Guard: tests/test_lean_rejected_rows_iter425.py. Left as is (old, LOW): BG detail modal does not close on Escape.

## Do NOT re-run in read-only work (they write by design)
- tests/test_rejected_govt_iter371.py — re-decides REC00003 / REC00016 (2026-12-06 run: checked -> 2nd Opinion -> checked again,
  by the test's two checkers; numbers unchanged). Its 2 failures on re-run are one-shot expectations.
- tests/test_t1_rejected_probes_iter375.py — makes a TEST Rs 1 challan in ST7301 each run (one made 2026-12-06).
- tests/test_second_opinion_iter363.py — makes 2 TEST Rs 1 challans each run.
- tests/test_rejected_bills_iter365.py checking-status case fails once ST7301 has > 500 newer checks (recent_checks[:500]); the Bill
  tile still shows rejected 4. Stale expectation, not a product fault.

## 2026-12-06 Phase 2 part 4 - mobile
- Mobile screen audit (small Android 360 + iPhone 390): tool backend/tests/tools/lean/mobile_audit.py measures sideways scroll
  (document AND the page area app-main-content), cut totals, taps < 32 px, labels/icons pushed out of buttons, long text spilling,
  page errors, failed calls, writes on open. Final naapa: Owner 238 page-visits, CEO 14, site-limited supervisor 232 -> all 0
  (only POST is universal-report/estimate, a size estimate). Left by rule: frozen /company-report (F8) ~5 px over on 360 + 10 px money text.
- Fixes (mobile only, desktop same): mobile.css PHASE 16 (.tap-32 class, checkbox label 32 px), .text-xs 10 -> 11 px under 480 px;
  tap-32 on small links/icon buttons (report source links, Drive pill, alert pills, stock links, Roznamcha payment link, inventory edit,
  report back, masters link, signup links, Other Income/WP matrix delete, Budget pencils, stock clear x, CEO menu); heart badge shrink-0;
  header rows wrap (FD, BG, Salary payroll/slips, WP matrix + legend, CI pipeline, Other Income, Parties tabs); CI failure text breaks;
  Other Expenses breakdown rows fit (bar hidden < 640 px); CEO: date range wraps, broadcast columns stack, type tiles auto-fit, company tabs scroll.
  Small font bumps to 11 px: Real Stock badge totals, subcontract 'Fixed + plan' line, Payments TDS line.
  A first global button min-width rule squeezed text buttons (iteration_416) and was removed.
- Rejected pills on Loans / P2 / FD / BG open the same page's Rejected-only list (iteration_415 + polish; guard test_lean_rejected_rows_iter425 passes).
- Live Night Check (deployer, read-only, RCA_bf5d170d): nightly backup + morning mail ran and succeeded every night IST 11-30..12-06,
  0 failed rows, all 11 companies have a fresh remote-verified copy. Notes: monthly-book night row left 'running' on 12-01/03/04
  (the book waits 1 h in memory; a server restart cuts it; the 7 AM catch-up makes it) - bookkeeping only, not fixed yet;
  off-server copies 11-29..12-02 missing (key was not set then), fine from 12-03; one company failed 12-04 (network), fine next night.
- Tests: iteration_416 (found regression), 417 (fixed, found sideways page area), 418 (all fixed, retest_needed false);
  guard backend/tests/test_lean_mobile_iter426.py (2 passed).
Next: optional LOW - chevrons/alert X/budget icons to 32 px wide; monthly-book interrupted-row bookkeeping; then Speed.

## 2026-12-06 (g) Mobile polish follow-up (PREVIEW)
- Taps now must be >= 32 wide AND tall: tap-32 on table expand chevron (ResponsiveTable), red alert close X (Tracking/Owner alert strips),
  Roznamcha wallet icons, salary payout Edit, lender PDF/Excel icons, Universal Report chapters Clear, Budget month arrows;
  Parties type tabs smaller side padding on phones; CEO broadcast type tiles minmax 72 px (3 per row on phones, 5 on desktop).
- Naapa: Owner 238, CEO 14, site-limited 232 page-visits -> 0 sideways (frozen /company-report left), 0 cut, 0 small taps, 0 squeezed, 0 errors.
  iteration_419: frontend 100%, retest_needed false. Guard test_lean_mobile_iter426 2 passed.
- Found, NOT changed (auth, needs owner OK): login form's company-code box turns letters to CAPS, the CEO check is exact,
  so a CEO code with small letters fails from the form ("Invalid credentials") - reproduced on Preview; Live value not checked.

## 2026-12-06 (h) Live reports: stale files, Checking order, Speed Phase 2 (PREVIEW code; Live after next publish)
- Live RCA (deployer, read-only): A) Settings / Universal Report error once then OK = browser held old screen files after
  5 releases that day (old file gone). Fix App.js lazyRetry: after 3 failed tries of a screen file, one quiet reload
  (sessionStorage 'sp-code-reload-at', at most once a minute); background warm-up never reloads. B) wallet->supplier payment:
  no data defect on Live (19/19 mirrors ok, pending, far below 500); the new one sat at the bottom of oldest-first list.
- Checking: owner chose oldest first + 'Nayi pehle' button (GET /api/checking/pending?newest=true sorts the 500 window newest first);
  the 'X waiting · sabse purani/nayi N · M aur baaki' note moved to the top. Every 2nd Opinion (flagged) entry is now always
  listed outside the 500 window (tab counts no longer change with the order); total = shown + not shown. Card right part wraps on phones.
- Speed Phase 2: shared_state.py builds the Upstash TLS address from the saved REST URL + token (REDIS_URL still wins), keys carry
  a per-database prefix (Preview and Live never mix), and Redis is used only if its median PING <= REDIS_MAX_RTT_MS (30).
  Preview measured 212 ms -> 'SHARED_STATE|redis too far ... MongoDB kept' (Mongo here 0.3 ms). Live decides at its own start.
  Guard tests/test_speed_redis_iter427.py (3 passed).
- Answers given: wallet Category spend is checked in Roznamcha -> Expense Review, not the Checking dashboard. Concurrent Party
  (Except Suppliers) shows only types where no bill is made (Staff, Lender, and types flagged no_bill); every other type is a
  bill type and shows on the supplier side. no_bill is read by the rules but there is no switch in the app to set it (open item).
- Tests: iteration_420 (all pass) + iteration_421 (two minor follow-ups, all pass), retest_needed false.

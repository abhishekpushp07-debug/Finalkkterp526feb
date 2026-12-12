# SitePe: Roadmap / prioritised backlog

## Phase 2 roadmap sweep (2026-12-12, Preview) — older open lines checked against today's code
- CLOSED (fix found in code): Insights 222, 242, 243, 246/247, 248 (index audit_co_entity_date), 249; Client Portal 234, 235, 236/239, 240; P0 225/287 (GST prefill = last saved), 131/221, 176 (Dashboard notices other saves), 214 (company-level Other Income in drilldown, see CHANGELOG 10 Dec); CA/Tally TDS 183/184/189/190/193/195/197/204/205/213/229/220 (tally.py tds_events + 10 Dec changelog: first live bank payout day, reversal day, cash-only Milaan line, multi-site paisa split, sent-file freeze); 162 (total-party-dues without type); 215 (Other Income Edit), 219 (Milaan 'Other Income' reason); 300, 310, 311, 314/347, 317, 319, 321, 322/323, 327/328/342 (night slips save like the button), 333/335 (pay-accounts), 336 (deliberate: created_at + banner), 337 (auto recovery), 339 (slip indexes cover), 343/353 (cancelled slip keeps only what went to the CA), 345, 348/355, 349, 356, 357, 358, 359/361/362/369, 360.
- FIXED in this sweep: 279/282 KPI drill — an older slower answer can no longer overwrite a newer one; a failed load keeps the last figures and says "Figures nahi khule" (DrilldownShared useKpiDrilldown + DateRow).
- Speed pocket: brotli + pack-once for hashed files (static_server.mjs; main.js 146 KB -> 122 KB), entry files packed at start; pick lists (party/supplier/item) answer at once from the last answer of the same sign-in and drop older answers (SmartSelectors usePickList). Slow-4G (150 ms, 1.6 Mbps, 4x CPU) on preview: login form 2.05-2.11 s cold; Home 'Welcome' 2.6 s repeat / 3.2 s cold (preview proxy sends no-store, so every open re-downloads main.js; Live keeps the 1-year immutable cache -> re-check on Live). R-200 affected-party recalculation not built (prewarm meets targets). Server workers: Live stays at the platform's setting.
- STILL OPEN (non-money, P2): 223 Dashboard Other Income line, 227 checker without Other Income view right, 218, 224, 228, 230, 237, 238, 245, 250, 166/168/169/173/175, 158/159, 177, 308, 332, 340, 344, 325/330/331/338.
- Owner items stay owner items (Live rollout, DPDP sign-off, provider choices).


## After iteration_11 (2026-12-10, Preview)
- Insights check (iteration_13 open): 222 flagged-then-rejected Other Income still deletable, 242 show which party/amount differs, 243 Delete 409 message for old edited entries, 245 owner Report check memoized reader, 246/247 type and cross checks for Paid/Status too, 248 audit_logs (company_id, entity_type, entity_id) index, 249 CA link overdue clock, 250 Run check writes a session/result.
- Client Portal (iteration_12 open): 240 Insights reports marked 'Numbers barabar' without a numeric check, 235 Run check with no ticked report says OK, 237 universal-book-only link, 234 Current Status Excel tiles, 236/239 portal indexes, 238 keyboard access on the portal page.
- P0 open from review: 225 GST prefill should pick the last SAVED receipt (created order), not latest receipt date; 131/221 a failed or late site lookup can leave the old site's GST / miss RA GST on typed gross; 214 Company Analysis income drilldown misses company-level Other Income; 176 Dashboard does not notice another user's save made while it stays open.
- P0 CA/Tally salary TDS edge cases: 205 (bank + cash same period), 213/229 (replacement date uses whole-company last batch), 220 (TDS correction after send), 197 (instalment paise vs staff ledger running split).
- P1: 215 edit for ordinary Other Income in the list, 219 Milaan 'Other Income' reason, 223 Dashboard Other Income line, 227 checker without Other Income view right, 218 first poll baseline, 224 per-method speed switches, 228 company super admin access to the speed switch (now CEO only), 230 zero-state card.
- Phase 2 (owner plan): affected-party recalculation (R-200), large load, slow-4G first open 2.5 s, shared store in production only if its own startup probe is within 30 ms, post-2-Jan night-job checks. Phase 3: partitioning, India hosting, 10 lakh staff preparation.
- Golden note: FU1750 dues +20.52/day = lender interest accrual (verified with 9 Dec code), not a regression.

Updated 2026-12-08 (later). DONE in preview: report-check speed (2290 -> 1974 reads), Checking indexes, Monday-mail slow-report line, monthly-book night job fix (no 1 h in-memory wait; old 'running' rows > 6 h -> 'interrupted'), /inventory/reports fixed, Detailed Reports Excel/PDF (all pages).
NEXT (P0): owner publishes -> agent reads Live (send_to_deployer debug) after the next 1st-of-month night: the monthly-book row must be done, and the 5 old 'running' rows become 'interrupted' at the next night job.
THEN (P1): brotli + dropdown speed; Site inactive broad tool (audit rows counted as differences); TDS Register PDF, Site Cost Excel/PDF, Real Stock Status export (small, owner may not need); bigger drilldown popups; legacy document/backup tests rewritten for ST7301 (now 32 skipped); route inventory files refresh.
NOTE: earlier legacy test runs wrote 2 manual backups + 6 command rows + 10 audit rows in a read-only company (preview). Not deleted: owner to decide.

Updated 2026-12-08. DONE in preview: the whole Kharcha ka Ek Niyam programme (Phase 1 pockets 1-6, Phase 2.1-2.8, Phase 3 Cumulative; last reports iteration_437-439).
NEXT (P0): owner checks Preview -> publish -> agent reads Live only (send_to_deployer debug) for the night jobs line and the agreement cron.
THEN (P1, /app/plan/plan.md section E, one pocket at a time): Speed (report check cache, Monday-mail slow line, Checking indexes, brotli, dropdown), Site inactive (pre-image proof tool, reports regression), Reports B1 (Excel/PDF + date on remaining reports) and C (bigger drilldown popups), CA buttons screen check, stale tests, S1 console 403, /company-report 360 px overflow.
P2: section D only after owner's decision; F ideas only on request.

Updated 2026-12-07. DONE in preview: Contractor Deals C1-C7 (plan /app/plan/plan_contractor_deals_2026-12-07.md).
NEXT (P0): owner checks Contractor Deals in preview -> publish -> Owner presses "Purane deal hatao" in live Subcontract tab.
THEN (P0): resume Kharcha ka Ek Niyam Phase 1 pocket 2 (supplier provisional dues) per /app/plan/plan.md, then Phase 2 / 3.
Ideas: deal-wise PDF statement for the contractor; Owner app deal ledgers; Band deal auto-closes its stages (owner to decide).

Updated 2026-11-21. DONE 2026-11-21: Phase 2 audit (Steps 10–21 docs in `/app/memory/audit/`), 500-user speed (247 req/s, p50 63 ms), nightly backup 2 AM IST + 30-day keep + Excel/full data file download + upload, optional photos on Expense/Advance/Loan/Salary payment forms.
DONE 2026-11-21: Supabase keys added and verified (photos/PDFs now go to Supabase first, Emergent fallback tested).
Next ideas (not asked yet): photo on remaining small entries (loan drawdown/repayment, FD/BG movements, opening balances), 750+ heavy users = more server copies on deploy.

Updated 2026-11-20. DONE 2026-11-20: Category Jodo on all entry forms, Employee Tracking (page + red alert), Budget Provide Budget + Special Expense separate column (see PRD checkpoint 2026-11-20). Owner language: Hinglish. Owner does not test himself: reviewer + testing agent after every step.

## NOW: Phase 1 (owner: "far more important"). PLAN ONLY so far, no code written
Full plan, findings and owner decisions: `/app/plan/PHASE1_MASTERS_REPORTS_PLAN.md`. Wait for the owner's "start" before coding.

- P0 Part A: Item identity chain. Item Categories -> Units (ask categories while adding a unit) -> Items (inside a category, no unit) -> Party of ANY type (many categories; owner corrected "supplier only": service categories such as per-contract services and consultancy attach to individuals too) -> challan/bill shows only that party's items and that category's units. One item-category database everywhere.
- P0 Part A5: Remove old Mappings (Rates) screen and its data. Owner: "Purani mappings hata do, main sab zero se shuru karunga." Pending answer: delete only mapping links, or old items/units/categories as well.
- Unconfirmed assumption: each category marked Material (stock) or Service (no stock).
- P0 Part A3: Stock by unit family. Owner chose "Jahan pakka hisaab ho wahi jodo" (kg/quintal/tonne add up; pieces/bags stay separate).
- P1 Part B: Excel/PDF export + date options on every report, KPI popup and Company Insights (KPI #38 Aggregate Expense confirmed missing both).
  - 2026-11-24 done: screen-jaisa PDF (print page) + Excel for Ledger, Company Insights, Current Status only (owner: do not touch other exports until asked).
- P1 Part C: Drill-down popups much bigger, larger text, wide easy scrolling.
- Parked Part D: "PC": site-wise, for individuals. Owner will explain. Ask before designing.

Live diagnosis done (2026-11-19): unit `KG` and category `IRON` WERE saved on live (company EG9032); they looked missing because live caches master lists for 60 seconds. Item save fails with 400 (hard-coded form lists vs master names). No stuck lock. Live build does not yet contain the site-inactive feature. Empty duplicate company KK5528 exists on live: ask owner which one he uses.

## NEXT: Phase 2 (owner moved it here on 2026-11-19)
- P0: Site-inactive pre-image proof falsely passes (compares two 423 Locked replies). Do not rely on it until fixed.
- P1: Legacy `PATCH /api/sites/{id}/status` must return 410 for any payload.
- P1: Regression test of "Inactive sites" segments in remaining site-wise reports.
- P1: 7-day photo deletion for inactive sites with Restore; 120-day photo archive shelf. — DONE in Preview 2026-11-28 (pockets 11–14 of /app/plan/plan.md; see POCKET_PROGRESS.md). Live: owner's deploy; the photo-delete switch stays OFF until the owner turns it on per company.
- P2: Morning Control Email 7 AM IST; Approve/Check from report with 30-second timer; Inactive Parties threshold 1800 days.

## LATER: saved on owner's instruction ("memory me save kr lo", 2026-11-19). Not planned or designed yet
Employee tracking ("proper deep tracking"):
1. Kaun employee ne kya check kiya: per-employee record of every checking action.
2. Checking mein P2 bhi poora jaye: P2 entries must go through Checking fully (today Checking covers challans, bills, payments and Roznamcha).
3. Har employee roz website par kitni der raha, aur kis screen par kitni der.
4. Red alert when an employee's total time in a day is under 7 hours.
Ask the owner for details (who sees it, idle-time rule, working days) before designing.

Budget rework (owner, 2026-11-19, "future ke liye memory me daal lo"). Not planned or designed yet:
1. Budget has no date range. Add it.
2. Owner cannot find where to give a budget per head; today he only sees the daily edit boxes (till yesterday / today overrides on `/budget`).
3. His idea: a "Provide Budget" place: select month -> the whole list of heads opens -> he types the budget for each.
4. Spend then comes automatically for heads whose feature exists; for heads with no feature he enters the spend right there.
5. All such manually entered spend flows daily, category-wise, into a scope named "Special Expense".
6. It counts as expense at COMPANY level (not site) in every related report.
Current state for whoever picks this up: `frontend/src/pages/BudgetPage.js`, `backend/routers/budget.py`, `budget_actuals.py`; heads = Salaries, Interest, FD, BG, Land, PC, Agreement, Daily Kharch, P2 Amount Sent, P2 Commissions + per-site heads; auto spend only for salaries, daily_kharch, p2_commission and site heads; collections `budget_categories`, `monthly_budgets`, `budget_audit`.
Caution: point 6 changes company expense totals, which touches frozen Company Report KPI logic and the owner's kharcha rule (PRD Batch 13). Get explicit approval and a before/after proof when designing.
Note: Budget already has a head called "PC". Ask the owner whether the new site-wise "PC" feature is the same thing.

Voice entry (owner, 2026-12-07, "memory mein yaad rakho"). Not planned or designed yet:
- Once the app is fully built, entries will also be made by VOICE using the ElevenLabs voice API. Plan it only after the current
  Individual-hisaab pockets; use integration_expert for ElevenLabs when the time comes (the Emergent LLM key does not cover ElevenLabs).


## Standing notes
- Nothing is deployed to live unless the owner asks.
- 2000-user capacity not certified. Attachment storage / off-server backups status as recorded in PRD.md.

## Next (after 2026-11-20)
- P1: Report export/date audit (Part B1) for remaining reports not yet covered.
- P1: P2 entries fully inside Checking (tracking 'kisne kya check kiya' then includes P2).
- P2: "PC" site-wise for individuals (owner to explain). Budget already has a head "PC" (Special Expense).
- P2: Native date pickers -> shadcn calendar on Tracking/Budget (cosmetic).
- P1 (17-point list, still open): Govt Receipt save check end to end; Budget back-dated entry; BG/FD detail in Current Status; P2 on dashboard; Aggregate All date range; WP 423 retry on GET; redeploy + deployer check of Current Status 500.
- P2: Party-wise purchases — Excel / print of the section; link from an item card's "Total Bought" to its parties.
- P0 (owner action): re-deploy so LIVE gets the payment 0-box fix, the Challan/Bill pricing rule and tracking periods; then check on live: payment 10000, challan 10 x 100 - 100 + 50 + 20 = 970.
- P2: GST summary report split by material vs charges (uses the new per-charge GST %).
- P2: Tracking long-period comparison (this quarter vs last quarter per employee).

## Added 2026-11-25
- P1: redeploy to Live, then check: Audit (CA) page totals + Bank Book seal on the real company; one new PC entry drops the Factory Cash Wallet; payment 10000 box; challan 10x100-100+50+20 = 970.
- P2 (ask owner first): link old record-only PC entries to the Factory wallet (today they stay records); Audit (CA) GST summary sheet for the CA (GSTIN-wise purchase register); TDS section in Audit.

## Added 2026-11-25 (b) — after CA Master Book
- P0: second screen-test pass of the CA Master Book for what was only API-tested (list in PRD checkpoint 2026-11-25 "NOT CLICKED THROUGH ON SCREEN").
- P0 (owner action): re-deploy to Live; then save the company GSTIN in Audit (CA) -> Share with CA, make one link for the real CA, check Audit totals + Bank Book seal on the real company.
- P1: test "TDS deposited" with one real TDS deposit entry (none exists in preview data); confirm with the owner where he records a TDS deposit today.
- P1: `ca-portal/sections` should refuse `part=out` (400) instead of quietly serving In Audit rows.
- P2: GSTR-2B match (upload the portal's 2B Excel, show bills missing on either side); TDS quarter return sheet (26Q layout) from the party-wise TDS table; "send link on WhatsApp" button for a new CA link.
- P2 (ask owner first): link old record-only PC entries to the Factory wallet.

## Added 2026-11-25 (c) — after the Universal Report chapter order
- P0 (owner action): re-deploy so Live gets the new chapter order and the site cards; then open one whole book on the real company and look at the Current Status chapter (many sites: about 2 site cards per PDF page).
- P1: click-test the PDF / Excel download buttons and Copy link with an own order; try a Super Admin who is not the Owner.
- P2: let the Owner save one order as "my usual order" for every new book and for the automatic monthly book; drag-to-reorder on desktop; "Site cards only for chosen sites" switch when a company has very many sites.

## Added 2026-11-25 (d) — after picked site cards + usual order
- P0 (owner action): re-deploy (Live still has neither the chapter order nor the site cards / usual order); then save the usual order once on the real company and open one whole book.
- P1: try the site-card picker on a company with many sites (search, "Select these N", first-150 note); watch the first real monthly book made with a saved usual order.
- P1 (owner decision pending): `memory/test_credentials.md` in the repository.
- P2: save the picked site cards (and ticked chapters) as part of the usual set-up for new books and the monthly book; drag-to-reorder on desktop; GSTR-2B match; WhatsApp button for a new CA link; TDS deposit check with one real deposit entry.

## 2026-11-25 (e) — after the Owner's second deploy
- P0 (owner): run the Live checks listed in PRD checkpoint (c) "DEPLOY STATE" and report anything odd (say Preview or Live).
- P0 (agent, when the owner agrees): second screen-test pass of the CA Master Book buttons that were only tested through the server.

## Added 2026-11-28 — after the 14-pocket plan (all 14 DONE in Preview)
- P0 (owner action): deploy to Live. After it: (1) Photo Storage screen shows "Working aur Archive shelf"; (2) next morning look at the mail and that screen for a red line; (3) the photo-delete switch is OFF everywhere until the owner turns it on for one company (company name typed).
- P0 (owner decisions written in POCKET_PROGRESS.md "Open findings" / "Not changed, owner to decide"): Budget "Salaries" row misses old Salary Entry screen; four FD buttons vs "Total Principal"; Total Party Dues card ignores TDS; rejected P2 cancel entry stays stuck under "Correct and send again"; TDS deposit can be dated ahead and has no cancel; CA Master Book has no Bank Book check line for P2 bank / UPI money.
- P1 (needs Live or the platform, not provable in Preview): `photo-night` really firing at 2:30 AM IST; morning mail really arriving; backup restore + restamp on real data.
- P1 (old, still open): legacy tests/test_entry_documents.py failures; broad access regression (1 failed, 7 errors) and section-count regression (1 failed) from before this plan; Cash Day Book All Time; salary-slip wallet picker.
- P2 (Phase 2 of the photo plan, not built): direct 2-minute private photo link; cheaper storage class for the archive; a "try again" button for a set-aside photo.
- Preview leftovers of tests (not deleted, owner's yes needed): memory/open_items.md.


## Added 2026-11-29 (night) — after Salary TDS jama + Slip PDF + Labour deals (Phase 1 of /app/plan/plan.md DONE in Preview)
- P0 (needs owner's "Go"): Phase 2 = Checking shows the first 50 entries + "Show 50 more"; typing and tabs instant on phones (target 2-4 s -> below 200 ms).
- P1 (after Phase 2, owner's "Go"): Phase 3 = remaining speed work (Payments / Bills / Challans 100 rows etc.).
- P0 (owner action): deploy to Live when ready; then on a real phone press "Slip PDF" once and send it on WhatsApp (share sheet cannot be proven in Preview).
- Owner decisions open: a REJECTED kist bill still counts in "bill bana" (only a cancelled bill gives the amount back; no bill-cancel button today); munshi sees an Haazri / Kaam part's own rate (not the Fixed money); BG/FD minimum FD %; Total Party Dues card vs bill TDS; bill-TDS deposit cancel; Budget "Salaries" row vs old Salary Entry screen; Deep API Audit.
- P2 (not asked): PF / ESI deposit, TDS sections + rates, 24Q file, Form 16.



## Added 2026-11-29 (late night) — after Phase 2 + Phase 3 of /app/plan/plan.md (DONE in Preview)
- P0 (owner action): deploy to Live; then on a phone open Checking (50 cards + Show 50 more), Home and Payments once.
- P0 (owner decisions, nothing changed): bill Individual TDS deposit future date + cancel; Total Party Dues card vs bill TDS; Budget "Salaries" row; FD four buttons vs Total Principal; rejected P2 cancel stuck; CA Master Book Bank Book check line for P2 bank / UPI; BG/FD minimum FD %; rejected kist bill in "bill bana"; Deep API Audit; test leftovers delete.
- P1 (optional speed, owner's yes): brotli files server (plan in POCKET_PROGRESS.md C5); Checking indexes (company_id, checked_status, created_at) on payments / bills / challans at a quiet hour; shared dropdown (Select) opening ~310 ms at 4x CPU on every screen; lender ledger batch in the Dues Book (loan engine, careful); production worker count (Home with 20 people at once ~4 s on one worker).

## Added 2026-11-30 — Budget Salaries + FD four buttons DONE in Preview
- Removed from owner decisions: Budget "Salaries" row (now includes old Salary Entry screen) and FD four buttons vs Total Principal (now equal).
- P0 (owner decisions still open): bill Individual TDS deposit future date + cancel; Total Party Dues card vs bill TDS; rejected P2 cancel stuck; CA Master Book Bank Book check line for P2 bank / UPI; BG/FD minimum FD %; rejected kist bill in "bill bana"; Deep API Audit; test leftovers delete.
- P0 (owner action): deploy to Live when ready.

## Added 2026-11-30 (later) — Total Party Dues bill TDS DONE in Preview
- Removed from owner decisions: Total Party Dues card vs bill TDS.
- P0 (owner decisions still open): bill Individual TDS deposit future date + cancel; Total Party Dues card for Lender / Staff / opening baaki (cases 1–3); rejected P2 cancel stuck; CA Master Book Bank Book check line for P2 bank / UPI; BG/FD minimum FD %; rejected kist bill in "bill bana"; Deep API Audit; test leftovers delete.

## Added 2026-11-30 (latest) — Total Party Dues = ledger DONE in Preview
- Removed from owner decisions: Total Party Dues card for Lender / Staff / opening baaki.
- P0 (owner decisions still open): bill Individual TDS deposit future date + cancel; rejected P2 cancel stuck; CA Master Book Bank Book check line for P2 bank / UPI; BG/FD minimum FD %; rejected kist bill in "bill bana"; Deep API Audit; test leftovers delete.


## Client Portal (owner plan 2026-12-03)
- DONE Phase 1 in Preview (see PRD 2026-12-03 (c)). Owner deploys Live, then makes Live keys in Live and gives the guide zip to the booking-website agent.
- Phase 2 DONE in Preview: Total Party Dues, Dues & Advance Book, Individual ledgers (site-driven; owner said no no-site entries).
- Phase 3 DONE in Preview: client logo, Real Stock Status + Work Programme (portal + Android), site-wise / party-wise Company Insights, Monthly Client Pack (mail link + portal). Client Universal Book, pack summary card and role-wise reports DONE in Preview (2026-12-03 f).
- Live (January): company Krishna Kant Thakur signs up, client KKT Constructions Pvt Ltd · https://billpe.com — checklist in LIVE_CLIENT_SETUP.md (Owner deploys).
- Small open bug in the Android pipeline pocket: total-party-dues.type/.party without type = 500.
- Later (not started): WhatsApp pack, photos/attachments toggle, client filters/logs in Owner website/Android, bank/loan/CA pockets only if asked.
- Known, deliberate: outside site names shorter than 8 letters are caught only as a whole cell (avoids stopping reports on words like "Office"); client reader carries the website's "sees subcontract money" sign (finance.bill.create) but every client call is GET-only and portal/pipeline-only.

## Open from review iteration_4 (2026-12-09)
- P1 Tax Office page right: decide if payments/refunds need payment / income view too.
- P1 Bank Master view implied for every entry maker (FORM_LISTS) — owner decides if refund makers should lose it.
- P1 Other Income create: duplicate-retry guard and assigned-site check.
- P2 GST drilldown site name for bills/payments; refund FY older than 4 years; editor for refund FY/bank.

## Open after Scale Phase 1 (2026-12-09, review iteration_7)
- ~~CA Tally: security / EMD deposit refunds and a separate 'Security Deposit with Department' ledger — R-BUG-149/150.~~ CLOSED 12 Dec: 149 already fixed (jama wapsi = minus deposit payment, same deposit ledger); 150 built (receipt tick 'Yeh Security Deposit hai' → own ledger; check_p2_security_ledger.py BAD 0).
- ~~CA Tally corrections 157/124, 114/123/155, 146, 127, 144~~ CLOSED 12 Dec (sweep): same() compares Tally ledger names; queued_docs/inside() keep period+share; reversal vouchers carry numbers (peek: 0 without number); history pages; entries error shown.
- ~~R-BUG-071 / 156~~ CLOSED 12 Dec: shared save intent (sessionStorage) + check_p2_refund_key.py BAD 0; 156 lock kept while saver writes (business_commands/service.py).
- Report lane helper does not run startup checks (Redis RTT) — R-BUG-158; keep REPORT_LANE_V1 at canary until fixed. Redis-off switch (R-BUG-159).
- Malformed whole-XML validation for Tally list / Day Book uploads (iteration_6).
- Phase 2/3 of the scale plan: cache, per-screen one-trip reads, sharding/hosting decision, production-like load test (owner's permission).

## Open after the 13-pocket plan (review iteration_8, 2026-12-09)
- ~~P1 R-BUG-156~~ CLOSED (see above).
- ~~P1 R-BUG-147 / 161~~ CLOSED (sweep 12 Dec): moved vouchers = changed not cancelled; per-batch send_of snapshot.
- ~~P1 R-BUG-162~~ CLOSED: Journal now on the day the slip is first paid (unpaid slip has none) — tally.py notes.
- P2 R-BUG-169 / 168 / 170: Milaan 'Tally file' = all In Audit sections on (label it), site-restricted CA login gets 403, show business profit.
- P2 R-BUG-164 (other refund on a penalty receipt -> penalty refund ledger), 166 (salary slip month index), 173 (deposit return date / overdue), 174 (helper restart EOF), 175 (staged switches for held TE / salary TDS).
- 2 Jan 2027: scheduled jobs check. Owner decision: which test companies / rows to remove (JAN1_READINESS.md).


## Next (from iteration_9 review, 2026-12-09)
- P0: Salary TDS first-paid rule with later-dated reversals and cash (non-Audit) payments (R-BUG-183/184); multi-site salary payment split for site CAs (R-BUG-189/190).
- P1: site-only Milaan incl. FD principal loss (186); old batches without snapshot/section (161/187); moved voucher state (147); refunded component on multi-part 'other' refunds (164); receipt site-rate memo + detail-card mode (131/185).
- P2: overdue UI polish (179 site filter in link, 180 per-deposit amounts, 181 dialog permission, 182 full history with time, 188 error + retry).
- Speed: cold (after-save) dues/analysis engine N+1 reads; slow-4G first load; Phase 2 paid steps only after owner 'haan'.

## Next (from iteration_10 review, 2026-12-10)
- P0: R-BUG-176 Dashboard still shows earlier stats during the 423 retry window (clear stats when a read starts waiting); R-BUG-193/204 salary TDS: reversing the first of two live instalments (owner rule reading) and freezing an already-sent event against a back-dated payout; R-BUG-195 reversal of a part refund keeps its part.
- P1: R-BUG-131/203/211 receipt site GST memory (local unsaved choice vs saved receipt, late lookup); R-BUG-197 paise remainder rule = payroll largest-remainder; R-BUG-198 CA secret-link overdue screen; R-BUG-196 per-jama amounts on Dashboard card; R-BUG-205 cash instalment line after a bank one; R-BUG-206/207.
- Speed: R-BUG-200 changed-party-only recalculation (not built: prewarm met the targets); R-BUG-199/208/153 rollout states + runtime switch + shadow parity for prewarm/showcase; R-BUG-201 shared store must carry figures only (no names/phones) before it is ever enabled; indexes 210/212.
- Phase 2 (owner 'haan' per cost): nearby shared store (≤30 ms) for many servers, slow-4G 2.5 s, load test, night jobs after 2 Jan 2027.

## Open after Phase 1 build (review iteration_17, 2026-12-11)
- Fixed this turn: R-BUG-313 (raw Jaanch owner-only), 315 (salary slip / staff advance open), 316 (item last_rate hidden without View), 319 (kpi-drilldown site scope).
- P1: R-BUG-291 row check rebuilds expected rows with the same mapping (make an independent mapping); 318 release gate /check skips child reports and empty comparisons count as OK; 314 photo listing treats Checking view as entry View; 308 open without checking.create gives unstamped detail (website rule?); 287 site GST after a later zero-GST receipt (owner rule: last saved receipt with GST).
- P2: 310 salary payout filter uses current staff designation; 311 salary slip rows no entry link, non-checker entry links for Step-4 types; 317 people-register search vs check counts; 300 can_decide ignores maker-checker; 320 rejected 11th photo object stays in storage; 321 PDFs counted in the 10-photo limit; 322 staff picker index; 323 salary check needs Detailed Reports right; 324 no checks-only switch for Jaanch (proof passed, switch not built).
- Phase 2 (after Live): 5 more Creates, offline drafts (R-BUG-288), night jobs after 2 Jan 2027, speed targets, shared store (cost approval).

## Phase 2 additions from the salary-plan audit (2026-12-11, memory/audit/AUDIT_2026-12-11_SALARY_PHASE.md)
- Global History line when a never-used staff is deleted; one-live-slip-per-staff-per-month guard (check old data first) for Make again / Cancel double clicks.
- Index review (200 MB indexes for 245 MB data); split the biggest files when next touched (transactions.py, CompanyReportPage.js, SalaryModulePage.js).
- Bank account form two-column squeeze on phone; legacy KPI detail popup as a full page.
- Salary plan Phase 2 items: haazri salary, pay many staff with a bank file, slip PDF / WhatsApp.

## Open after review iteration_18 (2026-12-11, salary phase)
- R-BUG-327/328/342 night slip maker: runs outside the salary command lock/journal and revision (overlap with a manual Payroll Run at 2:30 AM could double a slip; dashboard revision not bumped).
- R-BUG-343 CA Tally: a cancelled (rejected) slip whose TDS journal was already sent drops that journal + its reversal from export (tds_cuts filters rejected slips).
- R-BUG-337 auto slips carry no advance recovery (Staff Master has no saved recovery option); R-BUG-336 missing-slip check uses created_at when joining date is empty.
- R-BUG-333/335 party-bank picker API under Party View only (full numbers to party-view users; salary users without Party View see an empty picker); R-BUG-340 old salary payouts without staff_party_id show no fallback account.
- R-BUG-345 employer PF/ESI stay 0 after editing a zero-basic slip back; R-BUG-344 Staff edit 'Naya' bank account saves before the form; R-BUG-332 no-slip 'Slip banaiye' does not return to the payment.
- R-BUG-279/282 KPI drill failed/overlapping loads; R-BUG-319 Bill Efficiency site scope; R-BUG-339 index (company_id, month, staff_id); billpe summary R-BUG-325/330/331/338.

## Open after review iteration_19 (2026-12-12, end of Phase 1)
- Salary money timing: 348 (late past-month slip caps recovery by today's pending, not month-end), 355 (cancel + make again: old recovery reversed today, new one backdated -> January shows two until reversal), 353 (unsent cancelled slip still yields payout + reversal TDS journals in CA export).
- Phone: 354 (same-key retry after supplier/item rename can 409), 360 (Trip/Kiraya/Labour read-only facts thin), 356 (salary slip Checking lacks allowance/deduction lines), 351 (checks-only Jaanch passes before wallet funds check — by design, note shown), 347 (Checking photo before review open).
- Report check depth: 291 (independent check covers amount only), 318 (deeper level opens one child; zero-row gate).
- Smaller: 349 staff bank second request, 310 designation on payment day, 357 joining-date banner shows 3 names, 358 salary slip indexes, 320 erase retry, 359 guide samples still 4.1 (regenerate with --live).

## Open after review iteration_20 (2026-12-12, Phase 2 batch)
- Fixed: 365, 364, 368, 366. Open: 291/318 (register check depth), 354 (retry fingerprint after commit), 347 (Checking photo access has no
  expiry), 361/362/369 (guide examples / zip completeness / error text), 320 (erase retry only on next upload), 363 (owner transport charge in
  Trip warning), 367 (erase_pending index).

## Guide 5.0 next (2026-12-12)
- P0 pocket 0b: add the 19 website reports not yet in the phone pipeline (Outstanding Payables/Receivables, Expense/Inventory/Site-transfer/
  Roznamcha/FD-BG/Salary S02–CTC03/Full Reports, Category Kharch, Material Rates, Low Stock, Stock Table, Wallet/Staff ledger, Owner Alerts,
  Audit Trail, Detailed Reports other tabs) — then their pages get parity tables; Phase 0 acceptance waits for this.
- P1 Owner accepts Phase 0/1 → write full Phase 2 pages (Challan/Bill + Individual subtypes + stock + transfers + Market Rates).
- P2 last build phase: website-equivalent sign-up in app, Play Store pack (listing, privacy, data safety, review login, account delete).

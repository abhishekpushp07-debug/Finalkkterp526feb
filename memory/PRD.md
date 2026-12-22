# SitePe ERP — Product Requirements Document

## Original Problem Statement
Build a world-class construction ERP (SitePe) with comprehensive site, bill, challan, payment, expense, salary, inventory, loan, and reporting modules. Historical sessions reported extensive audit/test coverage; these claims are NOT current proof of complete business journeys or production capacity. The user explicitly rejected surface/random-data testing and requested complete connected entry journeys and millions of records/photos. Latest message restates **2,000 simultaneous users**: use this as the first measured capacity gate, retaining earlier **200,000+** as a later scale objective; neither is certified. User explicitly requests autonomous deep audit→plan→build, no questions or approval, features first then reports one-by-one. Source business contracts: `/app/plan/plan.md`; latest code-backed impact/risk/execution register: `/app/plan/CONNECTED_AUDIT_116.md`.

## Working method (owner 2026-12-03)
- Every agent on this project follows /app/memory/product/lean-context/SKILL.md (+ ctx.py helpers, EMERGENT_NOTES.md). Golden rules and testing rules stay first.

## Current state (2026-12-08)
- Programme "Kharcha ka Ek Niyam + Har Type ka Apna Hisaab" (`/app/plan/plan_kharcha_ek_niyam_2026-12-07.md`): Phase 1 (pockets 1-6), Phase 2 (2.1-2.8) and Phase 3 (Cumulative real kharcha) ALL DONE IN PREVIEW, NOT LIVE until the owner publishes. Last reports: iteration_437 (wallet kharch in Checking), iteration_438/439 (Cumulative).
- Master list of remaining work: `/app/plan/plan.md` (B1-B9 done; next = section E open items in order, D only on owner's decision, F only on request).
- Simplicity programme (owner 2026-12-08, rules in `/app/AGENTS.md`): biggest modules first, same behaviour proven by API/UI snapshots, a useless/duplicate feature is removed only after owner's yes. Done in Preview (iteration_440): R1 reports_simple.py 2511->1673, R2 dead modules (~3.4k backend lines + 5 frontend files), R3 CompanyReportPage.js 2536->1416. R4-R12 (iteration_441): debug panel, 5 dead dashboard endpoints, old salary API + 2 orphan pages, ~800 dead backend lines, ~309 unused imports removed. Owner made me CTO (decide myself); Insights v1 kept (site-inactive proof reads it).
- Golden rules: `/app/memory/GOLDEN_RULES.md`. Test logins: `/app/memory/test_credentials.md` (ST7301 writable, WA2606 for wallet).
- Rules that must never break: Pending + 2nd Opinion count, final Rejected counts nowhere; dues and advance never netted; Jama, Baaki and Cumulative are "sirf jaankari, jod mein nahi"; supplier expense = challan/bill, supplier payment is not expense; lender expense = byaaj diya only.

- 2026-12-13 (b): T5 triage + 5 fixes (Approval Workflow check buttons/popup, site reactivate proof). Open: R-BUG-471, 466, 441, 465, 440 (CHANGELOG).

## Files
- History of every checkpoint (2026-11-19 → 2026-12-08): `/app/memory/PRD_CHECKPOINTS_2026-11_12.md`
- What was built, by date: `/app/memory/CHANGELOG.md`
- Backlog: `/app/memory/ROADMAP.md` and `/app/plan/plan.md`
- 2026-12-08 (later): speed pockets (report check, Checking indexes, Monday slow line), monthly-book night-job fix, /inventory/reports fix, Detailed Reports Excel/PDF. Preview only; last report iteration_444 (100%). Details: CHANGELOG.md, ROADMAP.md.

- 2026-12-08: Phase 1B done (bank visibility). Phase 1C (1C.1-1C.3) and 1D (1D.1-1D.4) implemented and self-verified; next 1E Tax Office. Aapke aane par: opening retention marked 'Already earned' counts as Due regardless of date; no Expected Gross box on new receipt form (unbilled gross = 0) — owner to confirm.
- 2026-12-09: Expected Gross box, Dashboard Retention Due card, Tax Office (/tax-office) and Tax Payment entry done in Preview. Open: tax payment counts as kharcha before Checking (owner plan said after Checking) — decide; tax period not yet shown in Checking/payment detail; GST monthly view (1E.5) and CA Tax Credit (1E.6) next.
- 2026-12-09 (b): Tax period visible, GST monthly ledger, CA Tax Credit (In Audit only), refund bank picker done in Preview. Open: tax payment kharcha before Checking (owner decide); Other Income bank list needs Bank Master view permission for non-owner makers.
- 2026-12-09 (c): Phase 1J, 1K, 1L, 1M, 1F, 1G (Inventory 2 decimals, calendar, multi-site) and 1H (Recent First on lists/ledgers/reports, per screen per device; balances/totals/exports unchanged) built in Preview with self-checks. Review iteration_5 (30 findings): fixed 4 — refund double save on 423 retry, Challans section tick no longer gives Deal/Subcontract rights (own tick only), opening b/f balances no longer show income/expense on Receipt Positions, ledger Excel/PDF keep original order with Recent First. Open (owner discuss): GST sheet/ledger handling of cancelled receipts across FY & CA share period, Tax Office tax_due visible to receipt-only staff, GST sheet export right, older (v1) receipts for RA GST/retention actions; rest smaller suggestions in /app/.emergent/testing/reports/iteration_5/run-report.json.
- 2026-12-10: Owner plan /app/plan/plan.md (CA Module), order GST -> Tally -> CA hisaab. GST G1-G4 and Tally T1-T6 done in Preview (settings + section switches, ledger milaan with Tally XML, register + numbered batches, sudhaar list with ulta + naya voucher, Day Book milaan, backup tick + preflight + Hinglish read-me). Review iteration_6: 4 fixed (batch scope for CA, correction scope, Created+Altered confirm, RA GST % re-applied on gross change). Next: CA hisaab A1-A5 (CA view only).
- 2026-12-09 (d): Scale plan Phase 1 (/app/plan/plan.md '10 lakh staff') done in Preview: safety net, whole-app audit, 200-company LOADTEST ladder (cleaned), 5 speed/fairness switches, refund retry + Tally batch all-or-nothing, CA H1/H2/A1/A2. Capacity: /app/memory/CAPACITY_2026-12.md. Open items: ROADMAP 'Open after Scale Phase 1'. Not live until the owner publishes.
- 2026-12-09 (e): 13-pocket pre-1-Jan plan (/app/plan/plan.md) pockets 1–13 built in Preview with self-checks (tests/loadtest/check_*.py). Review iteration_8: 4 fixed (167, 163, 165, 171); open: 156 Dashboard lock race, 147/161 old batch history state/details, 162 Salary TDS journal timing, 169 Milaan Tally total is 'all sections on', 168 site-restricted CA login on Milaan, 175 staged switches. Readiness: memory/JAN1_READINESS.md. Not live until the owner publishes.


## Status 2026-12-09
Phase 1 programme (plan/plan.md) pockets 1-6 built in Preview; see CHANGELOG 2026-12-09 for evidence and open review points (iteration_9). Production untouched; nothing published.

- 2026-12-10 plan (/app/plan/plan.md): save-after speed (PREWARM_V1 canary ST7301/WA2606, POSITIONS_FAST_V1) met targets in Preview; Salary TDS event rules, CA history labels, receipt part refunds / RA GST memory, Jama overdue polish done. Open: see ROADMAP "Next (iteration_10)".
- 2026-12-10 (b): Revised Phase 1 (owner approved in full) built in Preview: company-level Other Income (site 'Company (kisi site ka nahi)', source 'Staff ne salary lautayi', company profit only, Tally 'Other Income'), receipt GST memory from last saved receipt, TE-switch-off royalty refund, Badlein permission, per-deposit overdue list, CA-link overdue jama, speed bundle (runtime CEO switch, 1-in-10 idle quiet check, auto-enable 3 days/200/0 paise, auto-disable on any difference, cross-server save poll, figures-only shared store with startup latency log), R-147 history, 2 salary indexes. Review iteration_11: 4 fixed (222 checked Other Income cannot be deleted, 216 CA link overdue limited to its period, 217 quiet check never reads/fills kept copies, 226 new company's first entries wait in Checking). Open: see ROADMAP 'After iteration_11'. Not live until the owner publishes.
- 2026-12-10 (c): Client Portal re-checked after Phase 1 (ST7301 'TEST billpe Preview Client' on TEST P13 Photo Site, website https://billpe.com, 14 reports, key revoked for the owner to Create); billpe step-by-step docs/sitepe-client-portal-guide/PREVIEW_TO_LIVE.md (also 05-PREVIEW-TO-LIVE.md in the guide zip). Review iteration_12: fixed 232 (walkthrough in zip), 222 (once-checked Other Income never deletable), 231 (CA link overdue balances only up to the shared period end), 233 (new-way quiet check reuses kept copies, never fills them; old way fresh). Open: 240 Insights 'Numbers barabar' without a numeric check, 235 empty report list Run check passes, 226 older companies' first Checking visit.
- 2026-12-10 (d): Real Insights Check — the 4 Insights popups (supplier-wise, party-wise except suppliers, site-wise suppliers, site-wise parties) now have paise-exact numeric checks against the website endpoints (grand figures, all 4 tiles, every line exactly once across all pages, type rows, left-out types, cross-endpoint ties). Run check shows 'Numbers barabar (N milaan)' / 'alag' with the differing lines; a report without a numeric test says 'alag milaan nahi'. All 14 client reports now tested; passes on all 9 companies + the ST7301 test client; a 1-paisa change is caught. Review iteration_13 fixes: 241, 244 (custom '*supplier' types stay in the party report like the website), 251, 233 (new-way speed check reuses only the bundle's own copies). Open: 222 rejected-after-flag Other Income delete, 242 name the failing party in the check, 245-250 (see ROADMAP).


### Status 2026-12-10
Nine-pocket programme implemented in Preview (see CHANGELOG 2026-12-10). Open from review iteration_14: TDS edge cases 255/257/269, 197, 270, 271 + medium items.

### Status 2026-12-10 (b)
Dashboard fresh refresh, Net Profit drilldown match (all 9 companies), Salary TDS per-site/per-Journal sent rules done. Open: see CHANGELOG 2026-12-10 (b).

## Status 2026-12-11 — "धर्म" pipeline v4 Phase 1 (plan /app/plan/plan.md)
- Built: Home 35 (catalog.home/more), 13 registers (73 reports), Create for 7 types (Jaanch = website save undone; Save with Idempotency-Key),
  photos (website photo store, 10/entry), Checking (open/30s/confirm/reason/2nd opinion), phone write whitelist, "App se" history badge, Guide 4.0.0 (07-CREATE.md).
- Details and test data: /app/memory/DHARMA_V4_WORKLOG.md. Tests: backend/tests/owner_app_v4/*.py.
- Review iteration_16 (29 findings): fixed 303 (bill stages optional), 312 (bill TDS keeps audit), 290 (stock ledger per item+unit), 293 (wallet balance hidden in Jaanch without balance right).
  Open: 289/294/298 photo rights + race on 10 cap, 301/304/305/306 create-only users blocked by view-protected option lists, 299 Home Checking line -> new /checking flow,
  291/292 register checks row-level/filters, 295/300/307/308 checking detail depth/action flag/business date/open-on-detail, 296 office expense bill type, 309/310 register filters, 311 row links, 302 exports, 286 checking filters, 287/297 site GST default, 288 form persistence, 275/280 older dashboard.
- User publishes; nothing deployed by agent.



## Status 2026-12-11
- Phase 1 (13 pockets of /app/plan/plan.md) built and tested in Preview; guide 4.1.0; publish checklist /app/docs/RELEASE_CHECKLIST_JAN2027.md. Owner publishes. Open findings: ROADMAP.md 'Open after Phase 1 build'.
- 2026-12-11: Client Monthly Summary (Mahine ka saar) on the client portal: one page per month from Current Status, PNG + WhatsApp text share.

## Status 2026-12-12 — Phase 1 (plan 12 Dec) built in Preview
- A salary safety/recovery/joining date/picker rights; B phone review fixes + Owner "Jaanch: sirf checks" switch; C 13 phone Creates; D drafts contract; E Guide 4.2.0 (Light/Dark look, 10 mock-ups, zip, Jan checklist).
- Phase-end review iteration_19: 4 fixed (352, 350, 326, 311); open list in ROADMAP "Open after review iteration_19". Owner publishes; Phase 2/3 next. No cron run; night checks only after 2 Jan 2027.
- 2026-12-12 Phase 2 batch (Preview only, memory/PHASE2_DEC12_PROGRESS.md): CA Bank Book check with P2 bank/UPI; CEO shows a locked company's name only (figures, lists, audit log hidden); Security Deposit tick on Govt receipts -> own Tally ledger; review-19 fixes 354/347/356/360/291/318/320/349/357/358; staff delete history line; bank form + old KPI detail as full page on phones; index review (2 slow reads fixed); safety net 0 status changes / 0 leaks. Review iteration_20: fixed 365/364/368/366, rest listed in ROADMAP.


## 2026-12-12 Phase 2 salary pockets (Preview)
- Daily staff Haazri grid (/salary/haazri) -> Daily slips from attendance; Axis/SBI bank salary files (/salary/bank-file); free WhatsApp
  salary slips with private 30-day links (/salary/send); roadmap sweep; speed (brotli, instant pick lists). Review iteration_21: 4 money
  findings fixed, rest listed in PHASE2_DEC12_PROGRESS.md. Bank-portal acceptance and real WhatsApp delivery to be checked on Live.
- 2026-12-12 (later): Make again keeps slip adjustments; Haazri / Send month safety; haazri summary on slip PDF; Edit buttons on Payroll Run
  result, Salary home auto-slips card, Salary Register / Payment Status, Salary Slips auto filter; Checking window shows salary slip lines;
  maker-checker on slip edits. Open owner decisions: block paying unchecked slips (398), haazri marks in Checking (404).

## 2026-12-12 Guide Book 5.0 + App Phase 1 Masters pipeline (Preview) — website frozen for features
- Book: `docs/owner-app/guide-5/` (DHARM-GUIDE-5.0.pdf illustrated, GUIDE-5.0.md, pages/*.md, data/*.json, shots/ laptop+phone ST7301).
  Build: `cd backend/tools && python -m guide5.collect && python -m guide5.shots && python -m guide5.render` (reads only; shots use the preview URL).
- Every page 8 parts (Kahan hai, Mission, Intention, Screenshots, Definitions, Example ₹, Rules, Checklist) + filter parity table + levels.
- 55 pipeline report pages (35 Home lines in order) + 19 "pipeline pending" website reports (pocket 0b) + 17 masters + Phase 2–8 mission pages.
- 20-parameter scorecard (`data/scorecard.json`), honest today-values; below 95: report coverage (0b), speed (phone not built), store (last phase).
- Masters pipeline: `/api/owner-app/v1/masters*` (owner_app/masters.py), phone name in history (`phone/link device_name` → audit `via_phone`).
- Zip: guide_zip.missing5() refuses (503) if any page / part / screenshot is missing. GUIDE_VERSION 5.0.0.
- Tests: tests/owner_app_v4/check_g5_masters.py, check_g5_masters_phone.py, check_g5_guide.py. Old check_p2_guide_421.py / check_dec12_e.py pin 4.2.1 (superseded).
- Review iteration_23 (FAIL, 28+ findings): fixed R-BUG-408 (guide: Idempotency-Key on every master change), R-BUG-432 (guide: lock = 451 blank,
  not 401), R-BUG-435 (site ↔ party links scoped to a site-limited person's own sites in masters.py), R-BUG-431 (Make again no longer carries
  the Staff Master 'Others' option line; owner-typed named lines carry `by_hand`). Open: 417 (Real Stock item filter matches same-name items
  in the website route), 414 (client-company also open to non-owner Super Admin), 409/416/410 (stamp race / category-unit links / retry after
  lost response), 411/412/413/415/420-428 (master catalog details), 380/418/429/430 (guide samples/front shots/examples).

## 2026-12-13 Guide 5.0.1 — App Phase 0 complete (Preview)
- The 19 missing website report screens are in the pipeline: owner_app/r_family.py (catalog families read from the website's own catalogs,
  snapshot owner_app/website_catalogs.json via tools/export_report_catalogs.py: Expense 9, Inventory 10, Site Transfer 10, FD&BG 6, Roznamcha 5,
  Full 59, Salary 10, + Quick 26, WP 13) and owner_app/r_more.py (Payables, Receivables, Category Kharch, Owner Alerts, Audit Trail, Rate
  Intelligence, Material Rates / Low Stock / Stock Table, Wallet ledger, Staff ledger, Reports Hub, 7 Detailed tabs). 167 new reports, each
  with a Report check. Presentation = the website's own report config, run in Python through QuickJS (owner_app/webshape.py +
  website_views.js made by frontend/scripts/export-report-views.cjs; rerun it when a website report config changes).
- Real Stock Status + Party purchases (+ its documents): an Items filter shows only the exact picked item id; an old id-less line matches by
  name only when no other item has that name (routers/real_stock_status.py, routers/party_purchases.py, PartyPurchases.jsx passes item_ids).
- Guide 5.0.1: every page has an "App look" picture (guide-5/looks/<slug>.jpg, tools/guide5/look.py, design 4.2) besides the website
  laptop + phone shots; the download refuses (503) if any is missing. 100 pages (83 report/family pages + 17 masters), PDF 277 pages.
  Build: collect → shots → look → render. GUIDE_VERSION 5.0.1, docs/owner-app/13-CHANGES-5.0.1.md.
- Tests: check_g5_phase0.py, check_g5_exact_item.py, check_g5_guide.py (BAD 0). Scorecard: Report coverage 100; below 95 still Speed 80
  (phone app not built) and Store readiness 20 (last build phase).
- 2026-12 iteration 24 review: fixed R-BUG-440/441/444/456; open highs R-BUG-460, 447, 390, 450, 442 (see CHANGELOG).
- 2026-12-13 test-suite audit: memory/test_audit/TEST_SUITE_AUDIT.md (score 38/100; open P0: overall phone Check ok:false; fixes await Owner permission).
- 2026-12-14 T6 pockets (detail: memory/t6/PROGRESS.md, review iteration_26): Staff Advance detail in Checking popup (bank / wallet name,
  Factory Cash default via its payment); phone Check everything: only a 400 refusal is re-checked with a sample pick, a 502 stays a failure;
  Approval Workflow / Credit Analysis / Document Aging = "As on" date only; Real Stock Status keeps renamed items (with item id) on one card;
  views never make system masters - sign-up and the first ALLOWED save do (company_masters.on_save; exports / refused saves make nothing;
  payment-types list shows unsaved defaults to a company with none); legacy tests 182/184/188 rewritten (+ test_wp_s4_movement_unit.py);
  TDS Rs120 = 3 x Rs40 Opening-TDS deposits (by design, nothing changed).
- Open from iteration_26: R-BUG-469 decision (as-on vs From date), 477/483 (first-save master init outside save journal/lock),
  478 (Verify unlocks when detail fails), 479 (startup seeds roles), 465/440 (name-only rename lines), 441 (family row contents),
  475, 480 (phone To-date vs timestamps), 481, 482 (guide sample IDs).
- 2026-12-14 Phone Row Check (owner: "1st, phir har 3rd, last compulsory, total compulsory"): owner_app/rowcheck.py, used by every catalog-family
  report check (r_family checker). Lines 1, 4, 7 … + last compared box by box with the website's own rows (pages opened as needed); every footer
  total = website rows added / summary figure. ST7301 owner: 406 table checks, 41,480 lines, 1,218 totals, all OK; Check everything 26s -> 37s.
  Tamper proof memory/t6/proof_rowcheck.py (swap 1<->4 caught, footer +1 caught, line 2 skipped by design). Tests: tests/test_owner_rowcheck_unit.py.
- 2026-12-14 Correctness pocket (iteration_26 -> 27): R-BUG-480 Checking date filter = entry's own day (bill/challan/payment/_date/advance/expense/
  receipt/salary date, then created_at) on phone + website; R-BUG-478 Verify/Reject locked when a Checking detail fails or is loading;
  R-BUG-477/483 masters made inside the first allowed save (company lock + journal, undone with it; company_masters._MADE marks ready after commit);
  R-BUG-490 review clock / view / export POSTs make no masters; R-BUG-491/495 masters also made at sign-in (session_reply), so an older company's
  Kharch heads / Tax Offices / Tax Payment exist before any form; R-BUG-479 no start-up role seeding; R-BUG-475 sign-up = full default payment types.
  Open (iteration_27): 477 owner rule (an owner's own 'Payment' head is adopted as individual-only), row-check depth 484/486/487/488/492/497,
  466 (400 + empty picker), 485, 489, 493, 494, 496, 498, 499, 465.
- 2026-12-16 Phone first-50 pipeline (guide 5.1.0): owner_app/first50.py = FIRST_50 (Home 28 + 22) + DIKHAO forms (12 reports, 28 forms);
  /catalog, `more` and /check carry only these (levels included; `dikhao` nested in each entry); 137 built reports recorded as LATER in
  docs/owner-app/REPORTS-50.md (addresses still answer, not in catalog). Catalog ~800 KB -> ~205 KB; Check everything ST7301 owner 78 reports,
  23,006 lines, all OK, 21 s (was 37 s). New: 14-CHANGES-5.1.md, `nothing_to_check`. Tests: tests/test_owner_first50.py (3 passed).

## 2026-12 — First-50 phone pipeline + masters shown-not-saved (iteration_28 fixes)
- First 50 phone reports (owner_app/first50.py, guide 5.1.0, REPORTS-50.md); full registry kept; 137 top-level reports deferred (recorded in first50/REPORTS-50).
- Login no longer makes company masters (fixes R-BUG-477 at sign-in, R-BUG-504, and removes login-path R-BUG-483/474).
- R-BUG-491: Daily Kharch default heads shown (fixed ids, not saved) via kharch_defaults.py; the first save makes them.
- R-BUG-495: Tax Office type, its 2 offices (fixed ids) and Tax Payment type shown (not saved) via tax_defaults.py in party-types, parties and payment-types lists.
- Self-check: TE2520/NI0901 lists show them, DB counts unchanged; scratch tests 2 passed; first50 tests 3 passed.
- Open (iteration_28): R-BUG-466 all-clear on empty/forbidden picker, R-BUG-501 ZIP still packs 5.0 PDF, R-BUG-500/505/507 first-50 reach, 496/499 checking dates/counters, 506/508 background jobs, 502/503/509 guide extras, 465 rename history, 477 first-save adoption of same-name Payment head.

## 2026-12-16 — Phone 5.2: Naye 25 reports (Phase 1 of the 25-report plan)
- owner_app/first50.py: NAYE (7 groups: Important 8 + 17), NEW_25, PHONE = 75; 6 new दिखाओ forms; later = 106. Check everything stays FIRST_50 (by owner choice until background check).
- owner_app/naye.py: catalog `naye` = {name, story {place 2, Important}, groups [{key,name,reports [{report,name,form_of?}]}]}; story place 2 (owner: Insta-like stories, 1st or 2nd).
- registry.alone(): R-BUG-505 forms shown alone when parent closed; home.more now carries dikhao (R-BUG-507).
- Guide 5.2.0: 15-CHANGES-5.2.md, book DHARM-GUIDE-5.2.pdf + GUIDE-5.2.md (tools/guide5/phone.py front page); old 5.0 book moved to docs/owner-app-history/guide-5.0 (not in zip).
- Verified: catalog 75 tops / home 35 / more 23 / naye 25 (owner ST7301, WA2606); limited roles naye empty; one-time website match of 25+6 forms: 0 bad checks (rest nothing to compare); check_g5_guide BAD 0; tests 6 passed.
- Next: Phase 2 honest check (Mila/Fail/Band/Kuch nahi), Phase 3 background check (then add the 25 to Check everything).
- iteration_29 fixes: R-BUG-512 (virtual Tax Offices only on the last parties page, after paging), R-BUG-477/518 (first-save adoption keeps an owner-made Payment head's own settings), R-BUG-515 (samples/catalog.json + version.json regenerated at 5.2.0). R-BUG-513/514 checked: website itself is single-site / tax-summary ignores site_id (parity kept).
- Open from iteration_29: R-BUG-511 Excel/PDF for family reports (new 25 and first-50 family reports have files []), 510 per-report worked answers in book, 516 loan filter carry to Loans Register, 517 guide check pointer, 519 gzip at app server.

## 2026-12-16 — Backdate window (72 ghante) + Wallet naam/narration — Phase 1 built in Preview (plan /app/plan/plan.md)
- Server rule `backend/entry_window.py` in `command_handler`: non-owner entry day = today..3 days back (IST); Owner/Super Admin any day; edit refused only when the day moves out; phone saves covered. `GET /api/auth/entry-window`.
- Website: `<Input type="date" entry>` (ui/entry-date.jsx) on ~45 entry forms: min day, Aaj/Kal/Parson/3 din pehle chips, hint, calm note; old entry's own day kept in edits; window cached per sign-in.
- Wallet ledger: `payee` (wallet_payee.py, read-only; Daily Kharch paid_to + remarks) bold above narration (PayeeNarration.jsx).
- Exception list (non-entry dates left alone): /app/memory/t8/BACKDATE_WINDOW.md.
- iteration_30 (FAIL, 14 findings): fixed R-BUG-528 (edit guard matched created_at), R-BUG-521 (old edit blocked by min), R-BUG-522 (window cache across sign-ins), R-BUG-523 (Daily Kharch payee/remarks).
  Disputed: R-BUG-520 (plan explicitly lists challan/labour in the window). Open: R-BUG-527 phone Jaanch passes before Save refuses; R-BUG-530/531 backdated stock costing (pre-existing stock valuation model);
  R-BUG-524 no ledger Excel/PDF; R-BUG-525 midnight refresh of open form; R-BUG-526 cash-spent reports narration; R-BUG-529 PC/payment remarks; R-BUG-532 wallet spend link; R-BUG-533 transfer return dialog.
- Next: Phase 1 remaining open points above, then Phase 2 (late-entry Checking tag, phone forms/wallet, guide 5.3).

## 2026-12-16 — Phase 2 (plan /app/plan/plan.md): late tag, phone date box / wallet / Checking, guide 5.3 (Preview)
- Checking: `late_entry.py` mark_late in /api/checking/pending (late_days, written_at; not salary slips / openings / FD-BG start / rate events / Drive);
  website LateTag (CheckingPage list + popup); phone card `late`.
- Phone: `entry_days.py` with_days -> Create form entry-day box `days` {today, earliest, chips, hint, outside}; Jaanch refuses an old day (refused);
  wallet-ledger column `name` with `above: narration`, narration = source remarks; rejected lines noted.
- Leftovers fixed: TransferMovementDialog default today + entry box; receive route in window; bodyless receive / Complete both sites checked (checked_day);
  midnight refresh (ui/entry-window.js); PC / payment remarks (wallet_payee.py); cash-spent Purpose = remarks; Wallet ledger Excel/PDF (ledgerExport.js, rejected lines no amount).
- Guide 5.3.0: docs/owner-app/16-CHANGES-5.3.md, tools/guide5/dates.py page, book guide-5/DHARM-GUIDE-5.3.pdf; 5.2 book -> docs/owner-app-history/guide-5.2. check_g5_guide.py all PASS.
- iteration_31 (FAIL, 14): fixed 534, 537, 543, 535. Open: 541 (phone screens are built by the App Agent from guide 5.3 — by design), 536 phone report-check of a date-filtered
  wallet ledger compares unfiltered, 538 individual spend w/o remarks shows generated label, 539 renamed party shows new name, 540 edit of old spend: calendar allows days between old day and window,
  510 per-report worked answers for Naye 25, 525 up-to-60s midnight lag, 542 Devanagari in PDF export, 544 P2 / loan drawdown remarks, 545 late-only filter.

## 2026-12-17 — Guide 5.4: reports batch (W-27…W-32) + Play Store account batch (Preview)
- W-28: Naye 25 + every दिखाओ form carry `files` (Excel/PDF, all pages); files now also carry notes, facts and entity cards (owner_app/file_blocks.py).
- W-30: background jobs `/api/owner-app/v1/jobs/check|files/{id}/{fmt}`, `GET /jobs/{id}`, `/jobs/{id}/file` (owner_app/jobs.py, routers/owner_app_jobs.py); check now covers 75 + forms.
- W-29: catalog `empty` {text, fix} when the role has no report right (no extra rights given). W-27: report `either` (Party Transactions). W-31: Checker's Salary register = website parity (payments table needs Detailed Reports right; note shown).
- W-32: Active Loans ↔ 'Total Principal' tile (phone + website modal); Total Supplier Bills ↔ 'Bill Value ka hissa' (Bills + bina-bill challan; opening due only in report); Cumulative KPI site-wise 'Company level' row.
- Account (account_close.py, routers/account.py, Settings → Account, public /delete-account): sign out = all sessions (pin_version bump; website Logout too; alive heartbeat 401s revoked sessions); staff close = Owner approval (status closed, PIN cleared, phones unlinked, cannot be re-approved); Owner close = company closes 30 days later (closes_at on company lock row, enforced lazily, no cron); /version has company {name, code, closes_at}.
- Tests: tests/test_account_close.py (scratch Mongo, 3 pass). iteration_32 review: fixed 537 (wallet Rejected line no amount), 562+566 (export notes / subcontract cards), 560 (closed stays closed), 569 (alive checks session). Open from review: CA portal + phone open not refusing a closed company at day 30 (570/552; every later request is refused), job restart/latest lookup (548/555), sign-out network failure (547).


### 2026-12 iteration_33 follow-up
- Fixed: phone PDF export (574), CEO sign-out everywhere on /ceo/* and /alive (554, 577), hidden-balance wallet check (585).
- Open (review 33): closure/approval races on interruption (558, 559, 575, 587, 560); old stored export files after a right or site is removed (567, 584); sign-out client edge cases (576, 578, 588); job race/index items (573, 548, 579, 580, 581); guide extras (582, 583, 510, 586).


### 2026-12-18 Phase 1 done (plan /app/plan/plan.md)
- Kept file reach check (rights, role, sites, wallets); Hindi in phone PDFs; guide Sample answers page; account-closing one-winner safety. Version stays 5.4.1 (changes note 5.4.2).
- Review 34 fixed: 600, 590, 593, 589. Open: company-closing recovery edges (559, 575, 591, 595), 594, 597, 592, 599, 596, samples completeness (510, 598, 586).
- Next: Phase 2 (sign-out client edges 576/578/588, job races 573/548/579/580/581, website PDFs Hindi, Android settings guide version 583), then Phase 3 old accounting issues.
- 2026-12-18 Fuller Samples done: guide Sample answers page shows every tile and every table Total for the 25 new reports (598 closed).

### 2026-12-18 Phase 2 + Phase 3 done
- Company closing self-repair (company_closing.py), atomic job slot + 409 for a second running file, sign-out timeout/warnings, guide version on Android page, Hindi in every server PDF (pdf_hindi.py), Checking late filter + filtered counts + entry day, midnight-exact Aaj, old-entry date keeps own day, P2/loan wallet remarks.
- Review 35 fixed: 601, 602, 586, 510. Open: 595/605 closing interleavings, 594, 592, 603, 604, 606, 607; by decision 597, 582 (waits for mobile entry forms), browser jsPDF Hindi.

## 5.5.0 (2026-12): phone has 105 main reports (75 + Aur kaam ki reports 30), guide DHARM-GUIDE-5.5. Details + open points: CHANGELOG.md last section.
## 5.5.1 (2026-12-18): W-44 Category Kharch links, W-47 form names, form_of, honest Full Reports boxes, wallet rule in Category Kharch. Details: CHANGELOG.md last section.
## 5.6.0 (2026-12-18): Kai Site Filter (website + phone, 59 Full Reports), reverse entry opens itself (`original`), Report Pin (`/pins`, 8 per person), Checking 603/604/606/607, closure / job-reach / index safety. Details: CHANGELOG.md last section.
- 2026-12-18: Public privacy policy page /privacy for the Play Store listing (contact Abhishek@billpe.com).

## 2026-12-20 App Agent final list (website-final.md) — website ka jawab (version stays 5.6.0)
- Reply: docs/owner-app/20-JAWAB-5.6.md (in guide zip). No business entry changed.
- Phone: `as_of` on every report answer; hero marks (owner_app/marks.py + marks.json, 194 marks / 111 reports) and 60 opens (only with right; days only ISO; site kept or open dropped).
- NC fixes: Loans/FD 'Opening added' column; expense tiles + Staff advance / Site transfer / PC (= Total cost); salary arrears counted once per line (NC-18); 'Advance (Individuals not in Salary)' tile; new staff links an Individual only on same name + phone (NC-19, old links untouched); labels for NC-5/6/7/12/16/22/23, P-16; P-23 counts; P-25 margin null at 0 revenue (cache v3).
- Checks: 232/240 phone report checks ok (8 need a selector). Testing iteration_40: fixed 647, 637, 638, 636. Open: 643 (old supplier-advance rule tile), 639/640 outside-Salary advance edge cases, 641 cached as_of, 642 Cash Day Book site-titled table hero, 644 index, 645 no company net-profit tile, 646 pins, 635 retry after 423, 602.
- 2026-12-20 (Owner): Supplier advance = its own tab on Expense Summary (website + phone): tile 'Supplier advance (total me nahi)' + table of payments (ST7301 ₹1,90,453 = Total Party Dues supplier advance). Old switch KHARCHA_SUPPLIER_ADVANCE_INFO_V27 / advance_in_total removed everywhere (reports_simple, dashboard_widgets, site_trace, status/insights drilldowns, rule_v26, r_status, universal book); before/after snapshot of 8 money endpoints × 2 companies: 0 existing figures changed. Self-tested (no testing agent run).
- 2026-12-20: Supplier advance ageing: `age_days` per line (IST today − payment date; kharcha_live.expense_rows), website column 'Din se pending' red over 30 days (oldest first), tile 'Supplier advance 30+ din purana' (summary.supplier_advance_old, hidden at 0). ST7301: 23 lines, all 22 days → tile hidden. Self-tested (API + phone check ok).

## 2026-12-20 — Liquid Glass redesign (plan /app/plan/plan.md), all 5 phases
- Night (default) / Day look, per device (Settings > Account > Look; key sp-look). Aurora background, glass sidebar + mobile bar,
  sliding droplet (sidebar, Home range chips), light frosted popups, liquid orbs, semantic money colours.
- Login redesigned (single responsive layout); Home, Company Insights, Company Status (frosted crystal cards, aurora Grand Total),
  Books (Dues, Universal, Cash Day, Audit, Bank) on the aurora. Data pages unchanged on a bright sheet. Print unchanged.
- No accounting / API / permission / words changes. Details + gotchas: /app/memory/LIQUID_GLASS_PROGRESS.md.
- Testing iteration_41 fixes: look module moved out of git-ignored lib/ (services/look.js); site-limited viewers' supplier
  advance now uses only their sites (R-BUG-652); 30-day advances count in "30+" (R-BUG-649).
- Open: R-BUG-651 (advance ageing ignores bill allocations of payments), R-BUG-655 (phone all-history drill to Daily Kharch
  starts at FY), Home "All time" = 3650 days and period not kept on reload (pre-existing), salary staff lookup index.

## 2026-12-20 (later) — App follow-up
- Book tabs droplet: Audit views + Audit in/out tabs + Dues Book Dikhana/Kram pills (navy gel lens, `.lg-gel-drop`).
- R-BUG-655: marks.opener sends date_from 1900-01-01 when the source period is all history (non-ISO "from").
- NC-24: audit-book "Bank Book check" opens full.financial.bank-reconciliation; opener never links a target whose
  required filter it cannot fill. P-57: general_blocks order note → tiles → tables. P-56 left (website Universal Book uses tones).
- Reply for App: docs/owner-app/21-JAWAB-5.6.md.
- Owner decision 2026-12-20: Home "All time" = last 10 years (3650 days) is CORRECT as designed — do not change.
  Still open from Home: chosen period not kept on reload.

## 2026-12-20 (night) — owner list: period, pins, old tests
- Home period chip remembered per device (components/home/homeRange.js, key sp-home-range; Reset = 1Y). "All" = 10 years (owner OK).
- R-BUG-646 pins: hidden (right-gone) pins kept only while all fit in 8 (owner_app/pins.py); test tests/test_owner_pins_room.py.
- Old failing tests explained + fixed in the test tools (product unchanged):
  money_sources: salary payout + reversal of a final Rejected slip count nowhere (3 ST7301 TEST staff pairs) -> skipped;
  checking_edits: RA bill GST fields are information (receipt_service.GST_INFO), not content;
  s9 subcontract: subcontract.cards is a दिखाओ of subcontract.report, not a catalog row.
  test_lean_money_checking_iter420.py 6/6, test_owner_app_s9_subcontract.py 4/4, pins tests 2/2.
- iteration_42 fixes: R-BUG-652 (expense reports had no report_context -> kharcha_live.VIEWER ContextVar set in
  expense_sources), R-BUG-646 (stored() reads at most 8, old 9th never hides), R-BUG-657 (PUT pins [] clears hidden too),
  R-BUG-658 (drawer period chips end today, homeRange.rangeDates). Owner ST7301 advance table still 23 rows, total 9898410.27.
- Open: R-BUG-651 (advance ageing vs bill allocations), R-BUG-660 (phone subcontract card order vs website),
  R-BUG-659 (old KPI values flash while a new period loads), R-BUG-633 (two phones saving pins at once).
- Note: scratch pin tests must run one file at a time (shared event loop).

## 2026-12-20 — Login: one screen + 2×2 tiles (owner: "normal login page, 2×2 tab look")
- Login fits one screen on desktop and phone (checked 1440×860, 1366×680, 390×844, 375×667: no scroll).
- Below the form: 2×2 glass tiles Create Company / Join Team / Privacy Policy / Delete account (same test ids:
  login-create-company, login-join-team, login-privacy-link, login-delete-account-link). Trust row and "New to SitePe" removed.
- Preview demo IDs: desktop in the left column (instead of features); phone behind a "Demo IDs" pill (demo-login-toggle).
- Removed unused CreateCompanyCard.jsx/.css and LegalLinks.jsx (only the login used them).

## 2026-12-20 — Brand logo, sign-in cleanup, Home links, readable toasts
- SitePe logo (public asset) on login, signup, CEO shell, loading screen (components/BrandLogo.jsx).
- Login: only Create Company + Join Team tiles (bigger); privacy/delete pages still live at their own links. No visible "dharm app" text left on website pages.
- Sidebar shows company logo (Owner/Super Admin uploads via "Logo" pill); Top parties open party ledger with same dates + sites; Recent activity opens the exact challan/bill/payment; toasts readable in Night and Day.
- Details + open findings: CHANGELOG.md (2026-12-20 company logo entry). Needs publish to reach production.

## 2026-12-20 (night) — Home glass look + see-through logos
- SitePe logo = see-through ruby/water wordmark on a glass plate with a few droplets (login, signup desktop+phone, loader, CEO). Company logo plate in sidebar: see-through logos float (glow in own colours), poster logos melt in with feathered edges.
- Home: sliding glass lens for period chips (spring + stretch) and Night/Day switch (also Insights), soft glass cards/panels, gel CTA, light droplets on KPI rims, silk art and logos.
- KKT see-through logo: /brand/kkt-logo-glass.png (installed on ST7301 preview; owner uploads it in production via Logo pill).
- Testing iteration_44: fixed R-BUG-666 (old logo read could win), R-BUG-668 (chip lit for a custom To date), R-BUG-669 (phone signup emoji -> logo). Open: R-BUG-667 (top-party link during site reload, short race), R-BUG-664 (needs upload), R-BUG-654 intended (All time = 10 years).

## 2026-12-21 — Lists: payment search, check on the list, back to the list, wallet/kharch photos, bill party filter
- Payments list: search box (payment no / UTR / party / remarks / exact amount); Type menu uses the company's own payment types + Wallet Spend; several types really filter (backend comma lists, backend/list_filters.py).
- Bills list: several types filter together; Party menu shows only the chosen types' parties (masters smart party_type comma list); changing Type clears the Party.
- Payments/Bills/Challans/Daily Kharch lists + entry pages: red "Check" button opens the Checking window right there (components/checking/CheckHere.jsx, maker-checker kept); phone cards show it too.
- Entry page Back (and Daily Kharch edit Save/Cancel) goes back to where you came from; lists remember filters, search AND page on Back (hooks/useListState.js, sessionStorage sp-list:*).
- Wallet Spend (Individual + Category) and Daily Kharch: compact "Photos & documents" strip near the top; edit dialogs show/add the entry's photos. Payment checking window also shows a wallet-spend payment's receipts (components/checking/PopupPhotos.jsx).
- Testing iteration_45: fixed R-BUG-670 (page not remembered), 673 (party kept after type change), 674 (wallet receipts missing in payment check), 681 (Daily Kharch edit Back returned to form). Open for discussion: 671 (fast typing overlapping results), 672 (unmapped type -> all parties), 686 (?query lists don't restore), 677/678/680/682/683 and smaller items.

## 2026-12-21 (night) — Check Next Entry + Daily Kharch search
- After a Pass / Reject / 2nd Opinion from a list (Payments, Bills, Challans, Daily Kharch), a toast offers the next entry waiting for this checker on that page; "Agli check karo" (check-next-btn) opens its Checking window right there (components/checking/checkQueue.jsx; CheckHere rows prop).
- Daily Kharch list search (filter-search): Kharch No, naam, category, wallet, remarks or exact amount (backend/text_search.py kharch_search; GET /api/expenses?search=). Payments search moved onto the same helper, results proven identical (memory/parity/list_search_before|after.json).
- Testing iteration_46 fixed: R-BUG-697 (phone Challans Check now on the card), 695 + 691 (no Check / Next on your own 2nd Opinion), 694 (message now says "Is page par"). Open: 699 (Next tapped while a slow list is still loading can miss), 700 (another checker may have checked the offered entry meanwhile; server refuses), 696/698/701/678/682.

## 2026-12-21 (late) — App agent asks NC-25, NC-26
- NC-25: owner-app period text for an "All recorded history" open (date_from 1900-01-01 or earlier) now reads "Shuru se – <to>" (owner_app/kit.py period_words; kind/from/to unchanged). Checked: bank-book 1900 -> 'Shuru se – 21 Dec 2026'.
- NC-26: Monthly Lender Statements tiles "Principal repaid" and "Interest paid" now show minus like the loan lines (website LenderKpiStrip + owner_app r_ledgers tiles), matching the page note "Minus = paid off". PDF/Excel files unchanged. WA2606 Nov 2026: tile −8,960, lines −1,000 / −100.

## 2026-12-22 — KKT office WhatsApp list (9 points)
- Checking popup photo viewer buttons dead: Radix modal sets body pointer-events:none; DocumentLightbox now pointer-events:auto + data-keep-dialog (closeGuard keeps the popup open while a photo is open).
- Browser tab title per page: hooks/usePageTitle.js ("Parties · SitePe").
- Challan edit: Site can be changed (only active sites listed; backend challan_view.edited_site blocks moving to an inactive site; line stages cleared to null).
- Site-transfer dispatch challans: list/detail show Company Challan No = transfer no and Party = "Sender → Receiver" (challan_view.name_transfers, display only).
- Site transfer detail: Rate per line (book rate + "Aapka rate X · stock ka average rate laga"); form shows the source stock average rate dispatch will use. Valuation unchanged (carrying cost, by design: ST00013 typed 290, book 286.51).
- Bill form: "Site Challan No" block (challan_refs) moved into Bill Details where Supplier invoice no was; Supplier invoice no (GST/Tally) kept after it.
- Wallet-to-wallet transfer photos: Cash Transfer page + ledger Transfer modal (components/wallet/TransferPhotos.jsx); saved on both legs (roznamcha_entries, entry_ids from POST/GET transfer).
- Bills party filter: production RCA (deployer, read-only) — EG5524 data correct; the 6 names in the screenshot are party_type=supplier; filter request carries party_type. No code change.
- Testing iteration_47: fixed R-BUG-705, 711, 708. Open: 704 (wallet grant not checked on wallet photos), 702 (ledger rows don't show photos), 703, 706, 707, 709, 710, 712.

## 2026-12-22 (eve) — Ledger photo icon, wallet photo wall, Check Next across pages
- Wallet ledger: every line carries photos {module,id,count} (backend/wallet_photos.py; own photos for transfers/adjustments, else wallet spend / Daily Kharch / payment receipts; count 0 where the viewer lacks that module's view right); camera+count button opens a photo dialog (components/wallet/LedgerPhotos.jsx).
- Wallet photo wall (backend/documents/reach.py wallet_gate, in load_entity for every /api/documents route): roznamcha_entries + roznamcha_expenses photos only for Owner/Super Admin, people given the wallet, or the maker (not in Factory Cash); checkers (workflow.checking.view) may view only; others 404. Add/Remove buttons follow the same wall (wallet_allows). Probe: backend/tests/wallet_photo_gate_probe.py.
- Check Next: when a page has no more waiting entries and a next page exists, toast "Is page par sab check ho gayi" + "Agla page kholo" (check-next-page-btn) opens the next page and its first waiting entry (checkAsk.js first/not wish; CheckHere `more` prop).
- Ledger Transfer modal closes before photos upload (no double transfer).
- Testing iteration_48 fixed: R-BUG-713, 715, 716, 717. Open: 724 (GET /api/roznamcha/expenses lists all wallets' spends to roznamcha viewers), 714/718/725/726 (next-page timing with Unchecked filter / slow loads), 719 (count refresh after adding in dialog), 722, 711, 700, 699.

# Phase 2 (plan.md, 12 Dec) — pocket log

Rules: small pockets, each tested alone + phone/laptop; ST7301/WA2606 writes only; no cron; no publish.

## Done
- Guide 4.2 live samples for all 13 Creates (tests/owner_app_v4/guide_v42.py; check_dec12_e.py BAD 0).
- Salary 355 (Make again recovery dated today when the old one was returned) — check_dec12_a3.py.
- Salary 353 (cancelled slip: unsent TDS journal gone, sent journal + opposite kept) — focused test passing.
- Owner rule: bill Individual TDS deposit — no future date; cancel with reason (counts nowhere, leaves Checking/Tally; if already in a Tally file the CA Sudhaar list shows it). check_p2_tds_deposit.py BAD 0. UI RemittanceCancel.jsx.
- Owner rule: CA Master Book Bank Book check line with P2 bank / UPI money (ca_book/reports.py Desk.p2_bank + bank_facts). check_p2_bank_tie.py BAD 0 (ST7301 P2 bank 88,950).
- Owner rule: CEO panel, locked company = name only (routers/ceo.py hidden()/closed; overview/alerts drop its figures; kpis/lists/activity empty + figures_hidden; export 403). UI CeoCompaniesPage NameOnlyCard, CeoCompanyPage notice. check_p2_ceo_lock.py BAD 0 (lock simulated in-process), phone+laptop browser checked.

- Review 19 fixed (each its own test, tests/owner_app_v4/): 354 phone same-key retry after a rename = same entry (create.replay; app_values on the
  command; check_review19_354.py + check_save.py), 347 Checking-only photos only after his own review open (photos.sees_all opened_by;
  check_review19_347.py), 356 salary-slip Checking lines + 360 Trip/Kiraya/Labour/Site-transfer read-only boxes+lines (checking.PAGE_FACTS /
  lines_of; check_review19_356.py), 291 apart-read row check: ref/date/party/site/amount (regkit.IDENTITY/core_pairs; check_review19_291.py;
  peek over every company: 0 differences), 318 deeper: each different child up to 3 + opens-only never OK (check.py), 349 staff bank add failure
  keeps form open (+ phone dialog overflow fixed, browser phone+laptop), 357 every missing-joining name (toggle), 358 salary_slips designation /
  staff_name indexes, 320 failed erase written down (erase_pending) and retried at the next upload (check_review19_320.py).
- Regression: check_registers.py 26/26 OK; every report check ST7301 + WA2606 48/48 OK; check_review19.py BAD 0.
- Roadmap R-BUG-071 (refund saved twice after reload): already fixed by saveIntent (sessionStorage key from the exact values) — verified with
  check_p2_refund_key.py (same key twice = one entry; other values = 409).

## Verified, no change needed
- Rejected P2 cancel entry Edit & resend: already done 2026-12-06 (PHASE2_REJECTED.md 2.6d, tests iter386/386b).
- Rejected kist bill counts nowhere: already done (PHASE2_REJECTED.md).
- BG / FD minimum FD %: no block exists anywhere and no % was chosen (owner 2026-12-04 "none") -> nothing to warn.
- Tax payment counts while pending: Tax Office has no checked-only filter (current = rule).
- 348 (auto recovery for a past month capped by today's pending): kept — capping by what is still owed today never recovers money already
  returned in cash after the month end (safer than the month-end balance).
- 310 (payout under payment-day designation): kept — owner plan 12 Dec B says designation = the payslip's (payroll time).
- Receipt GST memory (R-BUG-131/203/211/225/254): already fixed in code (last SAVED receipt; site change clears).
- P2 fully in Checking: P2 deals + collections are Checking types (checking_types.TYPES).
- R-BUG-127 (batch paging), 144 (entries retry), 147 (moved >1y): already fixed in code.

## Learnings
- NEVER replace "from X to end of file" in a patch script: it deleted create.doc/line and broke backend imports for a few minutes (fixed by
  appending them back; diff vs HEAD verified).

## Known blockers
- Old check_salary_tds_rules.py hits 423 on locked fixtures (not a pass). Do not retry past 3.

## Done (12 Dec, later)
- R-BUG-150 Security Deposit ledger: govt receipt tick 'Yeh Security Deposit hai' (retention_kind 'security', only when retention > 0; null =
  old way, so GST-only edits of old receipts stay small) -> CA Tally ledger 'Security Deposit with Department' (Current Assets) for the receipt,
  its reversal and its later collection (source_id); unticked keeps 'Security Deposit / Retention with Department'. Receipt detail card title
  says Security Deposit; phone Checking fact 'Roka hua paisa'. check_p2_security_ledger.py BAD 0 (4 TEST ₹100 receipts in ST7301), browser
  phone + laptop.
- Roadmap sweep closed with code proof: 149, 157/124, 114/123/155, 146 (reversal vouchers: 0 without number), 127, 144, 147/161, 162, 164,
  156/176, 131/203/211/185/225, 071 (ROADMAP.md lines struck through).
- Audit: staff delete writes a Global History line (before_data name etc.; check_p2_staff_delete_history.py BAD 0; slip staff still 409).
- Audit: bank form on phone = one column, dialog scrolls (inputs 279 px each at 360 px; laptop 2 columns).
- Audit: old KPI detail popup (Company Insights, e.g. #62) opens as a full page with ‹ Back + the 'insights' style switch; browser Back
  closes it; header wraps on phone (no overflow at 360 px).
- Index review: opening_balances (company_id, entity_id, site_id) -> site person's party list 115 -> 77 ms (opening lookups 38 200 docs -> 0);
  site_inactive_facts skips the made-file collections universal_book_parts / dues_book_file_parts (never carry a site id; precheck 1 099 ->
  56 ms; every site-inactive answer SAME fingerprint). Slow log otherwise only analytics (employee activity) and the isolation sweep's
  cross-company asks. Index MB > data MB on roznamcha_entries / pc_entries is test-churn bloat (no definition issue).
- Deep read-only API audit: safety_net capture p2_1212 (ST7301 1493 + WA2606 633 GETs) vs salary_p7: status changed 0, leaks 0 (money
  changes = test rows since); isolation p2_1212 both ways leaks 0.

## Review iteration_20 (12 Dec, 14 findings)
- Fixed: 365 (Trip / Kiraya service lines now in the checker window, website + phone: checking_types.register_lines), 364 (CEO audit-log
  routes give nothing for a locked company), 368 (CEO total expense drops only locked companies; disabled / archived stay like bills),
  366 (Create Jaanch samples written whole: guide_v42.whole; other-income preview 7 objects).
- Open: 291/318 (register check: type / Checking / bank / slip fields; zero = zero and first-row sampling), 354 (fingerprint written after
  commit — interruption window), 347 (opened_by marker has no expiry), 361/362/369 (guide: Jaanch examples for the 7 older forms, zip
  completeness check, blob error text), 320 (erase retried only on next upload), 363 (owner sees no earlier transport charge in Trip warning),
  367 (index for erase_pending lookup).

## Plan 12 Dec (plan.md rewritten): Phase 1 pockets
- Pocket 1 A1-A3 DONE: Report check type / Checking / bank / slip month + apart_state (book registers); `nothing_to_compare` (report + whole);
  last page compared (far_page); deeper rows first/middle/last (SPREAD 6). check_p2_report_deep.py BAD 0, check_review19_291 updated BAD 0,
  check_registers.py OK (WA2606 empties now nothing_to_compare). A2: last_opened_at stamped by the review open (transactions.py), photos.sees_all
  30-min window (check_p2_photo_window.py BAD 0). A3: X-App-Values header -> business_commands insert carries app_values (trusted only with the
  inner mark; check_p2_retry_same_step.py BAD 0; 354 + check_save regress OK).
- Pocket 2 A4-A7 DONE: erase_refused_night() in the 2:30 photo night (cron_jobs photo_night, after archive; locked companies wait; never run by
  hand) + index docs_erase_pending (partial); check_p2_refused_night.py BAD 0 (in-process, ST7301 only). A5 Trip warning Rs for owner /
  challan viewers (check_p2_trip_owner_fare.py BAD 0). A6 guide 4.2.1: 7 Jaanch samples (guide_v421.py; bill with the direct-bill switch on for
  one call, then off; switch-off refusal sample), nothing-to-compare sample, 11-CHANGES-4.2.1.md, 01-PIPELINE §6/§13 notes, CHANGELOG/README,
  zip completeness check (503 + names), AndroidAppPage reads the blob error + Try again box (phone/laptop browser OK). check_p2_guide_421.py and
  check_dec12_e.py BAD 0.

- Pocket 3 DONE: Haazri grid. salary_haazri.py (grid/mark/history/for_slip/split_missing/mark_changed), routers/salary_haazri.py
  (GET /api/salary-v2/haazri?month, PUT /{staff}/{month}/{day} {mark P/A/H/""}, GET .../history; view = finance.salary.view, mark =
  finance.salary.create; router included BEFORE salary_v2 in server.py). Collection salary_haazri (unique company+staff+month, marks{day:mark});
  each change = audit_logs entity salary_haazri. No future day, Daily staff only, closed when the month's live slip has paid_amount > 0.
  Page /salary/haazri (SalaryHaazriPage.jsx + components/salary/HaazriParts.jsx): sticky name + Pay columns (mobile.css makes every table
  display:block on phone -> the grid table uses !table !overflow-visible), tap cycles P->A->H->clear. check_p2_haazri.py BAD 0.
- Pocket 4 DONE: Daily slips from haazri. make_slip: Daily = for_slip() (None -> 409 "haazri missing"), slip.haazri {p,a,h,days}, Basic working
  "Haazri 3 P + 1 Aadha = 3.5 din x Rs". Payroll Run skips no-haazri Daily (haazri_missing list), Missing slips (auto/missing no_haazri,
  auto/make no_haazri) the same; night run uses make_missing so the same. Read-time haazri_changed (list/get slip) + POST
  /api/salary-v2/slips/{id}/haazri-again (cancel "Haazri badli" + make again, finance.salary.edit). Edit slip refuses typed days on a haazri
  slip (rate still editable). Banner line + link /salary/haazri?month=. check_p2_haazri_slips.py BAD 0; check_salary_p2.py daily part updated to
  the haazri rule BAD 0; check_dec12_a3 BAD 0. Browser phone/laptop OK.
- Tools: /root/policy_keys.js (exact control-policy keys of a file), /root/policy_apply.py (adds manifest entries by owner~code rules).

- Pockets 5-7 DONE: Bank salary file. salary_bank_files.py (candidates / make_file / held / assert_free / mark_waiting / bank_paid /
  bank_failed / cancel_file / visible for site-limited users), salary_bank_layouts.py (Axis .xls via xlwt: Payment Mode I/N/R, Debit acct,
  Beneficiary acct, Name, IFSC, Amount(number 0.00), Value Date, Narration, Employee Reference + Summary sheet; SBI pipe .txt: part "sbi"
  acct|amount|name|narration|ref, part "neft" NEFT/RTGS|ifsc|debit|acct|INR|amount|narration|name|ref). STANDARD presets: match the bank's
  own sample in the Live step. routers/salary_bank_files.py /api/salary-v2/bank-files (slips, POST, list, {id}/download?part, paid,
  failed, cancel). Collection salary_bank_files (rows[] with full payee copy; screens mask ••last4). Waiting slip: no 2nd file, no hand
  payment (create_salary_payment assert_free), no Edit/Cancel (save_slip, cancel_slip). bank_paid frees rows then calls
  create_salary_payment per row inside the same command (refusal => whole save undone, tested). Page /salary/bank-file
  (SalaryBankFilePage + BankFileMake/BankFileList/BankFileParts). Slip list shows "Bank file X me — wait" (bank_file_wait).
  xlwt==1.3.0 added to requirements (xlrd only for tests, not in requirements). check_p2_bank_files.py BAD 0.
- Pocket 8 DONE: WhatsApp slips. salary_slip_send.py + routers/salary_slip_send.py: GET /api/salary-v2/slip-send?month, POST
  /{slip}/link (create right), PUBLIC GET /api/salary-slip-link/{token} (sha256 hash stored, 30 days, 60 opens, revoked by a new link,
  stops on cancel/rejected/Emergency Lock; opens counter on raw_db like client pack). Page /salary/send (wa.me with the text + link;
  window.open before the call). check_p2_slip_send.py BAD 0.

- Regression after pockets 6-8 (all ST7301 only, no cron): haazri, haazri_slips, bank_files, slip_send, salary_p1..p4, dec12_*
  BAD 0 (check_salary_p3 'auto slips unchecked' now looks only at slips made in that run; older run slips get checked/cancelled).
- Pocket 9 DONE: roadmap sweep, see ROADMAP.md top section (closed with code proof; 279/282 KPI drill stale/failed answer fixed).
- Pocket 10 DONE: speed. static_server.mjs brotli + pack-once (main 146->122 KB), entry files packed at start; SmartSelectors
  usePickList (instant reopen 279 -> 31 ms, older answers dropped, cache keyed by sign-in, cleared on Quick Add). Slow-4G preview:
  login 2.05-2.11 s cold; Home 2.6 s repeat / 3.2 s cold (preview no-store; re-check on Live with immutable cache).

- Pocket 11: independent review /app/.emergent/testing/reports/iteration_21/run-report.json (23 findings). FIXED (4, check_p2_review21.py BAD 0,
  bank_files / haazri / haazri_slips / salary_p2 BAD 0): 371 changed-haazri slip cannot be paid by hand or bank file (salary_haazri.assert_same,
  bank _reason) and haazri waits while its slip is in an open bank file; 374 bank-file settlement records the file's payee copy (FILE_PAYEE
  contextvar -> snapshot kept); 383 download = only waiting rows, settled/cancelled file -> 409, buttons hidden; 376 new salary pages + WhatsApp
  link use services/backendUrl BACKEND_URL (runtime host).
- OPEN from iteration_21 (next pockets, money first): 386 Make again drops bonus/adjustments; 378/379 month-switch races on Haazri / Send pages;
  373 partly paid slips offered to bank file; 382 'Bheja' marked before WhatsApp actually sent; 387 change detector counts only P/H;
  375 Bank Master View needed for company account picker; 348 past-month advance recovery uses today's balance; 370/372 Checking-photo
  30-min window edge cases; 388 interrupted phone save same-key retry 409; 389 site-restricted Trip warning; 291/318 report-check coverage;
  377 FD/BG drill failed line; 380 guide samples still say 4.2.0; 381/384/385 indexes for bank files / slip-send / haazri grid.

- Pockets 12-15 (owner ask 12 Dec, all ST7301 TEST, check_p2_slip_carry.py BAD 0 + full salary regression BAD 0):
  12 Make again keeps Bonus / Penalty / Overtime / named add-cut lines (salary_slip_edit.carried_lines; Staff Master option lines made fresh
     once; message lists what came along) - closes 386.
  13 Month safety: Haazri + Send pages clear the old month at once, drop older answers, a tap saves into grid.month - closes 378/379.
  14 Slip PDF: ATTENDANCE (HAAZRI) block (Present / Half / Absent / Not marked / Paid days + rate x days) from the slip's own snapshot.
  15 Edit button everywhere slips are made or summed: Payroll Run result (PayrollEdit), Salary home 'Apne aap bani slips' card
     (AutoSlipsCard; list_slips auto=true), Salary Register S01 + Payment Status S04 rows (SalaryReportView actions), Salary Slips
     'Apne aap bani' filter + Auto chip. Every edit -> unchecked (Checking again), every write in global history (journal audit v2);
     historyPlaces names salary_haazri / salary_bank_files / salary_slip_links.

- Review iteration_22 (/app/.emergent/testing/reports/iteration_22/run-report.json, 19 findings). FIXED (check_p2_slip_carry.py BAD 0,
  salary_p2 / p4 / haazri_slips BAD 0): 390 carried line replaces a fresh same-name option line (slip's edited amount kept); 406 save_slip
  records updated_by (editor cannot check own edit); 405 Checking window loads salary slip detail (checking detail route -> get_slip;
  popup SlipLines + haazri; light list keeps staff_name / month / net_salary); 395 remade auto slip keeps auto_from_month (card/filter).
- OPEN from iteration_22: 398 unchecked slips can be paid by hand (owner decision: block or keep); 404 haazri marks are not Checking entries
  (owner decision); 403 site-restricted checker sees mixed-site slips by primary site; 348 / 402 past-month advance recovery dating;
  401 remake blocked when carried cuts exceed new pay; 391 / 399 / 400 / 407 auto filter UX; 392 PDF haazri snapshot after edits;
  393 overlapping day saves totals; 394 auto index; 396 history 'show in list' for haazri / links; 397 home KPIs refresh.

## Next
- Remaining iteration_21 OPEN items (373, 382, 387, 375, 348, 370/372, 388, 389, 291/318, 377, 380, 381/384/385), then date-gated Live checks.

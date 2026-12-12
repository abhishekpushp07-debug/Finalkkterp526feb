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

## Next
- Review iteration_20 open items (money / access first: 291/318, 347, 354); then Salary Phase 2 features (haazri pay, bank upload file, WhatsApp slips) and Speed items.

# T5 legacy-test triage (started 2026-12-13)
Rule: a red test is read first; only a test that checks an older rule is brought up to today's rule (named in the test line).
A test that shows a real app difference is NOT weakened: the difference goes to the Owner list below. No app code changed in T5.

## Brought up to today's rule (all green after)
| file | cause | today's rule |
|---|---|---|
| test_tds_register_milaan_iter313 | Register now has Salary TDS; Excel 2 new sheets | Salary TDS pocket (12-10); Opening TDS gap pinned |
| test_tds_register_iter312 | raw sums had no Rejected rule; Salary TDS | Rejected rule Phase 2; Salary TDS |
| test_payment_tds_ca_iter308 | Tally section switches (ST7301: tax/party sections off) | Tally sections 12-10 |
| test_payment_tds_show_iter307 | bank with no entries today has no lines | test bug |
| test_salary_tds_ca_iter330 | Tally switches; one-click Tally file now 409 | T3 numbered batches 12-09 |
| test_ca_book | 12 reports (Tax Credit, GST return); P2 bank note; batch-only Tally file | 1E; Lean Audit P2 12-06; T3 |
| test_ca_book_iter264 | CA portal Tally file 409 | T3 |
| test_party_dues_public_iter340 | lender interest grows daily | figure pinned as of 2026-12-07 |
| test_rejected_bills_iter364 | 2nd Opinion fixture BILL00228 final Rejected 12-07 | checks flagged only when one exists |
| test_ledger_words_checking_search_iter315 | purpose words; flagged on top of 500; party with 500+ waiting | Phase 2.1a; Checking list |
| test_p21_payment_purpose | EMD/Security needs return date | Plan 10 Dec pocket 4 |
| test_register_bill_iter270 | 500+ waiting bills | newest=true |
| test_audit_pc_iter263 | wallet ledger 2 pages | last page |
| test_rejected_salary_family_t1_iter390 | TEST wallet spent by other tests | top-up by admin adjustment |
| owner_app_v4/check_summary.py | exit 2 earlier not repeatable: BAD 0, exit 0 | - |
| test_checking_owner_check_iter443, test_simplicity_r13_r15_iter442, test_wallet_spend_edit_iter384 | green as they are now | - |
| test_p21_jama_t1_iter430 | EMD/Security return date; drill has 2 new columns | Plan 10 Dec pocket 4 |
| test_wallet_transfer_edit_iter377 | TEST wallet short on that day | admin top-up on that day, balances counted with it |
| test_t1_rejected_probes_iter375 | future TDS deposit date now refused first | plan 12 Dec Phase 2 (never after today) |
| test_tds_deposit_checking_iter374 | "may carry a future date" is gone | plan 12 Dec Phase 2: deposit dated today, future refused 400 |
| test_rejected_other_income_iter372 | one-shot: OI01 stayed Rejected | fixture sends it back by Edit first |
| test_rejected_govt_iter371 | one-shot: REC00026/REC00008 Rejected on 11-28; 423 = my two batches at once | looks only at what was decided before |
| test_d2_report_ist_public_iter317 | expired saved token file; fixed TODAY | fresh sign-in, India today |
| test_a42_cache_identity_iter279 | 2 new cache keys | reviewed: detailed-v9 still owner/admin only; dues-book:v1 per person |
| test_speed_check_iter413 | Check everything = every report (215), not 35 | same speed per report (0.25 s cap; 0.16 s measured) |
| test_salary_options_reports_iter322 | CSV + "Salary TDS deposit" column and TDS lines after TOTALS; newer P19 slips | Salary TDS pocket; only pre-options slips |
| test_salary_correct_slip_iter323 | 600+ slips: old ones past page 1 | oldest_first |
| test_n1_pan_iter326 | Tax Office names are made by SitePe | plan 1E (409) |
| test_fd_four_buttons_iter338, test_fd_bg_haal_iter290 | Rejected FD / BG still summed by the test | Rejected rule (listed, never counted) |
| test_budget_as_of_iter287 | Rejected expenses summed by the test | Rejected rule |
| test_history_search_iter347b | 149 'bag' events > 100 | paging compared with the first 100 |
| test_subcontract_s4_iter352 | closed stage refusal is 404 now | deal pockets: closed stage keeps only its old entries |
| test_check_from_report_iter277 | wallet kharch is on Checking now (Phase 2.8) | button must open a listed entry (see app fix 1) |

## App fixes made in T5 (small, proven)
1. approval_reports.py checking_items: a party wallet spend (wallet kharch with a party) no longer gets the "Check" button in the
   Approval Workflow; it opened "Entry not found" (404) because Checking lists it as its Payment. Before/after snapshot of the whole
   report (WA2606 751 rows, ST7301 5,345 rows): only the button left 21 + 66 rows, every other field identical. Lean check ok (115 -> 115).
2. asgi_middlewares.py: a site Inactive / Reactivate could be refused ("1 report could not be read ... kept inactive") in REPORT_LANE_V1
   canary companies. The Before = After proof reads its 16 reports inside the save with a one-time X-Inner-Read token; a report the server
   had learned as heavy (Money Summary ~350 ms) was sent to the helper process, which does not know that token, so it answered 423 five
   times. Reproduced 2 times on the running server (test 247 + by hand: 503 PROOF_UNAVAILABLE). Fix: a proof read never goes to fair share
   / the helper. After: Money Summary heavy again (6 reads ~350 ms), test 247 deactivate + reactivate both 200, 10 passed. Lean ok (255 -> 255).
   Other reads unchanged (only the proof sends X-Inner-Read). Needs the Owner's publish to reach Live.

| test_pricing_tracking_iter262 | 900+ parties: S1 masters not on page 1 | search by name |
| batch5/test_iter204_site_scope_rbac | list pages max 200; Other Expenses has source rows, not cards | same site checks on its rows |
| test_iteration185_q13_q18_independent | interest = accrued in the test | Owner's Kharcha rule 12-07: loan interest = byaaj diya (paid) |
| test_phase2_lock_recheck_iter247 | REAL BUG, fixed (app fix 2) | - |

## Left red on purpose
- test_iteration184 / test_iteration188 (FU1750 Q-pocket contracts): report shapes moved to source-positions-v165 and they sign in to a
  company XX0000 that no longer exists; they need a field-by-field rewrite, not a one-line update.
- test_wp_report_movements_unit_iter182: its fakes copy the old module layout (wp_reports -> wp_material_reports); call fixed, fakes need a rewrite.
- test_p10_iter296: its fixture bill BILL00127 was edited back to Checking on 2026-11-28 and its Rs 200 TDS is fully deposited (one-shot).
- test_lean_mobile_iter426: Playwright browser not installed in this pod (environment, not the app).

## Owner list (real differences, not changed: business rules)
1. Opening TDS (Opening balances, "supplier_tax") is in the Tax report and Audit book, but NOT in the TDS Register or CA Master Book
   "TDS with Govt". ST7301 Q3: Tax report Rs 920 more TDS and Rs 120 more deposited than the Register.

## Not run on purpose
- photo purge / archive tests (delete files), sign-in PIN tests (lock real logins), anything touching LO2600 / NI0901 / /api/cron.
- PR1212 writers (test_t1_iter411_p12_exact_values, test_lean_money_checking_iter420): writes only ST7301/WA2606.
- backup makers (iter407, iter414, iter415, iter424): keep the 2 backup rows as they are.
- NI0901 readers (iter335, iter422, test_k1_payment_status_iter325): a first look may make defaults there.
- Never run two write batches at once: ST7301 saves queue (423).

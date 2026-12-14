# T6 (2026-12-14) pockets — progress (pocket base commit in /tmp/pocket_base = 0895d248)
Proof tools here: tok.py (token), proof_466.py, proof_rchecking.py, rss_snap.py, ro_snap.py; F1 logs f1_before.log / f1_after.log.

1. R-BUG-471 DONE: staff advance detail in Checking popup (also from Approval Workflow). transactions.py checking_entry_detail readers table
   + staff_advance_reads.checking_view (fields, Paid from bank/wallet, recoveries as lines) ; CheckingPage.js EntryFields for staff_advances. Built.
   list_advances old = new for 6 filter sets.
2. R-BUG-466 DONE: owner_app/check.py: a broken pick list (502/400) fails Check everything (error "· pick list: ..."); closed (403) = nothing_to_pick.
   proof_466.py: untouched ok / 502 -> overall false / 403 -> nothing_to_pick. F1 check BAD 0, other reports unchanged.
3. Lean DONE: check.py 134->121 (F1 base 110: +11 is the F1 sample-pick feature), r_checking.py 150->144 (checking() 49 lines), r_registers2.py 370->369.
   proof_rchecking.py: 39 filter cases SAME.
4. R-BUG-469 DONE: catalog as_of on reports 43/51/55; ReportsCenterPage sends no From for them, hides Period; ReportFilterPanel asOf (only "As on" date). Built.
   R-BUG-472 DONE: scale_indexes.py: (company_id, created_at -1) for every checking_types.TYPES collection (25 made).
   R-BUG-467 PARKED: website Staff Ledger (frozen Salary module) also lists only active staff; phone mirrors it.
5. Real Stock R-BUG-465/440 DONE (owner said fix): name_of(row) = item's current master name when the line has an item id.
   ST7301 only diff: item ff4dd763 (TEST P10 Cement, old lines 'TEST P14 Cement') one card now, bought 26850+223=27073; totals same.
6. Read-only GETs DONE: company_masters.ready() (types, Tax Office, payment types, BG purposes, Kharch heads, roles, Checking start) at sign-up
   and on the company's first non-GET request (deps.get_current_user); GET routes no longer call the makers. checking_types.go_live(stamp).
   tests/test_view_never_makes_masters.py (scratch Mongo 27018) passes. GETs in NI0901/TE2520/DA2698: 0 rows moved. ro_snap before=after.
   PARKED: budget GETs (heads + monthly rows) and WP site-stages-dropdown (Unstaged stage) still make working rows on view.
7. Legacy tests DONE (test-only, no business code): 182 = S1 on today's wp_material_reports (fakes wp_sites/load_wp/wp_sources.complete);
   new tests/test_wp_s4_movement_unit.py = issue 300 − linked return 50 on its own date (250 / pre-return 300 / May 30; GRN not use).
   184: exports keep every S4/M3 row (no source_ids in today's WP rows); month window + part month; XX0000 -> JO2026 owner.
   188: FU1750 Site A Q09 fixture bills are gone -> rules on today's data (rows add up, cutoff, site scope, Q09 supplier now = Q16 supplier_current,
   Q16 blocks = accounts/payables). 16 passed. Lean ok (all shorter, findings down).
8. TDS Rs120 jaanch DONE (read-only, nothing changed): ST7301 has 3 Individual TDS deposits of Rs40 on 2026-12-05 against Opening TDS
   balances (opening_balances kind supplier_tax 0c33b338 / 1f19e684 / 27b8e2b4), not against bills. Audit Book counts them as bank money out;
   TDS Register leaves Opening TDS deposits out (owner list 2026-12-13). 2354 − 2234 = 120 = 3 × 40. iter313 test 1+2 pass.
9. testing agent iteration_26 -> fixed R-BUG-474 (masters only on an allowed business save: deps early-return path + company_masters.on_save),
   R-BUG-476 (payment-types GET returns unsaved defaults), R-BUG-466 (error_status 400 only re-sampled), R-BUG-473 (Factory Cash name).
   Verified: view-masters test (+export, +payment defaults) passed; proof_466 untouched ok / 502 false / 403 nothing_to_pick; WA2606 default cash
   advance shows 'WK Factory Cash'. Open: 469 decision, 477, 478, 479, 483, 465/440 name-only, 441, 475, 480, 481, 482.

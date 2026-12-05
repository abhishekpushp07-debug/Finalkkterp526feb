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

## Do NOT re-run in read-only work (they write by design)
- tests/test_rejected_govt_iter371.py — re-decides REC00003 / REC00016 (2026-12-06 run: checked -> 2nd Opinion -> checked again,
  by the test's two checkers; numbers unchanged). Its 2 failures on re-run are one-shot expectations.
- tests/test_t1_rejected_probes_iter375.py — makes a TEST Rs 1 challan in ST7301 each run (one made 2026-12-06).
- tests/test_second_opinion_iter363.py — makes 2 TEST Rs 1 challans each run.
- tests/test_rejected_bills_iter365.py checking-status case fails once ST7301 has > 500 newer checks (recent_checks[:500]); the Bill
  tile still shows rejected 4. Stale expectation, not a product fault.

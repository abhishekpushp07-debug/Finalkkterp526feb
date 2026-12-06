

## 2026-12-06 (e) — Lean Audit Phase 2, part 3: Client Portal + CA doors, Files, Backups, Schedules — DONE IN PREVIEW, NOT LIVE
Tested: iteration_414 (backend, 100%, no retest), tests/test_lean_portals_iter423.py (2) + tests/test_lean_files_backups_iter424.py (4).
- Checked, no change: Client Portal pages carry no other site / PII / internal column, client token opens no website route;
  CA link and CA sign-in stay inside the shared site + period, downloads Off refused, Off ends the session.
- Fixed: salary payment photos now follow the Salary payments wall (site-limited people saw the photo list of payments their
  salary list hides). Other photos unchanged; every live file's bytes match the stored fingerprint.
- Checked, no change: 9/9 companies backup 'protected', newest nightly whole and reopened (88,741 records), 30-day keep;
  crons.yml contract and secret checks ok. Note: preview nights miss when the preview pod sleeps (production not seen here).
Next: Phase 2 part 4 - Screens, then Speed.

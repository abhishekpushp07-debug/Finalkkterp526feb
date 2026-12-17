# Phase 25 (2026-12-17) — final verification, live window

- Website: preview ST7301, guide 5.4.1 (some answers 5.4.2, W-43); asleep 07:44–08:08 UTC (W-41), everything redone live after.
- 128 rows (75 top + 19 levels + 34 views): R-1…R-10 0 FAIL, 0 pending; R-2 616,858 values, 0 differ (REPORTS-CHECK "## Phase 25", /tmp/p25/summary.json).
- How: app side = harness.py owner with VERIFY_QUICK=1 (R-1/2/3/6), 2–3 lanes; API side = live_record.py IDS_FILE (R-4/5/6/7/8/10); R-9 = rights_api.py + rights_app.py; views R-1 = views_r1.py; table = final25.py.
- Checking: checking25.py 33/33 + live.mjs 5 checks; Check everything ×3 (live25.py jobs); files ×10 + big job (live25.py files / bigjob).
- Fixes: F-25-1 (useReport grow/stuck), F-25-2 (fileRuns.ts) — both re-run live PASS; F-25-3 (CheckingStrip while loading) — snapshot strip25.py + offline suite.
- Deferred: JRN-564 either live (W-34). Entry forms locked; Create `days` box for the entry phase.
- No POST /sign-out sent (ends all sessions of a person, incl. the owner's website). phones [] ST7301/WA2606/TE3200.

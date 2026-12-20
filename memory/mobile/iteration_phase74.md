# Phase 74 — logic & results wrap-up + final website list

- Website asleep (404) all phase → offline on the 19 Dec live recording; phones/pins last verified live 19 Dec (F-73b): [] / [].
- WEBSITE-FINAL.md rebuilt by scripts/p74/final74.py (+ items74.py hand-checked NC/explained/done, asks74.py P-items, page heroes, 10-line summary). Old list kept as WEBSITE-FINAL-sources-p63-73.md. Lint: scripts/p74/lint74.py (0 missing).
- CROSS-REPORT.md by scripts/p74/cross74.py (patches cross70.same / cross71.pair to capture values) + write74.py.
- App: src/report/linkParams.ts (REQ-1143, toast "Link me galti thi, default filter lagaye"), [id].tsx uses it; ReportBody.tsx footShown() — onEndReached loads only when the paged table's foot is at/below the title bar (REQ-1144). Side effect: check65 sheet-position now 631/631 kept (salary.staff-ledger-summary case gone).
- Measures: jump74.py 6 lists max 0 px; check65 72,302 values 0 differ; units 213/213; lint same 2 old errors.

# Phase 56 — guides 5.3.0 + 5.4.0 (live window)

## Built
- Guide 5.4.0 (`src/pipeline.ts`), `Version.company`, `Report.either`, `Catalog.empty`.
- D-45 `above` cells: `src/report/above.ts` + `Rows.tsx` (target column hidden; bold value + muted below).
- D-46 late tag: `src/checking/LateTag.tsx`, `EntryCard` (own line under the badge), `EntrySheet`; `indiaTime` in `src/format.ts`.
- D-47 jobs: `src/report/jobs.ts` (Poller 3 s, AppState pause/resume, lookOf, useJob, startCheck, startFile); `CheckAllSheet` on jobs (+ `CheckAllResult`, progress, "Dobara shuru karo"); `Footer.FileButton` big-file job route (409/413/504/too slow); `files*.ts` `fetchShare`; `LiquidProgress` `part`.
- D-48 either: `EitherGate` in `ReportScreen`, `FilterPanel` `either` prop, `eitherMet`/`eitherLine` in `filters/model.ts`.
- D-49 empty: `Empty` `fix`; Home + All Reports.
- D-50 company: Home sub from /version + rose `home-closes`; Profile.
- D-51 sign out: `POST /sign-out` (8 s, silent) then forget; sheet shows website words.
- D-52 account: `app/(shell)/account.tsx`, `src/account/{close.ts,PinForm.tsx}`; Settings row `profile-account`. Owner close needs `company_code` (W-36).
## Test side
- `scripts/offline-checks/record.py` FORCE+SINCE+LANES+502 wait; run.mjs answers POST /jobs/check as a done job with the recorded /check.
- `scripts/verify/live56.py` (parts), `core.py` `allow` list; `scripts/p56/p56.mjs` (49 offline checks + shots); contrast screens + account + wallet ledger.
- Updated old checks for 5.4: checks folder p37-dikhao-chooser, p37-live-check-everything-owner, p37-live-roles-supervisor, p38-live-version530 (5.5.0); states.mjs P9 / P16; d43.mjs cases.
## Known / deferred
- JRN-564 live pending (no phone report carries `either`, W-34). Create `days` box + Jaanch old-day line: entry phase.
- Row `_note` (wallet ledger Rejected) not drawn (no guide rule).

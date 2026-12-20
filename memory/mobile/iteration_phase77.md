# Iteration — Phase 77 (tabs segmentation, filters & results, LIVE)

- App changes (placement only): `src/Hub.tsx` uses `specIndex` (Payment tab's Outstanding Receivables is now a दिखाओ view);
  `src/content.ts storyReports` shows a story id that is a view as its own card only when its report is not in the story (Ledgers → Loans Register).
- Test-side scripts `scripts/p77/`: web77 (curl, every shown filter, strong values, inert detection), phone77 (live phone per pair:
  asked params, answer = website now, first page drawn, chip; panel = catalogue; gates), extra77 (2 sites, period presets, panels),
  oneend77 (only From / only To), badge77 (panel apply → badge), fl77 (FILTERS-LIVE.md), tabs77 (TABS-MAP.md), end77 (phones / pins / sign-out).
- Lessons: POST /sign-out ends every session of that person (curl tokens included) → sign out once at the end; the website's answers
  changed mid-run (hero / open hints) → compare with a website read at the same moment; the website's order of equal lines and of
  names inside a row's `sites` text is not fixed (outstanding.payables, audit-trail).
- Docs: TABS-MAP.md, FILTERS-LIVE.md, WEBSITE-FINAL P-27…P-55 (24 inert filter + 5), WEBSITE-FINAL-PASTE counts; share_website_final.sh re-run.

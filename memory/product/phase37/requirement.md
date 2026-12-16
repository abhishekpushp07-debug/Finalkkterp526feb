# Phase 37 — Adapt to website guide 5.1.0 ("pehli 50 reports" + दिखाओ)

Master plan row 22 · pockets 526–550 · Mode L (snapshot fallback). Source: website guide 5.1.0, downloaded from the preview (`GET /api/owner-app-links/guide`) and kept outside git at `/app/mobile/.snapshot/guide/5.1.0/g/dharm-app-guide-5.1.0/` — read `14-CHANGES-5.1.md` and `REPORTS-50.md` first. Nothing else changes: Home, Checking, masters, Universal Report, files, PIN, look (guide §4).

## What changed on the website (5.0.1 → 5.1.0)
- `GET /catalog` `groups` = 50 reports (+ their levels); `home` unchanged (28 reports / 35 lines); `more` = the 23 of the 50 not on Home. ~800 KB → ~220 KB.
- 137 other reports still answer `GET /reports/{id}` but are not in the catalog: the app must not show them.
- 12 of the 50 have other views in `dikhao` (28 in all). Each item = full report entry (`id`, `name`, `about`, `filters`, `files`, `levels`, `available`), only the ones in this person's rights; empty = none.
- `GET /check` covers only the 50 + their dikhao views; new `nothing_to_check: true` when none of the 50 is in this person's rights.

## Decisions (CTO)
- D-30 "दिखाओ" chooser = a horizontal Flux lens-chip row under the report title (first chip = the report's own `name`, then `dikhao` in order). Only shown when `dikhao` is non-empty. Choosing a chip **replaces** the current view in place (like tabs; no new Back step); Back from the report still returns to where it was opened from, with the scroll spot kept.
- D-31 Carrying filters: values of filters whose `key` exists in both the old and the new view are carried; all others take the new view's defaults. The chosen chip and carried filters survive opening a level and coming Back.
- D-32 Files, Report Check (`/reports/{view id}/check`) and filters panel always follow the selected view.
- D-33 Stories / grid / All Reports / Aur reports are built only from the catalog. Any app mapping (MAPPING.md) to a report not in the catalog is hidden silently; no fallback to old lists.
- D-34 `nothing_to_check: true` → the Check everything screen shows "Aapke liye abhi koi report nahi" (calm empty state), never "OK nahi".
- D-35 The app's expected guide becomes 5.1.0. Settings shows it as today.

## Pockets
1. Guide constant 5.1.0 + Settings line.
2. Types/parser for `dikhao` (tolerant: missing = empty).
3. Catalog → All Reports / Aur reports from `groups` + `more` only.
4. MAPPING.md audit: every story / grid / book / plus target vs the 50; hide non-catalog targets; update MAPPING.md.
5. दिखाओ chip row component (Flux chips, a11y labels, 360 px scroll).
6. View switch: GET `/reports/{view id}`, replace in place, skeleton, error lines as usual.
7. Filter carry (D-31) + per-view filter panel.
8. Levels inside a view + Back keeps chosen view, filters and scroll.
9. Files per view (Excel / PDF / share).
10. Report Check per view.
11. Check everything: 50 + views; `nothing_to_check` empty state (D-34).
12. Rights: Checker / Supervisor see only their permitted views; empty dikhao → no row.
13. Snapshot refresh under 5.1.0 (ST7301 Owner / Checker / Supervisor, WA2606, TE3200): catalog, home, the 50 + 28 views defaults, /check.
14. Offline fixtures for dikhao (labelled) + offline suite update for the smaller catalog.
15. Saved checks that assumed 240 reports: update test-side (not app).
16. Unit tests: dikhao parser, filter carry, chooser state.
17. Live run JRN-370…379 (below) on preview.
18. Look shots: chooser Light / Dark, 360 / 390.
19. Contrast + a11y of the chooser.
20. Regression offline suite + unit tests.
21. Live regression of Home / Checking / masters / Universal (unchanged).
22. release_check.sh.
23. PROGRESS + MAPPING + WORDS updates.
24. Website findings (if any) → pending.md.
25. Wrap-up; phones: [].

## Functional requirements
- REQ-370 [always] The system shall list only reports present in the catalog.
- REQ-371 [state] While a report has a non-empty `dikhao`, the system shall show the "दिखाओ" chooser with the report itself first.
- REQ-372 [event] When a view is chosen, the system shall open `/reports/{view id}` in place, carrying values of filters with the same key.
- REQ-373 [event] When the user returns from a level of a view, the system shall keep the chosen view, its filters and the scroll spot.
- REQ-374 [always] The system shall take files and Report Check from the selected view.
- REQ-375 [event] When `/check` answers `nothing_to_check: true`, the system shall show "Aapke liye abhi koi report nahi".
- REQ-376 [always] The system shall show only views the website listed for this person.
- REQ-377 [always] The system shall keep Home, Checking, masters, Universal Report, files, PIN and look unchanged.

## Quality requirements
```
Q-370  Tag: Parity.Views
       Scale: on-screen values of the 50 reports + 28 views differing from the pipeline answer
       Meter: harness live (or snapshot) under 5.1.0
       Must: 0
       Plan: 0
Q-371  Tag: Catalog.Leak
       Scale: reports shown anywhere in the app that are not in this person's catalog
       Meter: harness sweep (Owner, Checker, Supervisor)
       Must: 0
       Plan: 0
```

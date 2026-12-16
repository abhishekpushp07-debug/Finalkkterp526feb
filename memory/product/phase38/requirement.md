# Phase 38 — Adapt to website guide 5.2.0 (75 reports, "Naye reports", Important story, form_of)

Master plan row 23 (guide-upgrade drill, now real) · pockets 551–575 · Mode L (snapshot fallback). Website guide 5.2.0 copy (outside git): `/app/mobile/.snapshot/guide/5.2.0/g/<folder>/` — read `15-CHANGES-5.2.md`, `REPORTS-50.md`, `guide-5/GUIDE-5.2.md` page "Phone ki reports" first. Builds on Phase 37 (5.1.0). Unchanged (guide §5): Home's 35 lines, Checking, Create, masters, Universal Report, files, PIN, look; Check everything still 50 + views.

## Decisions (CTO)
- D-36 Home gets a new section **"Naye reports"** after the existing 4 groups, built only from `naye`: Important group first as raised Flux glass cards (bigger), then the other groups as normal lines, in website order. `naye.groups` empty → no section, no story.
- D-37 **Important story** is inserted at `naye.story.place` (2) in the stories row; the first story stays as is. Opening it shows the Important reports in order (same story viewer as today).
- D-38 `form_of` line = a view shown alone: open `GET /reports/{report}` as a normal report (no chooser unless its own entry has dikhao).
- D-39 All Reports / Aur reports from `groups` + `more` only (now 75); "दिखाओ" also on `more` reports.
- D-40 Home grid tiles and stories keep following the catalog (a tile shows only if its id is in this person's catalog) — under 5.2.0 `loan-interest` is legitimately back.
- D-41 Guide tolerance: the app's expected guide = 5.2.0; any newer minor version with pipeline `owner-app/v1` keeps working (Settings shows website's version, an info dot if newer). Only a different `pipeline` stops the app.
- D-42 Supervisor / anyone with 0 reports: All Reports shows a calm role line "Aapke liye abhi koi report nahi" instead of the search-miss line.

## Pockets
1. Guide constant 5.2.0 + D-41 tolerance + Settings info dot.
2. Types/parser for `naye` (+ `story`, `groups`, lines with `form_of`) — tolerant.
3. Home "Naye reports" section (D-36) — Important cards + group lines.
4. Important story at place 2 (D-37).
5. `form_of` open (D-38).
6. `more` dikhao (D-39).
7. Grid/story catalog filter re-check under 75 (D-40); MAPPING.md update (which hidden targets are back).
8. D-42 empty line.
9. Snapshot refresh under 5.2.0 (Owner, Checker, Supervisor, WA2606, TE3200: version, home, catalog, the 25 new reports + 6 views defaults).
10. Offline fixtures: naye empty / Important only / form_of line.
11. Unit tests: naye parser, story placement, form_of.
12. Live: JRN-380…387.
13. Look shots Light/Dark 360/390 (Home section, Important story).
14. Contrast + a11y.
15. Offline suite + unit tests green.
16. Live regression Home 35 lines / Checking / masters / Universal.
17. release_check.sh.
18. PROGRESS / MAPPING / WORDS.
19. Website findings → pending.md.
20–24. Verify the 25 new reports + 6 views (R-1…R-10 compact, harness) — REPORTS-CHECK "Phase 38".
25. Wrap-up; phones: [].

## Functional requirements
- REQ-380 [state] While `naye.groups` is non-empty, the system shall show a "Naye reports" section on Home after the existing groups.
- REQ-381 [state] While `naye.story` is present, the system shall place an "Important" story at `story.place`.
- REQ-382 [event] When a `form_of` line is opened, the system shall open `/reports/{report}` as a report.
- REQ-383 [always] The system shall list only catalog reports (`groups` + `more`).
- REQ-384 [state] While the website guide is a newer minor version on pipeline `owner-app/v1`, the system shall keep working.
- REQ-385 [unwanted] If `naye.groups` is empty, then the system shall show no section and no Important story.
- REQ-386 [always] The system shall keep Home's 35 lines, Checking, masters, Universal Report, files, PIN and look unchanged.

## Quality requirements
```
Q-380  Tag: Parity.New25
       Scale: on-screen values of the 25 new reports + 6 views differing from the pipeline answer
       Meter: harness live (or snapshot)
       Must: 0
       Plan: 0
Q-381  Tag: Catalog.Leak
       Scale: reports shown anywhere not in this person's catalog
       Meter: harness sweep 3 roles
       Must: 0
       Plan: 0
```

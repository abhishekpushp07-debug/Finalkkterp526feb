# Verification programme — Phases 11–25 (owner order 2026-12-13: "15 phase, har phase 25 pocket, ek pocket = ek report; baaki overall reports aur company separation")

Purpose: prove, report by report, that the app shows exactly what the website's pipeline gives, that every filter / level / page works, and that companies and roles never mix. Verification first; the app is changed only when a pocket finds an app bug (fix in its own tiny pocket, re-run that report). Website-side problems are written to `pending.md`, never patched.

Server: owner's preview test website (ST7301 main, WA2606 second company). Figures are random test data: we check app = pipeline = website (`/check`), never "is the amount sensible". Writes: none in Phases 11–20; Phases 21–25 only TEST rows in ST7301 / WA2606.

## Per-report pocket checklist (R-1 … R-10) — the same for every report pocket
- R-1 Place: the report opens from every place the app offers it (grid / story / Bill-Payment tab / Other books / All reports / drill) — or, for a level, from its parent.
- R-2 Full value parity: with default filters, EVERY value on screen equals the pipeline JSON value formatted by its `kind` (automated compare of all blocks, all rows loaded on the first page; not a sample). `null` = —. No extra / missing label.
- R-3 Blocks: every block in the answer is drawn in order (heading, headline, tiles, table, facts, bullets, note, bars, donut, columns, file); `tone`, `role: info`, `lock` styles right.
- R-4 Filters: each catalog filter applied once with a real value (multi: 2 values; one: 1; date: a range; choice: each choice; flag: on / off); the app's request equals the expected query; the answer is drawn; Reset returns to defaults; hidden filters never shown.
- R-5 Levels: every `open` / `_open` followed to the deepest level at least once; params sent exactly; breadcrumb right; Back returns level by level to the same scroll spot.
- R-6 Paging: `page.more` → offset pages; `q` only when listed; cursor / per-table paging where the report has them; no duplicates.
- R-7 Report check: the app's Report check equals `GET /check/{id}` (OK / lines / "Milane ko kuch nahi").
- R-8 Files: Excel / PDF (when the catalog lists them) download without error.
- R-9 Rights: Site Supervisor and Checker — the report is shown only if their `/catalog` has it; a forced call gives the 403 line; Supervisor sees only his sites' figures.
- R-10 Website parity: `/check/{id}` lines "pipeline = website" all OK; any not-OK line → website finding in `pending.md` with the report id.

Result per report: one row in `/app/mobile/REPORTS-CHECK.md` (id, name, R-1…R-10 PASS / FAIL / N/A, notes, screenshot path `/app/mobile/reports-check/<id>.png`).

## Phases
- 11–20: report pockets, 24 reports each + pocket 25 wrap-up — list in `/app/memory/product/verify/pockets.md` (240 ids).
- 21 Company separation (ST7301 ↔ WA2606): 25 pockets — catalog, every report family, lists, entries, Checking, photos, masters, bank accounts, Site↔Party links, books / monthly books / files, link codes, phones list, Emergency-Lock scope (intercepted), device_key of one company used against the other, ids of one company sent to the other (404 / 403, never data).
- 22 Roles & rights parity: 25 pockets — Owner / Site Supervisor / Checker (+ any other test role) × catalog, Home grid / stories / tabs, Checking can_decide, masters can, Universal, files.
- 23 Cross-report consistency: 25 pockets — the same figure shown in two app places equals (Home strip vs Checking tab; Company Report vs Dues & Advance Book; registers vs their totals tiles; Universal chapters vs the reports they mirror), and all 240 Report checks in one sweep.
- 24 Round trips: 25 pockets — app → website and website → app for masters (add / change / band / delete) and Checking decisions; website history shows "App se"; app shows website changes after refresh; idempotency under drops.
- 25 Whole-app final: 25 pockets — speed per report family, error paths per family, accessibility, privacy, the final owner report with every FAIL closed or listed.

## Progress
- Phase 11 DONE (14 Dec 2026): 24/24 reports PASS or N/A-with-reason, 0 FAIL; 45,175 values compared, 0 differ. App fixes F-1 (tiles block open/role/note), F-2 (scroll spot kept on fast Back), F-3 (long tile sub wraps). Website findings W-23, W-24, W-25 in pending.md. Evidence: /app/mobile/REPORTS-CHECK.md, /app/mobile/reports-check/. Order after this: Phase 27 → Phase 26 → Phase 12.
- Phase 12 DONE (15 Dec 2026): 24/24 PASS or N/A, 0 FAIL; 26,121 values, 0 differ; no app fixes; no website findings. Harness now signs in via website login + curl. Snapshot mode (Phase 29) allowed for R-1…R-3, R-5, R-7 when preview sleeps; live-only lines marked 'live pending'.

## Rules for the builder in these phases
- Never edit /app/backend, /app/frontend, /app/docs; never run a website copy; never sign in on Live.
- A fix touches only the files of that one problem; after a fix re-run the affected reports' rows.
- Keep sign-ins low; never a real wrong PIN; unlink every phone at the end of each phase.
- If the preview sleeps: keep going with anything that does not need it (scripts, comparisons from saved answers of this phase), poll cheaply, resume when it answers.

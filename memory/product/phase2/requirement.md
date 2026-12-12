# Phase 2 — One drawing code for every report

Version: phase-2 · Product: `/app/memory/product/overview.md` · Earlier: `phase1/requirement.md`, `phase1/journeys.md` (all stay valid unless superseded below).

## Goal
Every report the pipeline gives opens on the phone, drawn by ONE renderer from the answer's blocks — numbers formatted, never computed — with tap-to-go-deeper, long-table paging, Report check, register Excel / PDF share, and the Bill and Payment tabs alive. Plus a Phase 1 polish pocket from the owner-beauty review.

## Must read first
`/app/docs/owner-app/01-PIPELINE.md` §2–§4, §6, §7 (blocks, kinds, open, filters basics, page / cursor, tabs, Report check, errors), `05-APP-RULES.md` §6, `10-LOOK.md` §2, §5–§7, `look/02-report-*.jpg`, `guide-5/looks/*.jpg` (App look per report — WHAT and in which order), `guide-5/pages/001…083` (per-report Levels, Rules, Checklist), `samples/*.json` (shapes only), code `/app/backend/owner_app/kit.py`, `regkit.py`, `check.py`, `files.py`, `routers/owner_app.py` (read only).

## Pockets
0. Phase 1 polish (owner-beauty review; see "Polish list" below) — its own files only
1. Number formats by `kind` (money2, money, count, qty, pct, date, month, text, null = —), Indian grouping, minus sign before ₹
2. Tone colours (navy, teal, blue, green, purple, rose, gold, slate) softened to the palette, both themes
3. Report screen frame: title, `tagline`, applied-filter line (`label: text` chips) + period line (`applied.period.text`), "updating" thin line, error / retry
4. Block `heading`
5. Block `headline` (big number card — light glass in Light theme, smoky in Dark)
6. Block `tiles` (2-column glass tiles; `tone` edge; `sub`; `role: info` = muted "sirf jaankari" style; `role: sum`; `lock: true` = small lock, no tap)
7. Block `table` as cards (each row a glass line card, first text column bold, money right-aligned tabular; `total` row; `note`)
8. Block `facts`
9. Block `bullets` + `note`
10. Charts `bars`, `donut`, `columns` (react-native-svg, light, tone colours, values as given)
11. Unknown block type = skipped silently (forward-compatible)
12. Drill-down: tile `open` / row `_open` → `GET /reports/{report}?{params}` exactly as given; same renderer; back returns to the scroll position
13. Levels breadcrumb (`levels` + where we are)
14. `entities` (sub-pages, e.g. site cards) with `entity_label`, horizontal liquid tabs or list
15. Tabs-as-tiles (`on: true` = open tab; tap = its `open`)
16. Long table paging: `page.more` → "Show more" / infinite scroll with `offset`; search box → `q`; only visible rows rendered (FlashList)
17. Cursor paging (Global history `before_time`+`before_id`; Loan & Interest `after`) and per-table paging (`table=<name>&offset=`)
18. "Recent First" pill at top-right of every dated transaction table: flips the order of the loaded rows on screen only
19. Required filter gate: a report whose catalog filter is `required` (bank-book `bank`, ledger `party`, site-cost `site`, wallet-ledger `wallet`, staff-ledger `staff`, work-programme `site`, subcontract.cards `site`, …) first shows a glass prompt "Select <label>" opening a searchable list picker (`/lists/{list}` 50 at a time, search, "Show more"; or `applied.choices`) — the same picker is reused by Phase 4's full filter panel
20. Report check: small "Report check" pill under every report → sheet: "OK" (green) / each check line `name` with `left` and `right` / "Milane ko kuch nahi" (grey) when `nothing_to_compare`
21. Excel / PDF for reports whose catalog `files` lists them (`GET /reports/{id}/files/{excel|pdf}` with the same filters) → app cache → share box → deleted right after share and on every Darshan; "Ban raha hai..." while waiting; `detail` on error
22. Grid tiles + Other books chips + story / All-reports rows now open the real report (replaces the Phase 1 frame)
23. Bill tab: liquid tabs Bills · Supplier Challans · Kiraya · Trip · Fee · Outstanding Payables → register.bills, register.challans, register.kiraya, register.trip, register.fee, outstanding.payables (each rendered by the same renderer; tab kept in memory while the app is open)
24. Payment tab: liquid tabs Payments · Bank Book · Govt Receipts · Other Income · Outstanding Receivables → register.payments, bank-book, register.govt-receipts, register.other-income, outstanding.receivables
25. Phase self-check: open every `/catalog` report with default filters (+ one pick for required ones) on Expo web; 0 crashes, 0 blank screens; screenshots of 10 App-look pages side by side with `guide-5/looks/*.jpg`

## Polish list (pocket 0)
- P0-a Restore website files changed by the pod boot (not by us): `git checkout HEAD --` every modified tracked path EXCEPT `/app/mobile/**`, `/app/memory/product/**`, `/app/memory/test_credentials.md`, `/app/.emergent/**`. Untracked new files (test reports) stay. Verify `git status` shows only those exceptions.
- P0-b Home order like Instagram: header → stories row → Checking strip → grid → All reports → Books.
- P0-c Header shows the person's name AND the company (Owner) with the date (JRN-9 as written).
- P0-d Checking strip in Light theme becomes light liquid glass (teal→sky tint, ink text), not a dark slab; Dark theme keeps smoky glass.
- P0-e Grid tiles more alive and lighter: ~100 px tall, larger glossy icon bubble with a highlight, a faint per-tile teal / sky tint, bright rim, liquid press squish; no empty half-tile.
- P0-f The faint red hint on selection bubbles a little more visible (still very faint: rose rim / glow ~12–16 %).
- P0-g Story labels: up to 2 lines, never cut mid-word ("Work Programme", "Labour Contractor").
- P0-h Books chapters: compact wrap of small glass chips (not a 14-line list).
- P0-i "+" sheet: masters as a 2-column grid of glass chips so all fit or scroll with a visible hint.
- P0-j Dark: theme-switch knob readable; Unlink as soft rose glass, not bright pink.

## Functional requirements
- REQ-65 [always] The system shall draw every report answer with one renderer from its `blocks`, `entities` and `levels`.
- REQ-66 [always] The system shall format each number only by its `kind` (money2 `₹1,63,415.00`, minus `-₹1,200.50`, count `12,345`, qty up to 3 decimals, pct `42.4 %`, date `28 Nov 2026`, month `Nov 2026`, text as given).
- REQ-67 [always] The system shall show `—` for a `null` value.
- REQ-68 [always] The system shall never add, subtract, total, round or relabel a pipeline value.
- REQ-69 [always] The system shall colour tiles and numbers by their `tone`.
- REQ-70 [always] The system shall show a `role: info` tile in the muted "sirf jaankari" style.
- REQ-71 [always] The system shall show a `lock: true` tile with a small lock and no tap.
- REQ-72 [always] The system shall skip a block type it does not know without an error.
- REQ-73 [always] The system shall show the applied filters as `label: text` chips and the period `text` at the top of every report.
- REQ-74 [event] When a tile with `open` or a row with `_open` is tapped, the system shall open `GET /reports/{report}` with exactly the given `params`.
- REQ-75 [unwanted] If a drill-down call fails, then the system shall show the pipeline's `detail` with "Try again" on the new level and keep the level above intact.
- REQ-76 [event] When Back is pressed on a deeper level, the system shall return to the level above at its previous scroll position.
- REQ-77 [always] The system shall show the `levels` breadcrumb with the current level highlighted.
- REQ-78 [always] The system shall never show a row key that starts with `_` as a column.
- REQ-79 [event] When a table with `page.more: true` is scrolled to its end or "Show more" is tapped, the system shall load the next 100 rows with `offset`.
- REQ-80 [event] When text is typed in a paged table's search box, the system shall reload the table with `q`.
- REQ-81 [always] The system shall render only the visible rows of a long table.
- REQ-82 [event] When a cursor-paged table needs more rows, the system shall send the given cursor (`before_time` + `before_id`, or `after`).
- REQ-83 [event] When a multi-table report pages one table, the system shall send `table=<name>&offset=` and replace only that table.
- REQ-84 [event] When "Recent First" is tapped, the system shall reverse the order of the loaded rows on screen only.
- REQ-85 [state] While a report's required filter has no value, the system shall show "Select <label>" instead of calling the report.
- REQ-86 [event] When a value is picked in the required-filter picker, the system shall open the report with that filter.
- REQ-87 [event] When the picker's search is typed, the system shall load `/lists/{list}?search=` 50 at a time with "Show more" (`after=next`).
- REQ-88 [event] When "Report check" is tapped, the system shall show `GET /check/{id}`: "OK" when `ok`, else every check line with `name`, `left`, `right`.
- REQ-89 [state] While `nothing_to_compare` is true, the system shall show "Milane ko kuch nahi" in grey instead of "OK".
- REQ-90 [event] When Excel or PDF is tapped on a report whose catalog `files` lists it, the system shall fetch the file with the same filters and open the share box.
- REQ-91 [event] When the share box closes, the system shall delete the file from the cache.
- REQ-92 [unwanted] If the file call answers 409 or another error, then the system shall show its `detail` line.
- REQ-93 [event] When Darshan shows, the system shall delete every cached file.
- REQ-94 [event] When the Bill tab is opened, the system shall show liquid tabs Bills, Supplier Challans, Kiraya, Trip, Fee, Outstanding Payables with Bills open.
- REQ-95 [event] When the Payment tab is opened, the system shall show liquid tabs Payments, Bank Book, Govt Receipts, Other Income, Outstanding Receivables with Payments open.
- REQ-96 [unwanted] If a Bill / Payment sub-tab's report is not available to the person, then the system shall leave that sub-tab out.
- REQ-97 [event] When a grid tile, Other books chip, story-page row or All-reports row is tapped, the system shall open the real report (supersedes REQ-64).
- REQ-98 [unwanted] If a report answers 403, then the system shall show its `detail` line with no button.
- REQ-99 [unwanted] If a report answers 400, then the system shall show its `detail` line.
- REQ-100 [unwanted] If a report answers 502 / 5xx, then the system shall show "This report could not be read" with "Try again".
- REQ-101 [always] The system shall keep report data only in memory and drop it on Darshan.

## Quality requirements
```
Q-9   Tag: Correctness.NumberParity
      Scale: values on screen that differ from the pipeline JSON value + kind format
      Meter: script compares rendered text vs JSON for 20 reports (Expo web)
      Must: 0
      Plan: 0
Q-10  Tag: Robustness.AllReports
      Scale: catalog reports (default filters, required ones picked) that crash or show a blank screen
      Meter: automated walk of every /catalog report on Expo web
      Must: 0
      Plan: 0
Q-11  Tag: Speed.ReportOpen
      Scale: ms from tap to first blocks drawn after the answer arrives (excluding server time)
      Meter: Expo web timing, 10 reports, median
      Must: 300
      Plan: 120
Q-12  Tag: Speed.LongTable
      Scale: fps while scrolling a 1,000-row register on a mid phone
      Meter: human on device / perf monitor
      Must: 50
      Plan: 60
Q-13  Tag: Look.AppLookMatch
      Scale: of 10 sampled pages, how many show the same parts in the same order as guide-5/looks
      Meter: human side-by-side screenshots
      Must: 9
      Plan: 10
Q-14  Tag: Privacy.Files
      Scale: exported files left in cache after share / after Darshan
      Meter: file-system listing on device after JRN tests
      Must: 0
      Plan: 0
```

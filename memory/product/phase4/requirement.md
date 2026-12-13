# Phase 4 — Filters exactly like the website

Version: phase-4 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid.

## Goal
Every report's filters work exactly like the website — same filters, same choices, same defaults, same result — in one beautiful liquid-glass filter panel (bottom sheet) built from `/catalog` `filters`, with global lists (search, 50 at a time, Show more), `applied.choices` for report-own lists, and the applied-filter line always telling the truth.

## Must read first
`01-PIPELINE.md` §4–§5, `03-GLOBAL-LISTS.md` (all), `02-REPORTS.md` point 6 per report, `guide-5/pages/*.md` "Filter parity (website ↔ app)" tables (one per report), `05-APP-RULES.md` (filters part), code (read only) `/app/backend/owner_app/registry.py` (`public()` → `filters`), `lists.py`, `kit.py` (`applied`).

## Pockets
1. Filter model: catalog filter (`key`, `label`, `kind`, `list`, `choices`, `default`, `required`, `hidden`, `meaning`) → typed union per `kind`
2. Query builder: multi = `a,b`, one = id, date = `YYYY-MM-DD`, choice = choice `id`, text / number as typed, flag = `1`/`0`; empty multi = omitted ("all"); never a filter the catalog does not list
3. Filter button on every report (top-right glass pill with the count of non-default filters)
4. Filter panel bottom sheet (frosted, real blur only Android 12+): one row per non-hidden filter in catalog order, label + current value
5. `multi` picker: glowing liquid chips (multi-select) + search + "Select all / Clear"; from global list or `applied.choices`
6. `one` picker: reuse Phase 2 `src/Picker.tsx` (global list or `applied.choices`)
7. `choice`: liquid segmented control (≤ 4 choices) or chip row (> 4)
8. `date`: liquid-glass wheel date picker (day · month · year), Indian date shown; From ≤ To rule shown as the website's 400 line, not invented
9. `text` / `number`: glass input; numeric keyboard for number
10. `flag`: liquid toggle
11. Global list loader: `/lists/{key}?search=&limit=50&after=` with `type` / `category_id` extra filters where `03-GLOBAL-LISTS.md` says
12. `applied.choices` loader: report-own lists come from the last report answer (open the report first, then fill the panel)
13. Apply → reload the report with the new query; Reset → catalog defaults; Cancel → no change
14. Applied line: chips `label: text` from `applied.filters` + period line from `applied.period.text`; tap a chip opens the panel at that filter
15. Hidden filters: never shown; kept from `open.params` through drill-down
16. Filters travel with drill-down exactly as the pipeline's `open.params` say (app adds nothing)
17. Per-report filter memory only while the app is open (cleared on Darshan)
18. 400 answer from a filter → the pipeline's line under the panel, previous report kept
19. Required filters (Phase 2 gate) now open the same panel at the required row
20. Checking Dashboard gets the same panel for `sites`, `date_from`, `date_to`, `legacy` (from page 035 parity table; params as `checking.waiting` reads them)
21. Parity script (test-side, not shipped): for 15 reports compare catalog filters vs guide-5 page parity tables
22. Phase self-check (when the server answers): every filter of 15 reports × website result; screenshots

## Functional requirements
- REQ-126 [always] The system shall build each report's filter panel only from that report's `/catalog` `filters`, in catalog order.
- REQ-127 [always] The system shall never show a filter whose `hidden` is true.
- REQ-128 [always] The system shall send each filter in the format of its `kind` (multi comma ids, one id, date `YYYY-MM-DD`, choice id, text / number as typed, flag 1 / 0).
- REQ-129 [always] The system shall omit an empty multi filter.
- REQ-130 [always] The system shall never send a filter the catalog does not list for that report.
- REQ-131 [event] When the filter panel opens, the system shall show each filter's current value or its catalog `default`.
- REQ-132 [event] When a list filter's picker opens, the system shall load `/lists/{list}` 50 at a time with search and "Show more" (`after=next`).
- REQ-133 [state] While a multi / one filter has no `list`, the system shall fill its picker from the report answer's `applied.choices`.
- REQ-134 [event] When Apply is tapped, the system shall reload the report with the chosen filters.
- REQ-135 [event] When Reset is tapped, the system shall restore every filter to its catalog default.
- REQ-136 [event] When Cancel is tapped, the system shall close the panel with no change.
- REQ-137 [always] The system shall show the applied filters from `applied.filters` as `label: text` chips and the period from `applied.period.text`.
- REQ-138 [event] When an applied-filter chip is tapped, the system shall open the panel at that filter.
- REQ-139 [event] When a drill-down opens, the system shall send exactly the `open.params`, keeping hidden filters.
- REQ-140 [unwanted] If a filter change answers 400, then the system shall show its `detail` line and keep the previous report.
- REQ-141 [event] When Darshan shows, the system shall forget every chosen filter.
- REQ-142 [event] When the Checking Dashboard filter panel is applied, the system shall reload the list with `sites`, `date_from`, `date_to`, `legacy` as chosen.
- REQ-143 [always] The system shall show the filter button's badge with the count of filters not at their default.

## Quality requirements
```
Q-19  Tag: Parity.Filters
      Scale: filters (of 15 sampled reports) whose choices, default or result differ from the website
      Meter: side-by-side app vs website on the preview test website
      Must: 0
      Plan: 0
Q-20  Tag: Speed.ListPicker
      Scale: ms from typing to the filtered list drawn after the answer
      Meter: Expo web timing, median of 10
      Must: 300
      Plan: 120
Q-21  Tag: Look.FilterPanel
      Scale: owner's verdict on chips, wheel date picker, toggles, segmented controls vs inspiration videos
      Meter: human screenshots Light / Dark
      Must: "beautiful"
      Plan: "perfect"
```

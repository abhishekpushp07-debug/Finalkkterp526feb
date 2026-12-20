# Phase 77 — Tabs segmentation, filters & results, live (25 pockets) — run BEFORE phase 76 while the website is awake

Goal: owner asked to check "sab report, uske filters, uske results … properly segmented hain tabs me". Verify live that every report sits in the right tab/section exactly as the website catalogue places it, every filter of every report works and changes results the way the website does, and the results shown equal the website. Context `../overview.md`; filter rules guide 5.5.1 §6 corrected + 5.6 §6–7.

Version: phase-77. Placement, filters and results are the website's; the app follows the catalogue.

## Functional requirements
- REQ-1200 [always] The system shall write `/app/mobile/TABS-MAP.md`: for Home, Bill, Payment, Checking tabs, All Reports and stories — each section, its reports/views in screen order, and the catalogue field that places them.
- REQ-1201 [unwanted] If a report appears in a tab/section the catalogue does not place it in, or is missing from where the catalogue places it, then the system shall fix the app placement to follow the catalogue.
- REQ-1202 [always] The system shall list duplicate entries (same report twice in one list) and remove the app-side duplicate if the catalogue lists it once.
- REQ-1203 [always] The system shall, for every main report and view (live, ST7301 Owner; WA2606 for Category Kharch), open the filter panel and check it equals the catalogue filters (names, kinds, choices, defaults, gates).
- REQ-1204 [always] The system shall, for every filter of every report, apply one non-default value and check the phone shows exactly the website answer for those params (first page values) and the chip/badge reflects it.
- REQ-1205 [always] The system shall check multi-site (2 sites) on 5 Site reports, period presets (Month / FY / custom) on 5 dated reports, choice-first gates (either / required) on all choice-first reports, and As-on reports showing only To.
- REQ-1206 [unwanted] If a filter is ignored by the website (results identical for every value), then the system shall record it in WEBSITE-FINAL.md P-section as "inert filter" without hiding it. (website decides)
- REQ-1207 [always] The system shall record per report in `FILTERS-LIVE.md`: filters checked, values tried, match yes/no, issues fixed.
- REQ-1208 [always] The system shall make no writes; pins/phones end empty.

## Quality requirements
```
Q-1200 Tag: Coverage.Filters
       Scale: % of (report, filter) pairs tried live
       Meter: FILTERS-LIVE count vs catalogue
       Must: 95   Plan: 100
Q-1201 Tag: Money.Fidelity
       Scale: phone values differing from website answer for the same params
       Meter: harness
       Must: 0   Plan: 0
Q-1202 Tag: Placement
       Scale: reports placed differently from catalogue
       Meter: TABS-MAP vs catalogue
       Must: 0   Plan: 0
```

# Iteration Phase 69: report page structure (offline, preview asleep)

## App
- `src/report/Chips.tsx` `FilterChips`: the applied filters in one HScroll line (`report-chips`). Each chip is a View holding the label Press (`report-filter-<key>`, text exactly "Label: text") and, only when allowed, a × Press (`report-chip-clear-<key>`; the testID deliberately does NOT start with `report-filter-`, because p4 checks take the last `report-filter-*`).
- `src/report/clear.ts`:
  - `clearedParams`: clearable when the person set it, it is not required / hidden, and it is not the last set one of `either`;
  - `clearWith` reads again through `tryFilters`.
  - ReportScreen passes `filters.clear`, and `either` now reaches Loaded.
- `src/report/Hisse.tsx`:
  - `Hisse` (`report-hisse`, `report-hisse-<blockIndex>`) appears when there are 3+ top-level heading blocks;
  - `useJump(listRef, items, id, top)` uses `scrollToIndex` with viewOffset −(top + 16), which lands a heading at about 116 px; it also calls `resetShrink` on a new report.
- `src/ui/headShrink.ts`:
  - `headShrink` shared value (0/1) and `SHRINK` 12, set by `shrinkOn(y)` (down > 4 px past 80 → 1, up → 0);
  - Frame (fixed + back + no below) animates the bar height head − 12·v and the period sub (opacity, maxHeight);
  - Sticky moves up with it.
- `src/report/shape.ts`: `rememberShape` (in the ReportScreen Loaded effect) / `shapeOf` give the skeleton the report's last shape this session (first 6 blocks). `answerTime` reads as_of / generated_at.
- `src/report/Skeleton.tsx` (moved out of ReportParts): shaped bones, with a PLAIN fallback.
- `src/report/AsOf.tsx`: "Abhi ka · …" only when the website sends a time (none recorded).
- `ReportParts.ReportFoot`: levels + files row + AsOf.
- `Problem` has a new `again` label prop (default "Try again"); the report passes "Dobara kholiye". The line is the website's own, else door.ts BREAK "Thodi der baad dobara kholiye".

## Test side
- `scripts/verify/order69.py` (147 screens at 360×740): order deviations + bounding-box overlaps.
- `scripts/verify/check69.py`: chips / ×, Hisse, compact header.
- `scripts/p69/paint69.mjs`: 20 opens on a slow network (answers held 1.5 s), tap → skeleton ms, plus a forced 500.
- `tests/unit/p69.test.ts`.
- `scripts/p68/shot68.mjs` now takes W / H / OUTDIR env.

## Known
- The skeleton shape is remembered in memory only, so a first open in a session draws the plain shape.
- The period chip from the journeys is not added (period once, in the header; WEBSITE-FINAL P69-4).
- Snapshot refresh (full.operations.summary-dashboard + 8 choice-first reports) is pending until the website wakes.

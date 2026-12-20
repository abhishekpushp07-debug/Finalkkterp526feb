# Iteration Phase 68: headline, facts, notes, headings + website-% bars (offline, preview asleep)

## App
- `src/report/lead.ts` (pure): `leadNotes(blocks)` (note blocks before the first figure block; none when there is no figure) and `explainTexts(answer)` (tagline unless ISO-range only, then those notes).
- `src/report/Explain.tsx`: the collapsed "ⓘ Yeh report kya batata hai" row (`report-about`, `report-about-text-<i>`), with `side` = OpenCount on the same line (it wraps when narrow). ReportBody `flatten(..., lead)` skips those notes; Top renders Explain in place of About.
- `src/report/Clamp.tsx`: 2 lines + "aur padho" (`<testID>-more`), measured as drawn. It is used by Note, the tiles-block note and the table note.
- `src/report/FactList.tsx`: Facts as a 2-column list. Values sit on one right edge with tabular digits; 6 + "sab dekho" (`<testID>-all`); items are `<testID>-item-<i>[-value|-bar]`. Simple.tsx re-exports Facts.
- `src/report/pct.ts` holds the `pctOf(kind, label, value)` rule: kind pct with a number, or text "N%" under a label ending in %. `Bar.tsx` has `PctBar` (4 px, capped 0–100, `-over` / `-under` marker), `TileBar`, `RowBar` (hero column only), and re-exports Clamp for Tiles. Grid cells draw a bar when `raw` is a percent.
- Heading: label size, onSurfaceSecondary, SemiBold, marginTop 24. Headline: bar when pct.
- `anatomy.rowFacts` adds the row `_note` as a last plain line (python mirror updated).
- Spacing: tiles minHeight 120, padding 18, rowGap 16; table line minHeight 68, paddingVertical 16.

## Test side
- `scripts/verify/fold68.py`: all 147 screens. It measures the top fold (text union between the header and the first figure, leaving out cards / chips / buttons; the ⓘ row counts), then does an expand-all text reach and the bar rule. `FOLD` can be imported.
- `scripts/verify/check68.py`: journeys, with a fixture on register.other-income.
- `scripts/p68/sum68.py` and `scripts/p68/clutter68.py` (`p65v3` = phase-65 baseline 8.00); `scripts/p68/shot68.mjs`.

## Results
- Fold: median 17, 146/147 ≤ 60; Company Insights is 76 (two website section titles).
- Clutter: median 8.00 (it was 9.00 before the spacing change).
- Values: 0 differ. Reach: 0 lost. Bars: 0 wrong.

## Known
- The clutter plan of 6.5 is not met. The rule counts cards above the fold, so hiding notes raises it.
- The expanded ⓘ text sits in the left column beside the Filters pill (about 250 px wide).
- Live parts are pending.

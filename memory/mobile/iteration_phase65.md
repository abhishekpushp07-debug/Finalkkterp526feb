# Iteration Phase 65: one card anatomy in the shared report renderer, plus a facts sheet for every figure

## App (shared renderer, so every report and view changes at once)
- `src/report/anatomy.ts` (new) holds the pure rules:
  - `rowParts` / `rowCard`: title = first text column (D-45 stacked). Hero = first money column in website order, else the first other figure. The secondary line is the website's D-45 "below", else the next filled column (labelled when it is a figure).
  - `rowFacts` / `tileFacts`: every field in website labels and order.
  - `accentOf`: 8 tones folded into 5 accents (green, rose, gold, teal, and neutral = the plain edge).
- `src/report/FactsSheet.tsx` (new) is the glass sheet (`facts-sheet`, items `facts-sheet-item-<i>-label/-value`). It opens through the existing Overlay host and closes on swipe, Back, Escape or scrim, so the report keeps its scroll place.
- `src/report/Tiles.tsx` `TileCard`:
  - label (2 lines) · hero (ink, not tone; never cut) · sub (1 line; full on plain cards);
  - a chevron `-chevron` (tone.teal) only with a website open;
  - tap without open, or a long press on any card → facts sheet;
  - no hero slot when the value is empty (REQ-970);
  - tiles are bigger (minHeight 104, padding 16, hero 22/28).
- `src/report/Rows.tsx` `RowCard` (memo):
  - title + hero (`-amount`) + chevron on one line, and one secondary line (`-below`);
  - tap without open, or a long press → facts sheet;
  - the old `Above` and `rest` drawing is removed (194 → 152 lines).
- `src/report/ReportBody.tsx`: the item gap is now space.md.
- `src/ui/Press.tsx`: `onLongPress`.
- `src/ui/Txt.tsx`: the fit floor is now 0.45 with a 4 % slack (no "…" on crore figures).
- Existing files did not grow. The 2 old lint errors are unchanged.

## Test side
- `scripts/verify/anatomy65.py` mirrors `anatomy.ts`. `harness.py` `row_strings` and the tile expectations now follow the anatomy.
- `scripts/verify/check65.py`: the value compare, plus real facts-sheet opens (tap, or a long press on drill cards) and the scroll-kept check, on all screens. Options: `SHARD`, `ONLY`, `OUTK`.
- `scripts/verify/check65b.py`: JRN-963…966 (chevrons, crore hero, the 3 ways to close, accents ≤ 5 in light and dark).
- `scripts/look/fps65.mjs`: 500-row scroll at CPU 1×/4×. Its fps counts the 60 Hz slots that got a frame, because headless rAF is not capped.
- `scripts/p65/report65.py`: the clutter re-run section in CARDS-AUDIT.md, the worst-10 before/after pictures in reports-check/audit65/, and WEBSITE-FINAL "needs hero hint".
- `audit64.py`: `TAG` / `DIR` env.

## Known
- `p59-nav-safety` (tester check, read-only) fails by design. It taps the first row of a level report and then the header back-button. A row without a website open now opens the facts sheet (REQ-963), and its scrim covers the back-button. The check needs an Escape before Back.
- Live parts are pending: the preview was asleep (404). Still to do: the live audit / check65 run, the 8 choice-first reports with `FILL=`, and phones/pins `[]`.

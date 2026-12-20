# Iteration Phase 67: tables & long lists (offline, preview asleep)

## App
- `src/report/grid.ts` (new): layout facts only: column widths by kind, `isFigure`, `wide` (more than 3 shown columns → Table view toggle), `linesOf` ("N of M lines" = lines received of `page.total`), `groupOf` (the top line's website date), `cardHeads` (title column + hero column names), `slotted` (a table with any `_open` keeps the chevron's room on every line), `gridCell` (website value formatted; blank when the field was not sent).
- `src/report/segment.ts` (new): a table is one frosted panel. The column line is its top, each line a part split by a hairline (no box per line), and the last line or the website total closes it. The total has the stronger hairline.
- `src/report/Rows.tsx`: `RowCard` takes `seg` ("mid" / "last"). Without `seg` (entry lines in `EntryBody`) it keeps the old card box. The total has a muted caption title, a softer figure with the same font metrics, and the chevron slot. `TableHead` / `TableFoot` moved to `TableParts.tsx`. There is a new `-title` testID.
- `src/report/TableParts.tsx` (new): `TableHead` holds the name, "N of M lines" (`table-…-total`), the "Table view" pill (`table-…-table-view`), Recent First, search, and the column line / grid head (`table-…-columns`). An empty table gets `Empty` (`table-…-empty`, `-empty-text`, `-empty-chip-<key>`), with the website note or "Is filter me kuch nahi" plus the active filter chips. `TableFoot` has a quiet small spinner (`table-…-loading`) and Show more.
- `src/report/Grid.tsx` (new): Table view. `GridRow` (`grid-<id>`, cells `-c<j>`) and `GridHead`. The first column is frozen at 120 px. The other cells slide on one shared `x` per table (reanimated `makeMutable`) through an RNGH v3 `usePanGesture` (activeOffsetX ±10, failOffsetY ±12). A sideways drag is not a tap (350 ms guard).
- `src/report/Sticky.tsx` (new, replaces Stuck): table name, "N of M lines", Table view pill (`report-sticky-table-view`), pinned date group (`report-sticky-group`) and column names (`report-sticky-columns`, Table view head included). It reads `src/report/pin.ts`, a tiny external store, so only the sticky head redraws on scroll.
- `src/report/keepToggle.ts` (new): the switch between cards and Table view keeps the line under the sticky head (top + 72 px) at the same screen y.
- `src/report/rowTap.ts` (new): the shared Phase 66 tap (open → drill, else facts sheet) for cards and grid lines.
- `src/report/ReportParts.tsx` (new): About, Entities and Skeleton moved out of ReportBody (ReportBody re-exports Skeleton).
- `ReportBody.tsx`:
  - items carry `tb`, `last` and `alone`;
  - the separator is 0 inside a panel;
  - `grid` state with `extraData`;
  - `getItemType` is split by grid; there is one `x` per table;
  - `Sticky` is fed by `pin`.
  - ReportBody 366 → 283 lines; Rows 145 → 62 lines.
- Mistake made and fixed this phase: `git checkout src/report/ReportScreen.tsx` reverted the uncommitted Phase 66 change. It was restored by hand to `useMakeDrill(props.depth, listed)`, and the file is again 205 lines. Phases 64–66 are not committed in git (HEAD 5fc66bed), so NEVER use git checkout/restore on mobile files.

## Test side
- `scripts/verify/check67.py`, 14 checks:
  - alignment over 21 registers in cards and Table view;
  - Table view values;
  - toggle keeps place both ways;
  - frozen column; drag not a tap;
  - sticky names, group and lines;
  - panel parts; ink colour; quiet total;
  - the empty states; no writes.
- `scripts/p67/fps67.mjs`: Audit Trail paging (offset pages from the recorded first page). It measures place kept, heads, fps with 2,000 lines at 1× and 4×, and heap after 5,000 lines. `WEB=/tmp/dharm-web` runs on the web export (`npx expo export -p web --output-dir /tmp/dharm-web`, served on :8767).
- `scripts/p67/prof67.mjs`: CPU profile helper.
- `scripts/p67/shots67.mjs before|after` → `reports-check/audit67/{before,after}/`.
- `tests/unit/p67.test.ts`: 8 tests.

## Known / deferred
- The website sends no group rows, subtotal rows, column tones or per-table empty text (WEBSITE-FINAL P67-1…5). The pinned group is therefore the top line's date (interpreted).
- The dev-preview fps at 4× is below the web-export figure (FlashList's own ViewHolderCollection rendering in dev React). Q-1000 is metered on the web export.
- `p59-nav-safety` still fails by design (Phase 65 facts sheet over Back). It is the tester's check and was left alone.
- Live parts are pending (`/version` 404): Bank Book with a real bank choice, live values, and phones `[]` / pins `[]`.

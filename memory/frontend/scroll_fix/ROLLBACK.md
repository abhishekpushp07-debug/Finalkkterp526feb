# Scroll Fix — Rollback Instructions
# PATH: /app/memory/frontend/scroll_fix/ROLLBACK.md

## Stage 3 rollback
Revert Layout.js:
- Line 308: `app-shell flex flex-col overflow-hidden` → `min-h-screen`
- Line 519: `flex-1 overflow-y-auto scroll-owner` → `min-h-screen` + `style={{ overflowX:'hidden', WebkitOverflowScrolling:'touch' }}`

## Stage 4 rollback
Revert:
- `index.css`: Remove `.app-shell` and `.scroll-owner` blocks
- `Layout.js`: `app-shell` class → `h-[100dvh]` (or back to `min-h-screen` for full S3 revert)
- `Layout.js`: `scroll-owner` class → `overscroll-contain` + inline `WebkitOverflowScrolling`
- `LoginPage.js`: Remove `paddingBottom`, `touchAction`, second `minHeight` entries

## Full revert (S1-S4)
Use Emergent platform "Rollback" to checkpoint before Stage 1.
ScrollDebugBanner.js can be deleted (debug-only, gated behind `?debugScroll=1`).

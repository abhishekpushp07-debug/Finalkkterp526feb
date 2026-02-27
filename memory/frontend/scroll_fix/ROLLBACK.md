# Scroll Fix — Rollback Instructions
# PATH: /app/memory/frontend/scroll_fix/ROLLBACK.md

## Stage 5 rollback
Revert LoginPage.js:
- Mobile: Restore `minHeight: '100dvh'` + `overflowY: 'auto'` + `justifyContent: 'center'` on outer div
- Mobile: Remove scroll-owner div + centering wrapper div
- Desktop: Restore `minHeight: '100vh'` + `overflowY: 'auto'` on outer div
- Desktop: Remove `data-scroll-owner`, `overflowY: auto`, `minHeight: 0` from right column

## Stage 4 rollback
- `index.css`: Remove `.app-shell` and `.scroll-owner` blocks
- `Layout.js`: `app-shell` → `h-[100dvh]`; `scroll-owner` → `overscroll-contain` + inline WebkitOverflowScrolling
- `LoginPage.js`: Remove `paddingBottom`, `touchAction` entries

## Stage 3 rollback
- `Layout.js` line 308: `app-shell flex flex-col overflow-hidden` → `min-h-screen`
- `Layout.js` line 519: `flex-1 overflow-y-auto scroll-owner` → `min-h-screen` + `style={{ overflowX:'hidden' }}`

## Full revert (S1-S5)
Use Emergent platform "Rollback" to checkpoint before Stage 1.

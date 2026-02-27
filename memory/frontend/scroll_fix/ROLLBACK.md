# Scroll Fix — Rollback Instructions

## Stage 6 rollback (Overlay guard)
- `index.css`: Remove `[data-scroll-owner] { overflow-y: auto !important }` block

## Stage 4B rollback (Login scroll fix)
- `LoginPage.js`: Mobile outer → `minHeight:'100dvh'`, `overflowY:'auto'`, `justifyContent:'center'`; remove scroll-owner + centering wrapper
- `LoginPage.js`: Desktop outer → `minHeight:'100vh'`, `overflowY:'auto'`; remove `data-scroll-owner` from right column

## Stage 4 rollback (Mobile hardening CSS)
- `index.css`: Remove `.app-shell` and `.scroll-owner` blocks
- `Layout.js`: `app-shell` → `h-[100dvh]`; `scroll-owner` → `overscroll-contain` + inline WebkitOverflowScrolling

## Stage 3 rollback (Single scroll owner)
- `Layout.js` line 308: `app-shell flex flex-col overflow-hidden` → `min-h-screen`
- `Layout.js` line 519: `flex-1 overflow-y-auto scroll-owner` → `min-h-screen` + `style={{ overflowX:'hidden' }}`

## Full revert (S1-S6)
Use Emergent platform "Rollback" to checkpoint before Stage 1.

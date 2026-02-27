# Scroll Fix — Rollback Instructions

## FREEZE NOTE (Stage 7)
Scroll system is FROZEN after Stage 7 final regression pack.
All 13 tests PASS across login, dashboard, challans, bills, daily kharch.
No changes to scroll system without new binder + regression pack.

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

## Stage 1-2 rollback (Debug banner)
- Delete `ScrollDebugBanner.js`; remove import + mount from `App.js`

## Full revert (S1-S7)
Use Emergent platform "Rollback" to checkpoint before Stage 1.

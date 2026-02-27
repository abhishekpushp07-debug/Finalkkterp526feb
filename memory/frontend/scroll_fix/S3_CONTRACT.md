# Stage 3 — Single Scroll Owner Fix Contract
# PATH: /app/memory/frontend/scroll_fix/S3_CONTRACT.md

## What clamp was found

### Layout.js (Dashboard shell) — THE ROOT CAUSE
| Line | Code | Problem |
|------|------|---------|
| 308 | `<div className="min-h-screen">` | Root wrapper uses `min-height: 100vh`. Content never exceeds viewport because children match viewport height. Body scrollHeight == clientHeight == viewport. |
| 519 | `<main className="lg:ml-72 min-h-screen pt-16 lg:pt-0" style={{ overflowX:'hidden' }}>` | Main also has `min-h-screen` (100vh min) but NO `overflow-y: auto`. Content beyond viewport is clipped, not scrollable. |

### Result: Zero scrollable elements existed. All content was clamped to exactly viewport height.

## Fix applied

### Root wrapper (Layout.js line 308)
```
BEFORE: <div className="min-h-screen" style={{ background: '...' }}>
AFTER:  <div className="h-[100dvh] flex flex-col overflow-hidden" style={{ background: '...' }}>
```
- `h-[100dvh]` — exact viewport height (dvh = dynamic viewport height, handles mobile address bar)
- `flex flex-col` — flex column layout so main can use `flex-1`
- `overflow-hidden` — shell itself doesn't scroll; child does

### Main element (Layout.js line 519)
```
BEFORE: <main className="lg:ml-72 min-h-screen pt-16 lg:pt-0" style={{ overflowX:'hidden', WebkitOverflowScrolling:'touch' }}>
AFTER:  <main className="lg:ml-72 flex-1 pt-16 lg:pt-0 overflow-y-auto overscroll-contain"
              data-scroll-owner="true"
              style={{ WebkitOverflowScrolling:'touch' }}>
```
- `flex-1` — fills remaining viewport space after fixed elements
- `overflow-y-auto` — **THE SINGLE SCROLL OWNER**
- `overscroll-contain` — prevents scroll chaining
- `data-scroll-owner="true"` — debug banner detects it
- Removed `min-h-screen` (no longer needed)
- Removed `overflowX: hidden` inline (not needed with overflow-y-auto)

### Login page
- Already had `minHeight: 100dvh` + `overflowY: auto` (mobile)
- Desktop: `minHeight: 100vh` + `overflowY: auto`
- Uses body scroll (not inside Layout shell) — works independently

## New scroll owner spec
- **Element:** `<main data-scroll-owner="true">`
- **Overflow:** `overflow-y: auto`
- **Height:** `flex-1` within `h-[100dvh]` parent
- **Contains:** `<div className="p-4 lg:p-6"><Outlet /></div>`

## Debug banner enhancement
- Added 2-second interval re-capture to detect route changes and lazy-loaded content
- Banner now shows fresh data after login → dashboard navigation

## Proof values (live)
```
C1 div.h-full ovY:scroll h:467 cH:467 sH:2272 scroll:YES   ← sidebar ScrollArea (expected)
C2 main.lg:ml-72 ovY:auto h:800 cH:800 sH:1812 scroll:YES  ← THE SCROLL OWNER
```

Dashboard: scrollHeight=1812 > clientHeight=800 → scrollable
Login mobile: htmlSH=762 > htmlCH=667 → viewport scroll works

## Files modified
1. `frontend/src/components/Layout.js` — Root wrapper + main element (2 edits)
2. `frontend/src/components/ScrollDebugBanner.js` — Added interval re-capture

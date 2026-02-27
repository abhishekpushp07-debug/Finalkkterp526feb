# Stage 2 — Scroll Owner Discovery Contract
# PATH: /app/memory/frontend/scroll_fix/S2_CONTRACT.md

## Purpose
Stage 2 debug-only enhancement. Discovers scroll-owner candidates and overlay chain.
ZERO behavior changes. Gated behind `?debugScroll=1`.

## What changed from Stage 1
ScrollDebugBanner now has 3 sections:

### [BASE] — Same as S1
```
body ovY:{val} pos:{val} | html ovY:{val} | root ovY:{val} pos:{val} rootH:{px} | innerH:{px} docH:{px}
```

### [CANDIDATES] — NEW in S2
Scans for scroll-owner candidates in priority order:
1. `document.body`
2. `#root`
3. Known wrappers: `[data-layout]`, `[data-shell]`, `[data-scroll-owner]`, `main`, `.layout`, `.app-layout`, `.app`, `.container`, `.page`, `.content`, `.main-content`, `.page-content`
4. Broad scan (max 200 elements, stops at 3 scrollable)

For each candidate (top 3 by scrollable + scrollHeight):
```
C{n} {tag}{#id}{.class} ovY:{val} pos:{val} h:{px} cH:{px} sH:{px} scroll:YES|no
```
- `scroll:YES` = scrollHeight > clientHeight AND overflowY in {auto, scroll}

### [ELEMENT-FROM-POINT chain] — NEW in S2
Fires `elementFromPoint(center_x, center_y)` and walks up to 6 parents:
```
E{n} {tag}{#id}{.class} pos:{val} ptr:{val} z:{val} opacity:{val}
```
Detects overlays/blockers by checking pointer-events, z-index, opacity.

## Safety
- Prints ONLY CSS computed values and DOM dimensions
- NO PII: no tokens, no phone, no company name, no API payloads
- `pointerEvents: 'none'` on banner
- Banner hidden during elementFromPoint to avoid self-detection
- No new dependencies
- Gated: zero runtime cost when `?debugScroll=1` absent

## Files modified
1. EDIT: `frontend/src/components/ScrollDebugBanner.js` (rewritten, 157 lines)
2. NO changes to App.js (mount from S1 preserved)

## Key findings from live debug

### Login page (`/login?debugScroll=1`):
```
[CANDIDATES] (3 found, top 3)
  C1 body ovY:auto pos:static h:800 cH:800 sH:800 scroll:no
  C2 div#root ovY:auto pos:static h:800 cH:800 sH:800 scroll:no
  C3 div ovY:auto pos:relative h:800 cH:800 sH:800 scroll:no
[ELEMENT-FROM-POINT chain at center 960,400]
  E0 div pos:relative ptr:auto z:1 opacity:1
  E1 div pos:relative ptr:auto z:auto opacity:1
  E2 div#root pos:static ptr:auto z:auto opacity:1
```

### Dashboard (`/dashboard?debugScroll=1`):
```
[CANDIDATES] (3 found, top 3)
  C1 body ovY:auto pos:static h:800 cH:800 sH:800 scroll:no
  C2 div#root ovY:auto pos:static h:800 cH:800 sH:800 scroll:no
  C3 div ovY:auto pos:relative h:800 cH:800 sH:800 scroll:no
[ELEMENT-FROM-POINT chain at center 960,400]
  E0 div pos:relative ptr:auto z:1 opacity:1
  E1 div pos:relative ptr:auto z:auto opacity:1
  E2 div#root pos:static ptr:auto z:auto opacity:1
```

### Diagnosis
- ALL candidates: `sH == cH == 800 == innerH` → scrollHeight equals clientHeight equals viewport
- ZERO scrollable elements found (`scroll:no` on all)
- No blocking overlay (all pointer-events:auto, opacity:1)
- Root cause: **Content is constrained to exactly viewport height.** A wrapper (likely Layout.js) uses `h-screen` or `height:100vh` with `overflow:hidden`, preventing content from exceeding viewport and creating scroll.

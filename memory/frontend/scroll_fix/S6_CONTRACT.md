# Stage 6 — Overlay + Modal + Nested-Scroll Regression Guard Contract
# PATH: /app/memory/frontend/scroll_fix/S6_CONTRACT.md

## Audit Results

### Overlay/Modal Components Found
| Component | Type | Body scroll lock? | Risk |
|-----------|------|-------------------|------|
| `ReportModal` (custom) | `fixed inset-0 z-10000` | NO — no body manipulation | SAFE |
| `Dialog` (Radix v1.1.15) | Uses `react-remove-scroll` | YES — locks body `overflow` | SAFE (our scroll owner is `<main>`, not body) |
| `Sheet` (Radix) | Same as Dialog | YES — body lock | SAFE (same reason) |
| `Drawer` (vaul v1.1.2) | Own scroll handler | YES — background scale | SAFE (doesn't touch main) |
| Sidebar overlay (Layout.js) | `fixed inset-0 z-40` click-to-close | NO — pure backdrop | SAFE |

### Key finding: NO component manipulates `document.body.style.overflow` directly. Radix's body lock is irrelevant because our scroll owner is `<main data-scroll-owner>`, not `<body>`.

## Defensive CSS added

```css
/* S6: Defensive — scroll owner must NOT be affected by body scroll lock */
[data-scroll-owner] {
  overflow-y: auto !important;
}
```

This ensures that even if a future library adds `overflow: hidden` to an ancestor, the scroll owner keeps scrolling. The `!important` is intentional — it's the nuclear guarantee.

## Test Results (verbatim from test runner)

### Dashboard mobile (375x667) — Sidebar overlay + navigation cycles
```
[1_INITIAL]          sH:3172 cH:667 scrollTop:200 => OK
[6x SIDEBAR TOGGLE]  done (no errors)
[2_AFTER_6x_TOGGLE]  sH:3172 cH:667 scrollTop:200 => OK
[3_CHALLANS]          sH:1445 cH:667 scrollTop:200 => OK
[4_BACK_DASHBOARD]    sH:3172 cH:667 scrollTop:200 => OK
```

### Login mobile (375x667) — scroll owner check
```
Login scroll-owner: count=1 ovY:auto sH:778 cH:635 canScroll:True
scrollTo(100) => scrollTop:100
```

### Desktop navigation cycle (1920x800)
```
[INITIAL]            sH:1812 cH:800 scroll:True scrollTo(300)=>top:300
[BACK_TO_DASHBOARD]  sH:1812 cH:800 scroll:True scrollTo(300)=>top:300
[DASHBOARD_AGAIN]    sH:1812 cH:800 scroll:True scrollTo(300)=>top:300
```

## Summary
- 6x sidebar open/close → scroll OK ✅
- Navigation: Dashboard → Challans → Dashboard → scroll OK ✅
- Login mobile → scroll owner sH:778 > cH:635 ✅
- Desktop → scroll owner sH:1812 > cH:800 ✅
- No nested scroll introduced ✅

## Files modified
1. `frontend/src/index.css` — Added `[data-scroll-owner] { overflow-y: auto !important }` defensive rule

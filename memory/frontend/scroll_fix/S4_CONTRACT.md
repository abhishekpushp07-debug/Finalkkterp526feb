# Stage 4 — Mobile Scroll Hardening Contract
# PATH: /app/memory/frontend/scroll_fix/S4_CONTRACT.md

## What CSS was added

### 1. `.scroll-owner` class (index.css) — applied to `<main data-scroll-owner>`
```css
.scroll-owner {
  -webkit-overflow-scrolling: touch;   /* iOS Safari momentum scrolling */
  overscroll-behavior: contain;         /* prevent scroll chaining to parent */
  touch-action: pan-y;                  /* vertical-only touch, prevent horizontal gesture hijack */
  padding-bottom: env(safe-area-inset-bottom, 0px);  /* iPhone home bar / notch safe area */
}
```

### 2. `.app-shell` class (index.css) — applied to Layout root wrapper
```css
.app-shell {
  height: 100vh;     /* fallback for older browsers without dvh */
  height: 100dvh;    /* dynamic viewport height (handles iOS address bar resize) */
}
```
Replaces `h-[100dvh]` Tailwind utility with progressive-enhancement CSS.

### 3. Login page mobile — safe-area + touch hardening
```js
paddingBottom: 'max(24px, env(safe-area-inset-bottom, 24px))',
touchAction: 'pan-y',
```

### 4. Login page desktop — dvh fallback + safe-area
```js
minHeight: '100vh', minHeight: '100dvh',  // progressive fallback
paddingBottom: 'env(safe-area-inset-bottom, 0px)',
```

## Scroll owner spec
- **Element:** `<main class="scroll-owner" data-scroll-owner="true">`
- **Properties proven via JS inspection:**
  - `overflowY: auto` ✅
  - `overscrollBehavior: contain` ✅
  - `touchAction: pan-y` ✅
  - `paddingBottom: env(safe-area-inset-bottom)` ✅ (0px on non-notched, expands on notched)

## Why it's mobile-safe
| Feature | CSS | What it solves |
|---------|-----|----------------|
| Momentum scroll | `-webkit-overflow-scrolling: touch` | iOS Safari rubber-band momentum |
| Scroll chaining | `overscroll-behavior: contain` | Prevents scroll passing to body when main hits bottom |
| Touch direction | `touch-action: pan-y` | Prevents horizontal swipe from hijacking vertical scroll |
| Notch/home bar | `env(safe-area-inset-bottom)` | Last card visible above iPhone home bar |
| Dynamic viewport | `100vh; 100dvh` (progressive) | iOS address bar show/hide doesn't break layout |
| Keyboard overlap | Login root has `overflowY: auto` + auto-scroll to focused input | Input stays visible when keyboard opens |

## Files modified
1. `frontend/src/index.css` — Added `.app-shell` + `.scroll-owner` classes
2. `frontend/src/components/Layout.js` — Root: `app-shell` class; Main: `scroll-owner` class
3. `frontend/src/pages/LoginPage.js` — Mobile: safe-area + touchAction; Desktop: dvh fallback + safe-area

## No nested scroll introduced
Banner still shows single scroll owner (`main.lg:ml-72 scroll:YES`).
Sidebar `div.h-full` has its own `ovY:scroll` — that's the sidebar ScrollArea (expected, isolated).

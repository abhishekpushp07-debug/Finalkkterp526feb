# Stage 4B — Login Mobile Scroll Fix Contract
# PATH: /app/memory/frontend/scroll_fix/S4B_CONTRACT.md

## Root Cause

**File:** `frontend/src/pages/LoginPage.js`  
**Route:** `/login` → `<PublicRoute><LoginPage /></PublicRoute>` — renders OUTSIDE Layout.js shell.

**Clamp (mobile layout, line ~44):**
```jsx
<div data-testid="login-page" style={{
  minHeight: '100dvh',        // ← grows with content, never clamps
  overflowY: 'auto',          // ← relies on body scroll
  justifyContent: 'center',   // ← centers but has no scroll container
}}>
```

**Why it broke:**
- `minHeight: 100dvh` lets the div grow to content size (762px on iPhone SE, 800px on Android 360x800)
- Body scroll only activates if content exceeds viewport
- Android 360x800: content exactly 800px = viewport 800px → `htmlSH == htmlCH == 800` → **ZERO scroll**
- iPhone SE 375x667: content 762px > viewport 667px → only 95px body scroll (barely usable)
- No `data-scroll-owner` existed on login — no dedicated scroll container

## Fix: Option B (replicate Stage 3 shell)

### Mobile Layout
```
BEFORE (body scroll, no scroll-owner):
  <div style="min-height:100dvh; overflow-y:auto; justify-content:center">
    {gradient orbs absolute}
    {logo + form + CTA + footer}
  </div>

AFTER (dedicated scroll-owner):
  <div style="height:100vh; overflow:hidden; flex-column">       ← SHELL (viewport clamp)
    {gradient orbs absolute}                                      ← stays in shell
    <div data-scroll-owner class="scroll-owner"                   ← SCROLL OWNER
         style="flex:1; min-height:0; overflow-y:auto">
      <div style="margin:auto 0">                                 ← centering wrapper
        {logo + form + CTA + footer}
      </div>
    </div>
  </div>
```

Key fixes:
- `height: 100vh` (not minHeight) → shell is exactly viewport height
- `overflow: hidden` on shell → no body scroll leak
- `flex: 1; min-height: 0` → **classic flexbox scroll fix** (without min-height:0, flex children won't shrink below content, blocking overflow-y:auto)
- `margin: auto 0` → vertical centering without `justify-content:center` scroll bug
- `.scroll-owner` class → gets `-webkit-overflow-scrolling:touch`, `overscroll-behavior:contain`, `touch-action:pan-y`, `padding-bottom:env(safe-area-inset-bottom)` from S4 CSS

### Desktop Layout
```
BEFORE: <div style="min-height:100vh; overflow-y:auto; flex-row">
AFTER:  <div style="height:100vh; overflow:hidden; flex-row">
        Right column gets: data-scroll-owner, overflow-y:auto, min-height:0
```

## Live proof values (PREVIEW domain)

| Viewport | scroll-owner | sH | cH | canScroll | scrollTo test |
|----------|-------------|----|----|-----------|--------------|
| iPhone SE 375x667 | `div.scroll-owner` | 778 | 635 | **YES** | `scrollTo(150)→143` |
| Android 360x800 | `div.scroll-owner` | 798 | 768 | **YES** | `scrollTo(150)→30` |
| Keyboard 375x400 | `div.scroll-owner` | 778 | 368 | **YES** | `scrollTop:250 (auto), scrollTo(100)→100` |
| Dashboard (regression) | `main` | 1812 | 800 | **YES** | `scrollTo(500)→500` ✅ |

## Files modified
1. `frontend/src/pages/LoginPage.js` — Mobile: shell + scroll-owner; Desktop: shell + right column scroll-owner

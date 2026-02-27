# Stage 5 — Login Mobile Scroll Fix Contract
# PATH: /app/memory/frontend/scroll_fix/S5_CONTRACT.md

## Root Cause

**File:** `frontend/src/pages/LoginPage.js`
**Clamp:** Mobile layout outer div used `minHeight: '100dvh'` with `overflowY: 'auto'`.

This made the login div GROW with content (not clamp). Scroll happened on `body`/`html` level.
On Android 360x800, content fit exactly within viewport → `htmlSH == htmlCH == 800` → **ZERO scroll**.
On iPhone SE 375x667, only 95px of body scroll → barely usable.

**No scroll-owner existed** on the login page because login renders outside Layout.js:
```
Route /login → <PublicRoute><LoginPage /></PublicRoute>  (no Layout shell)
Route /*     → <Layout><main data-scroll-owner>...</main></Layout>
```

## Chosen Fix: Option B (replicate Stage 3 shell)

Login now has its own scroll shell, matching the Layout pattern:

### Mobile Layout
```
BEFORE:
  <div data-testid="login-page" style="min-height:100dvh; overflow-y:auto; justify-content:center">
    {all content}
  </div>

AFTER:
  <div data-testid="login-page" style="height:100vh; overflow:hidden; flex-col">
    {gradient orbs — absolute, stays in shell}
    <div data-scroll-owner="true" class="scroll-owner" style="flex:1; min-height:0; overflow-y:auto">
      <div style="margin:auto 0">  ← centers when short, collapses when tall
        {all content}
      </div>
    </div>
  </div>
```

### Desktop Layout
```
BEFORE:
  <div data-testid="login-page" style="min-height:100vh; overflow-y:auto; flex-row">
    {left brand column}
    {right form column}
  </div>

AFTER:
  <div data-testid="login-page" style="height:100vh; overflow:hidden; flex-row">
    {left brand column}
    <div data-scroll-owner="true" class="scroll-owner" style="overflow-y:auto; min-height:0">
      {right form column content}
    </div>
  </div>
```

### Why this works
- `height: 100vh` (not minHeight) → shell is exactly viewport, prevents body scroll
- `overflow: hidden` on shell → content can't leak
- `flex: 1; min-height: 0` → **classic flexbox fix** — without `min-height:0`, flex children refuse to shrink below content size, preventing overflow-y:auto from activating
- `overflow-y: auto` on scroll owner → scroll when content exceeds
- `margin: auto 0` on content wrapper → centers vertically when content is short, collapses when tall (avoids `justify-content:center` scroll bug)

## Proof values

| Viewport | Before (S4) | After (S5) |
|----------|------------|------------|
| iPhone SE 375x667 | body scroll, 95px | `div.scroll-owner sH:778 cH:635 scroll:YES` |
| Android 360x800 | **ZERO scroll** | `div.scroll-owner sH:798 cH:768 scroll:YES` |
| Keyboard 375x400 | body scroll, input visible | `div.scroll-owner sH:778 cH:368 scroll:YES, scrollTop:250 (auto)` |
| Dashboard (regression) | unchanged | `main sH:1812 cH:800 scroll:YES, scrollTop:500` ✅ |

## Files modified
1. `frontend/src/pages/LoginPage.js` — Mobile: shell + scroll owner; Desktop: shell + right column scroll owner

# Stage 3 — Rollback Instructions
# PATH: /app/memory/frontend/scroll_fix/ROLLBACK.md

## 1-line rollback

Revert Layout.js to previous state:

```bash
# In Layout.js line 308:
# RESTORE: <div className="min-h-screen" style={{ background: '...' }}>
# In Layout.js line 519-520:
# RESTORE: <main className="lg:ml-72 min-h-screen pt-16 lg:pt-0" style={{ overflowX:'hidden', WebkitOverflowScrolling:'touch' }}>
```

Or use Emergent platform "Rollback" to any checkpoint before Stage 3.

## ScrollDebugBanner
Reverting the banner's interval is optional — it only affects debug mode (`?debugScroll=1`).

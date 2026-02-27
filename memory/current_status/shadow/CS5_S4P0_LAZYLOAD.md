# CS5-S4 P0 — Lazy-Load Debug Panel Approach

## What Changed
Replaced static imports of DebugSpecPanel and specCoverage with dynamic imports guarded by URL query param check.

## Approach
```
const _isDebug = window.location.search includes debugSpec=1 or debugCoverage=1

If _isDebug = false (normal mode):
  LazyDebugSpecPanel = () => null           → plain no-op function, zero overhead
  LazyBuildCoverageReport.fn = null         → import() never called
  → No dynamic import triggered
  → No chunk requested
  → No debug code executes

If _isDebug = true (debug mode):
  LazyDebugSpecPanel = React.lazy(() => import('../components/debug/DebugSpecPanel'))
  import('../utils/specCoverage').then(m => LazyBuildCoverageReport.fn = m.buildCoverageReport)
  → Webpack code-splits these into separate async chunks
  → Only loaded when debug param is present
  → Suspense fallback=null (no UI flash)
```

## Fail-Safe
- `import(...).catch(() => ({ default: () => null }))` — if chunk load fails, renders nothing
- `import(...).catch(() => {})` — specCoverage import failure silently ignored
- App continues normally in all failure cases

## toMoney Guard (P0)
- `toMoney()` exists ONLY in `frontend/src/utils/specCoverage.js`
- Used ONLY inside `buildCoverageReport()` for debug panel row spot-checks
- NEVER imported or used in production UI rendering code
- Frontend totals are displayed via `formatCurrency()` from services/api — completely separate path

## Bundle Impact
- Normal mode: 0 bytes of debug code in render path
- Debug mode: ~15KB of debug code loaded async on demand
- No new dependencies, no package.json changes

## Date
2026-02-27

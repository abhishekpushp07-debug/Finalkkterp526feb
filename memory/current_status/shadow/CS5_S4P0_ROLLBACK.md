# CS5-S4 P0 Rollback

## 1-Step Revert
Replace the lazy-load lines in CompanyReportPage.js back to static imports:

```diff
- import React, { useState, useEffect, useCallback, useRef, Suspense, lazy } from 'react';
+ import React, { useState, useEffect, useCallback, useRef } from 'react';

- const _isDebug = ...;
- const LazyDebugSpecPanel = _isDebug ? lazy(...) : () => null;
- const LazyBuildCoverageReport = { fn: null };
- if (_isDebug) { import(...) }
+ import DebugSpecPanel from '../components/debug/DebugSpecPanel';
+ import { buildCoverageReport } from '../utils/specCoverage';

- <Suspense fallback={null}><LazyDebugSpecPanel .../></Suspense>
+ <DebugSpecPanel .../>

- if (!LazyBuildCoverageReport.fn) { ... return; }
- const report = LazyBuildCoverageReport.fn({ ... });
+ const report = buildCoverageReport({ ... });
```

## Date
2026-02-27

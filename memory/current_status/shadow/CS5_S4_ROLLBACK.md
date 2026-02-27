# CS5-S4 Rollback

## 1-Step Rollback
**Option A (Instant, zero risk):** Don't add `?debugCoverage=1` or `?debugSpec=1` to URL. Panel never renders, coverage never computes. Zero overhead.

**Option B (Code removal):**
1. In `CompanyReportPage.js`:
   - Remove `import { buildCoverageReport } from '../utils/specCoverage';`
   - Remove `const rawMetaRef = useRef(null);`
   - Remove `rawMetaRef.current = { ... };` line in fetchData
   - Remove `debugCoverage` const, `coverageReport` state, and the useEffect block
   - Remove `<CoverageGuardPanel ... />` render block
   - Remove `CoverageGuardPanel` component definition (inline, ~80 lines before CompanyReportPage)
   - Remove `useRef` from React import if no longer used
2. Delete `frontend/src/utils/specCoverage.js`

## No Backend Changes
CS5-S4 is 100% frontend. No flags changed. No API changes. No DB changes.

## Date
2026-02-27

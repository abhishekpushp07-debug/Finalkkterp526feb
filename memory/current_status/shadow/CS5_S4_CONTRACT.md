# CS5-S4 — Spec Coverage Guard Contract

## Intention
Add a debug-only Spec Coverage Guard that checks:
- Registry spec fields vs API response fields (totals + per-row)
- Types/coercion (null/0/0.0/string) without crashing
- Missing/extra fields reporting
- Per-row spot-checks (first 2 rows + office row)

## Hard Rules (Enforced)
- R1: ZERO formula changes. compute_partb_site_table() untouched.
- R2: No breaking changes to existing routes/contracts.
- R3: Debug-only: Code runs ONLY if ?debugCoverage=1 or ?debugSpec=1.
- R4: No new dependencies. Zero package.json changes.
- R5: Non-blocking: Registry fail → LOCAL_DEFAULT_SPEC fallback (from CS5-S3).
- R6: No extra API calls. Normal mode: 0 overhead. Debug mode: 0 extra network calls (uses existing data).
- R7: Tenant isolation via existing tenant-keyed cache (CS5-S3).

## Type Policy
toMoney(x) coercer:
- null/undefined/"" → 0.0
- number → number (pass-through)
- string number → parseFloat
- NaN → 0.0 + record anomaly

## Non-Crash Guarantee
- buildCoverageReport() wrapped in try/catch, returns status='ERROR' on exception
- Component-level useEffect also wrapped in try/catch
- Missing fields → treated as 0.0 for numeric display + warning in panel
- Never throws, never blocks render

## Coverage Check Fields
- company_totals: all 10 money fields from spec + active_sites extra
- site_table: site_id, site_name, is_office + Part-B money fields + transfer_sent/received + counts
- drilldown_fields/drilldown_base: existence check
- meta.perf: time_ms, db_queries existence check

## Panel Sections
1. Spec Source (tenant, source, expected/received version/hash)
2. Response Identifiers (version, active_sites, drilldown)
3. Coverage Summary (expected/observed counts, missing, anomalies)
4. Missing Fields (with tags, truncated to first 10)
5. Extra Fields (not in spec, tagged)
6. Type Anomalies (path, value, type, anomaly type)
7. Row Spot-Check (row0, row1, officeRow — present/numeric/coerced)

## Files Changed
1. **NEW:** `frontend/src/utils/specCoverage.js` (buildCoverageReport, toMoney)
2. **MODIFIED:** `frontend/src/pages/CompanyReportPage.js`
   - Added: useRef import, buildCoverageReport import
   - Added: rawMetaRef to capture version/meta/filters from raw response
   - Added: debugCoverage detection, coverageReport state + useEffect
   - Added: CoverageGuardPanel inline component (before CompanyReportPage)
   - Added: Panel render block (conditional on debugCoverage)

## Acceptance Gates
| Gate | Description | Status |
|------|-------------|--------|
| G1 | No visual change without debug params | PASS |
| G2 | Panel visible with ?debugCoverage=1 | PASS |
| G3 | 3 fallback cases (DISABLED/TIMEOUT/MISMATCH) | PASS |
| G4 | Tenant switch (different cache keys) | PASS |
| G5 | No extra network calls | PASS |
| G6 | No new dependencies | PASS |

## Rollback
1. Remove CoverageGuardPanel component from CompanyReportPage.js
2. Remove debugCoverage/coverageReport state + useEffect
3. Remove rawMetaRef + its capture line in fetchData
4. Delete frontend/src/utils/specCoverage.js
5. Remove buildCoverageReport import
Or: simply never add ?debugCoverage=1 to URL (zero impact)

## Date
2026-02-27

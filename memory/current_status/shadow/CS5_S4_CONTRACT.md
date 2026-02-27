# CS5-S4 — Debug Spec Preview Panel Contract

## Goal
Build a **debug-only** governance surface for "Current Status" spec changes.
Visible ONLY with `?debugSpec=1`. Zero production impact.

## What the Panel Does
1. Shows what spec is in effect (LOCAL vs REGISTRY)
2. Lets admin paste a "proposed spec JSON"
3. Computes hash/version using WebCrypto SHA-256
4. Produces strict diff + **SAFE/BREAKING/INVALID** classification
5. **Never** alters real UI rendering or real API calls (informational only)

## Hard Rules (Enforced)
- R1: No backend changes
- R2: No new dependencies (zero package.json modifications)
- R3: No user-visible change without `?debugSpec=1`
- R4: Never blocks Current Status data fetch
- R5: Does NOT change Current Status UI logic
- R6: All flags remain DISABLED
- R7: Multi-tenant safe (z-index panel, tenant-keyed cache from CS5-S3)
- R8: Proof artifacts provided

## Files Changed
1. **NEW:** `frontend/src/components/debug/DebugSpecPanel.js`
   - stableStringify(): Recursive key-sorted JSON serialization
   - sha256Hex(): WebCrypto-based hash (no deps)
   - validateSpecShape(): Checks required fields (spec_version, card.title, fields, sections)
   - diffSpec(): Compares old vs new spec (added/removed fields, drilldown keys, path-level diff)
   - classifyChange(): SAFE/BREAKING/INVALID classification with reasons
   - Panel UI: Identity section, Simulation input, Output section

2. **MODIFIED:** `frontend/src/pages/CompanyReportPage.js`
   - Import DebugSpecPanel
   - Detect `?debugSpec=1` query param
   - Compute effectiveSpec/effectiveSource from tenant cache
   - Render panel conditionally (debug mode only)

## Classification Rules
- **BREAKING**: removedFields, removedDrilldownKeys, identity path changes (.key, .id), inconsistent version+hash
- **SAFE**: Only additions, label/icon/theme changes, no removals
- **INVALID**: Missing required fields (spec_version, card, fields, sections)

## Rollback
1. Remove `import DebugSpecPanel` from CompanyReportPage.js
2. Remove the `{debugSpec && <DebugSpecPanel ... />}` render block
3. Delete `frontend/src/components/debug/DebugSpecPanel.js`
4. Or simply: never add `?debugSpec=1` to URL (zero impact without param)

## Date
2026-02-27

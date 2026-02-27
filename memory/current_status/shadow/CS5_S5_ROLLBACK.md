# CS5-S5 Rollback

## 1-Step Revert
Remove CS5-S5 additions from `frontend/src/components/debug/DebugSpecPanel.js`:

1. Remove constants: CANONICAL_KEYS, ALLOWED_SECTIONS, ACTIONS, VERSION_BUMPS
2. Remove functions: validateChangeRequest(), classifyChangeRequest(), STEPS mapping
3. Remove CR state variables (crAction, crFieldKey, etc.)
4. Remove handlers: handleGenerateCR(), handlePasteCR(), handleCopyJSON()
5. Remove Section D and Section E JSX blocks
6. Remove CRSteps component
7. Remove NEEDS_NEW_VERSION from badge style map

Or: Simply never add ?debugSpec=1 to URL — zero impact without param.

## No Backend Changes
CS5-S5 is 100% frontend, debug-only. No flags changed.

## Date
2026-02-27

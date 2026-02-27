# CS5-S2 — Shadow Registry Consumption Contract

## Intent
Frontend consumes the UI Registry endpoint non-blockingly with strict fallback.
Zero visible UI change. Zero formula change. Zero new dependencies.

## Invariants
1. Data fetch (`current_status_v1` / `summary_v1`) is NEVER blocked by registry fetch
2. Registry fetch failure (timeout, error, DISABLED flag) → silent fallback to LOCAL_DEFAULT_SPEC
3. UI renders identically whether registry is used or not (S2 = parity stage)
4. No new dependencies added
5. One network call per session (module-level cache)

## Fallback Rules
- `fetchRegistrySafe()` fires non-blocking (fire-and-forget) on component mount
- AbortController with 800ms timeout
- If response has `.error` key or no `.effective_spec` → fallback
- If fetch throws (network, timeout, abort) → fallback
- Fallback = use `LOCAL_DEFAULT_SPEC` (hardcoded, matches current UI exactly)
- Never throws, never crashes, never blocks

## Timeout
- 800ms max (`REGISTRY_TIMEOUT_MS = 800`)
- Uses `AbortController` + `setTimeout` → `ctrl.abort()`

## Caching
- Module-level `_registryCache` variable (null initially)
- Set once on first successful fetch → reused for entire session
- NOT stored in localStorage (avoids stale contract issues)
- One network call per session guaranteed

## Debug Behavior
- URL param `?debugRegistry=1` activates tiny debug indicator
- Shows: `registry_used:true/false hash:<first 15 chars> fetch_ms:<ms> src:<source>`
- Without param: ZERO extra DOM, zero visible change
- Debug div: 9px monospace, #94a3b8 color, data-testid="registry-debug"

## Files Changed
1. `frontend/src/pages/CompanyReportPage.js`
   - Added: REGISTRY_ENDPOINT, REGISTRY_TIMEOUT_MS constants
   - Added: LOCAL_DEFAULT_SPEC (hardcoded fallback matching current UI)
   - Added: _registryCache, _registryMeta module-level variables
   - Added: fetchRegistrySafe() async function (non-blocking, cached)
   - Added: useEffect for fire-and-forget registry fetch
   - Added: registryDebug state + conditional debug indicator in render

## Rollback
1. Backend: FF_DASH_CURRENT_STATUS_REGISTRY_V1 already DISABLED (default)
2. Frontend: Registry fetch returns DISABLED → uses LOCAL_DEFAULT_SPEC → identical UI

## Date
2026-02-27

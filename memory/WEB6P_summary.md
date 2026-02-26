# WEB6P — Web Frontend Request Polish: Summary

**Date:** 2026-02-26
**Status:** COMPLETE
**Testing:** 10/10 PASS (iteration_61) + live burst proof

---

## What Was Done

### TASK A: Global Concurrency Limiter (MAX_CONCURRENT = 4)

| Metric | Before | After |
|--------|--------|-------|
| Max parallel requests | Unlimited (browser default ~6) | **4** (hard cap) |
| 8-request burst wall time | 487ms | 990ms (2 batches) |
| Server instantaneous load | 8x | 4x (50% reduction) |
| Queue mechanism | None | FIFO with write priority |

**Implementation:** `requestManager.js` — central FIFO queue. Writes (`POST/PUT/DELETE`) get priority over reads (`GET`). When inflight hits 4, new requests enqueue and drain as slots free up.

**Proof:** `WEB6P_before_waterfall.png` vs `WEB6P_after_waterfall.png`

### TASK B: Abort/Cancel on Route + Filter Change

- **Route change:** `Layout.js` creates a `page` cancel group. On navigation, all `GET` requests in the group are aborted via `AbortController.abort()`.
- **Proof:** 4 slow requests (2s each) fired on Dashboard → user navigates to Bills → all 4 cancelled instantly. `GROUP_CANCEL aborted=6` in RM log.
- **Auto-tagging:** All `GET` requests through `managedAxios` and `api.js` are automatically tagged with the `page` cancel group — zero per-component boilerplate.

### TASK C: In-Flight GET Deduplication

When the same `GET URL + params` is already in-flight, the second call reuses the existing Promise. Only one network request is sent; both callers get the same response.

**Key:** `dedupeKey = GET:${url}|${sortedParamsJSON}`

### TASK D: Debounce ≥300ms

| Component | Before | After |
|-----------|--------|-------|
| SmartItemSelector | 200ms | **300ms** |
| SmartSupplierSelector | 200ms | **300ms** |
| SmartPartySelector | 200ms | **300ms** |
| SmartVehicleSelector | 200ms | **300ms** |
| SearchableSelect (server) | 250ms | **300ms** |

---

## Files Changed

| File | Change |
|------|--------|
| `services/requestManager.js` | Concurrency limiter, queue, dedupe, cancel groups, telemetry ring |
| `services/managedAxios.js` | Drop-in axios replacement, auto-tags GETs with page cancel group |
| `services/api.js` | Centralized API layer migrated to managed wrapper |
| `components/Layout.js` | Route-change cancel group lifecycle |
| `components/SmartSelectors.js` | Debounce 200→300ms (4 selectors) |
| `components/SearchableSelect.js` | Debounce 250→300ms |
| 65 page/component files | `import axios from 'axios'` → `import axios from '../services/managedAxios'` |

---

## Proof Artifacts

| Artifact | Location |
|----------|----------|
| Before waterfall | `/app/memory/WEB6P_before_waterfall.png` |
| After waterfall | `/app/memory/WEB6P_after_waterfall.png` |
| Queue & cancel logs | `/app/memory/WEB6P_queue_logs.txt` |
| This summary | `/app/memory/WEB6P_summary.md` |
| Test report | `/app/test_reports/iteration_61.json` (10/10 PASS) |

---

## Telemetry

The `requestManager.js` maintains a 200-event ring buffer accessible via:
```js
import { getLogRing, getQueueStats } from './services/requestManager';
// or from browser console:
window.__rmStats()
```

Event types: `FIRE`, `ENQUEUE`, `DEQUEUE`, `COMPLETE`, `DEDUPE_HIT`, `GROUP_CREATE`, `GROUP_CANCEL`, `DEBOUNCE_FIRE`

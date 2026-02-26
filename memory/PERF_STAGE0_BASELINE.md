# Stage 0 — Baseline & Bottleneck Map
**Date:** 2026-02-26
**Test Environment:** Emergent Preview (Kubernetes Pod)
**Build:** craco build (production mode)

---

## A) Top 10 Pages — Frontend Baseline (p50/p95)

### Warm Navigation (SPA route change, assets cached)
| Page | Shell(p95) | Data(p95) | LCP | INP | CLS | Main Blocker |
|---|---|---|---|---|---|---|
| Dashboard | 306ms | 1730ms | ~1.7s | <100ms | 0.005 | recharts chunk (116KB gz) + 3 API calls |
| Inventory | 379ms | 1481ms | ~1.5s | <100ms | 0.000 | heavier page component |
| Challans | 245ms | 1456ms | ~1.5s | <100ms | 0.000 | API response |
| Bills | 231ms | 1426ms | ~1.4s | <100ms | 0.000 | API response |
| Payments | 247ms | 1390ms | ~1.4s | <100ms | 0.000 | API response |
| Expenses | 239ms | 1314ms | ~1.3s | <100ms | 0.000 | API response |
| Salary | 225ms | 1310ms | ~1.3s | <100ms | 0.000 | API response |
| Ledgers | 231ms | 1305ms | ~1.3s | <100ms | 0.000 | API response |
| Reports | 220ms | 1307ms | ~1.3s | <100ms | 0.000 | API response |
| CompanyReport | 227ms | 1297ms | ~1.3s | <100ms | 0.002 | API response |

### Cold Load (first visit, full download)
| Asset | Raw | Gzip | Impact |
|---|---|---|---|
| main.js (always loaded) | 552KB | 162KB | Initial paint blocker |
| chunk 2428 (recharts+redux) | 402KB | 116KB | Dashboard-only, loaded on demand |
| chunk 6861 | 138KB | 26KB | Loaded on demand |
| Total JS (114 chunks) | 3687KB | 1026KB | Only main.js + route chunk loaded per page |

**Login page cold load:** FCP=348ms, full load=875ms (no throttle)

---

## B) Top 20 Endpoints — Backend Baseline (3 runs each)

| API | Min | P50 | P95 | Payload | Blocker |
|---|---|---|---|---|---|
| /api/dashboard/stats | 103ms | 108ms | 178ms | 404B | None |
| /api/bills | 171ms | 177ms | 197ms | 2951B | None |
| /api/challans | 96ms | 103ms | 358ms | 1072B | Cold query spike |
| /api/ledgers/all | 106ms | 193ms | 316ms | 28B | None |
| /api/checking/pending | 102ms | 122ms | 145ms | 5529B | Largest payload |
| /api/payments | 92ms | 140ms | 168ms | 894B | None |
| /api/reports/dues-summary | 118ms | 161ms | 192ms | 268B | None |
| /api/parties | 100ms | 115ms | 167ms | 581B | None |
| /api/sites | 98ms | 108ms | 168ms | 807B | None |
| /api/expenses | 107ms | 124ms | 129ms | 55B | None |
| /api/salary/entries | 97ms | 129ms | 130ms | 43B | None |
| /api/inventory/dashboard | 118ms | 119ms | 128ms | 2740B | None |
| /api/projects | 112ms | 124ms | 151ms | 342B | None |
| /api/bank-accounts | 106ms | 121ms | 146ms | 15B | None |
| /api/reports/bill-register | 91ms | 115ms | 143ms | 3423B | None |
| /api/reports/payment-register | 102ms | 118ms | 135ms | 830B | None |
| /api/reports/expense-register | 128ms | 139ms | 149ms | 56B | None |
| /api/reports/site-profit | 92ms | 109ms | 129ms | 335B | None |
| /api/items | 95ms | 105ms | 116ms | 377B | None |
| /api/inventory/stock | 106ms | 111ms | 129ms | 520B | None |

---

## C) Proof Artifacts

1. **Backend Perf Middleware:** ACTIVE — logs `PERF|req_id|method|path|total_ms|resp_bytes|status` per request
2. **Server-Timing Header:** ACTIVE — `Server-Timing: total;dur=Xms` on every /api response
3. **Build Analysis:** 114 code-split chunks, main.js=162KB gzip
4. **Feature Flags:** `perf_v2_shell=ENABLED`, `perf_v2_virtualize_tables=DISABLED`, `perf_v2_api_pagination=DISABLED`
5. **Frontend measurements:** Playwright-based shell/data timing for 10 pages

---

## D) Worst 3 Pages & Worst 5 APIs (First Targets)

### Worst 3 Pages
1. **Dashboard** — Shell 306ms, Data 1730ms — recharts chunk + 3 API calls
2. **Inventory** — Shell 379ms, Data 1481ms — heaviest shell
3. **Challans** — Shell 245ms, Data 1456ms — API spike to 358ms

### Worst 5 APIs
1. **Challans** — p95=358ms (cold query spike)
2. **Ledgers** — p95=316ms
3. **Bills** — p95=197ms
4. **Dashboard Stats** — p95=178ms
5. **Parties** — p95=167ms

---

## E) Key Findings & Bottleneck Analysis

### What's GOOD (already meets SLOs):
- Shell times: ALL pages <400ms (SLO: <1000ms) - PASS
- Data times: ALL pages <2000ms (SLO: <2000ms) - PASS (barely)
- CLS: ALL pages <0.01 (SLO: <0.05) - PASS
- Backend: ALL APIs <400ms p95 (SLO: <400ms) - PASS
- Payloads: ALL <6KB (SLO: <200KB) - PASS
- Code splitting: ALREADY ACTIVE (114 chunks)

### What NEEDS improvement:
1. **main.js at 162KB gzip** — Contains axios, lucide-react, tailwind-merge, radix-ui primitives. Can be reduced by tree-shaking lucide-react icons
2. **Dashboard data time 1730ms** — Close to 2s SLO. recharts (116KB gz) loads on first dashboard visit
3. **No table virtualization** — Long lists (ledger, transactions) will jank on scroll with 500+ rows
4. **No API pagination** — Most list endpoints fetch all rows (/api/parties: 5000 limit, /api/items: 5000 limit)
5. **No request deduplication** — Multiple components may fire same API

### Bottleneck Priority (based on data):
1. FRONTEND: Table virtualization for smooth scroll (Stage 2) — biggest UX win
2. FRONTEND: Reduce main.js size (tree-shake lucide-react)
3. API: Add pagination to unbounded list endpoints (Stage 3)
4. FRONTEND: Dashboard recharts lazy-load optimization

---

## F) SLO Status

| SLO | Target | Current | Status |
|---|---|---|---|
| Shell visible (p95) | <=1.0s | 379ms | PASS |
| Data visible (p95) | <=2.0s | 1730ms | PASS (close) |
| INP | <=200ms | <100ms | PASS |
| CLS | <=0.05 | 0.005 | PASS |
| Core API TTFB (p95) | <=400ms | 358ms | PASS (close) |
| Payload budget (list) | <=200KB | 5.5KB | PASS |
| No unbounded lists | N/A | FAIL | 5000-item limits exist |

---

## G) Recommendation: Next Stage

Proceed to **Stage 1 + Stage 2 combined** because:
- Stage 1 (Shell): Code splitting already done. Focus on reducing main.js size and improving skeleton UX
- Stage 2 (Virtualization): Biggest UX improvement for scroll performance on long lists
- Stage 3 (Pagination): Critical for data safety (R5: No Overfetch rule)

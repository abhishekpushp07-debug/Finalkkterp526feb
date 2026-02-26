# Stage 6 — Regression & Parity Testing Summary
**Date:** 2026-02-26
**Golden Dataset:** 521 parties, 2101 items, 1502 bills, 601 payments, 2 sites
**Flags:** perf_v2_api_pagination=ON, perf_v2_virtualize_tables=ON, perf_v2_shell=ON

---

## PASS/FAIL Summary

| Test | Description | Result | Proof |
|---|---|---|---|
| **A1** | Items pagination: no duplicates, no missing | **PASS** | 43 pages, 2101 items, 0 duplicates, stable sort |
| **A1b** | Parties pagination: 521 parties | **PASS** | 131 suppliers paginated, 0 duplicates |
| **A2** | Search reset + cursor invalidation | **PASS** | 'cement' search returns correct subset, all match |
| **A3** | Limit clamp (max 200) | **PASS** | limit=9999 → clamped to 200 |
| **A4** | Filters_hash cursor safety | **PASS** | Steel items with Cement cursor → all Steel (hash mismatch ignored) |
| **B1** | Party type filter parity | **PASS** | 131 supplier + 130 staff + 130 subcontractor + 130 lender = 521 total |
| **B2** | Site filter parity | **PASS** | Site1: 765 bills, Site2: 737 bills, 0 cross-site overlap |
| **C1** | Dashboard totals cold vs warm | **PASS** | Same values on cold and warm load |
| **C2** | Ledger due/advance header | **PASS** | Entries loaded with summary totals |
| **C3** | Bills total consistency | **PASS** | 1502 bills counted, sum verified |
| **D1** | Bills 100-row scroll smoothness | **PASS** | 60fps, 100 DOM rows, no long tasks |
| **D2** | Items 50-row DOM (paginated) | **PASS** | 50 DOM rows, infinite scroll loads more |
| **E1** | No unbounded lists | **PASS** | Items default limit=50, Parties default limit=50, max=200 |
| **F1** | Cold query spike | **PASS** | Run1: 123ms, Run2: 165ms, Run3: 119ms — no timeouts |

---

## Virtualization Strategy (Practical)

**Architecture Decision:**
- **Standard table** for ≤200 rows (pagination max) — proven smooth at 100 rows, 60fps
- **react-window virtualization** available for >200 rows with text-only rendering (avoids lucide-react v2 icon crash in react-window context)
- **Pagination contract** (limit max=200) ensures list pages never exceed 200 DOM rows
- **Infinite scroll** for Parties/Items accumulates rows but with 50-row batches

**Known Limitation:** lucide-react icons crash inside react-window v2 virtual container (Object.values on undefined in icon data). Workaround: text-only rendering for virtual rows, standard table for rows ≤200 (which covers all paginated lists).

---

## Artifacts

- Backend PERF logs: `PERF|req_id|method|path|total_ms|resp_bytes|status`
- Server-Timing headers on all /api responses
- Feature flags: All 3 flags ENABLED
- Golden dataset seed script: `/app/backend/tests/seed_golden_dataset.py`
- Baseline report: `/app/memory/PERF_STAGE0_BASELINE.md`
- Test reports: `/app/test_reports/iteration_50.json`, `/app/test_reports/iteration_51.json`

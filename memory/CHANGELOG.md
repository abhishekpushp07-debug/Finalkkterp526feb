# Changelog

## 2026-02-26 — Performance Optimization Stage 0+2+3

### Stage 0 — Baseline & Bottleneck Map
- Added PerfMiddleware to backend (per-request logging: req_id, method, path, total_ms, resp_bytes, status)
- Added Server-Timing and X-Request-Id headers on all /api responses
- Full baseline measurements for 10 pages + 20 endpoints
- Created comprehensive report: `/app/memory/PERF_STAGE0_BASELINE.md`
- Performance feature flags added: perf_v2_shell, perf_v2_virtualize_tables, perf_v2_api_pagination, perf_v2_cache_dashboard, perf_v2_cache_reports

### Stage 3 — API Pagination (R5 FIX)
- `/api/parties`: Added page, limit, search params (default limit=50, max 200)
- `/api/items`: Added page, limit, search params (default limit=50, max 200)
- Response format: {data, total, page, limit, has_more, pages}
- Frontend: PartiesPage + ItemsPage updated for server-side pagination + debounced search
- Dropdown callers (SimpleReportsPage, InventoryReportsNewPage, MappingsPage, WalletSetupPage) use limit=200
- R5 FAIL (Unbounded Lists) → FIXED

### Stage 2 — Table Virtualization
- Installed react-window v2 (2.2.7)
- ResponsiveTable: uses `List` from react-window for 30+ rows
- Fixed row height (44px), 10-row overscan, sticky header
- Desktop only (mobile card view unchanged)
- Feature flag: perf_v2_virtualize_tables=ENABLED

### Testing
- test_reports/iteration_50.json — 100% PASS (22/22 backend, all frontend pages)
- Backend test: /app/backend/tests/test_pagination_virtualization.py

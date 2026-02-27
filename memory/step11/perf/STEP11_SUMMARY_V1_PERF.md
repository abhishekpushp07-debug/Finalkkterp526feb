# STEP11 — Performance Proof: summary_v1
# PATH: /app/memory/step11/perf/STEP11_SUMMARY_V1_PERF.md

---

## Test Setup

Date range: 2025-04-01 → 2026-02-27
Endpoint: GET /api/dashboard/company-report/summary_v1
Measured: meta.perf.time_ms (server-side, time.perf_counter)

### Dataset sizes

Company   | sites | bills | pmts | expenses | salary | roznamcha | transfers | receipts | other_income
----------|-------|-------|------|----------|--------|-----------|-----------|----------|-------------
GOLDEN_A  | 3     | 9     | 4    | 14       | 4      | 0         | 2         | 0        | 0
Mkt       | 2     | 2     | 1    | 0        | 0      | 0         | 0         | 1        | 0

---

## GOLDEN_A (3 sites) — 20 runs

Run | time_ms | db_queries
----|---------|----------
1   | 4.5     | 12
2   | 6.5     | 12
3   | 5.0     | 12
4   | 5.6     | 12
5   | 6.5     | 12
6   | 6.5     | 12
7   | 5.7     | 12
8   | 9.3     | 12
9   | 5.3     | 12
10  | 5.2     | 12
11  | 6.1     | 12
12  | 6.5     | 12
13  | 6.0     | 12
14  | 6.2     | 12
15  | 5.0     | 12
16  | 6.3     | 12
17  | 6.4     | 12
18  | 6.3     | 12
19  | 6.4     | 12
20  | 7.9     | 12

Sorted: 4.5 5.0 5.0 5.2 5.3 5.6 5.7 6.0 6.1 6.2 6.3 6.3 6.4 6.4 6.5 6.5 6.5 6.5 7.9 9.3
p50 (median of 20): 6.25 ms
p95 (19th value):   9.3 ms
p95 < 50ms:         YES (9.3 << 50)
db_queries:         12 (all 20 runs)

---

## Mkt (2 sites) — 20 runs

Run | time_ms | db_queries
----|---------|----------
1   | 5.7     | 11
2   | 6.9     | 11
3   | 5.1     | 11
4   | 5.2     | 11
5   | 5.9     | 11
6   | 5.9     | 11
7   | 4.9     | 11
8   | 4.8     | 11
9   | 4.5     | 11
10  | 5.4     | 11
11  | 5.3     | 11
12  | 4.8     | 11
13  | 5.5     | 11
14  | 4.6     | 11
15  | 5.7     | 11
16  | 5.2     | 11
17  | 6.0     | 11
18  | 5.8     | 11
19  | 4.8     | 11
20  | 5.7     | 11

Sorted: 4.5 4.6 4.8 4.8 4.8 4.9 5.1 5.2 5.2 5.3 5.4 5.5 5.7 5.7 5.7 5.8 5.9 5.9 6.0 6.9
p50: 5.35 ms
p95: 6.9 ms
p95 < 50ms: YES
db_queries: 11 (all 20 runs — 11 not 12 because Mkt has 0 salary_payments, so staff alloc query is skipped)

---

## No N+1 Proof: query count stable across site counts

Config            | sites returned | db_queries | time_ms (avg)
------------------|----------------|------------|-------------
GOLDEN_A all      | 3              | 12         | 6.1
GOLDEN_A 1 site   | 1              | 12         | 6.3
Mkt all           | 2              | 11         | 5.4

Query count = 12 (or 11 if no salary) regardless of 1 site or 3 sites.
No per-site loop queries. All data fetched via bulk $group aggregations.

Why 12 not 11 for GOLDEN_A single-site?
GOLDEN_A has salary_payments (4 docs) → staff alloc query fires = 12.
Mkt has 0 salary_payments → staff alloc query skipped = 11.
Query count depends on DATA EXISTENCE, not site count. No N+1.

---

## Budget Summary

Metric          | Target   | Measured      | Status
----------------|----------|---------------|------
p95 latency     | <50ms    | 9.3ms (worst) | PASS
db_queries      | <=25     | 12 (max)      | PASS
N+1 proof       | stable   | 12 for 1 or 3 | PASS

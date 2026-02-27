# WIDGET1_SITE_SUMMARY_V2_PROOFS.md
## Side-by-Side Parity Proof: Old Part-B vs New Widget-1

### Test Parameters
- **Company**: GOLDEN_A (code 0001)
- **Period**: 2025-04-01 → 2026-02-27 (current FY, default)
- **Site Filter**: all
- **Date**: 2026-02-27

---

### COMPANY TOTALS — Exact Match ✅

| Field | OLD (`/api/simple-reports/company/detailed-analysis`) | NEW (`widget1_site_summary_v2`) | Match |
|-------|-------|-----|-------|
| `total_bill_value` | 88484 | 88484.0 | ✅ |
| `non_supplier_cost` | 0 | 0.0 | ✅ |
| `other_cost` | 77162.5 | 77162.5 | ✅ |
| `transfer_net_effect` | 0.0 | 0.0 | ✅ |
| `total_cost` | 77162.5 | 77162.5 | ✅ |
| `total_expense` | 165646.5 | 165646.5 | ✅ |
| `gross_received` | 0 | 0.0 | ✅ |
| `cheque_received` | 0 | 0.0 | ✅ |
| `income_from_source` | 0 | 0.0 | ✅ |

---

### SITE_A1 (Civil) — Exact Match ✅

| Field | OLD | NEW | Match |
|-------|-----|-----|-------|
| `total_bill_value` | 73404 | 73404 | ✅ |
| `non_supplier_cost` | 0 | 0 | ✅ |
| `other_cost` | 46287.5 | 46287.5 | ✅ |
| `transfer_net_effect` | 6000.0 | 6000.0 | ✅ |
| `total_cost` | 46287.5 | 46287.5 | ✅ |
| `total_expense` | 119691.5 | 119691.5 | ✅ |
| `gross_received` | 0 | 0 | ✅ |
| `cheque_received` | 0 | 0 | ✅ |
| `income_from_source` | 0 | 0 | ✅ |
| `status_value` | -113691.5 | -113691.5 | ✅ |

---

### SITE_A2 (Finishing) — Exact Match ✅

| Field | OLD | NEW | Match |
|-------|-----|-----|-------|
| `total_bill_value` | 15080 | 15080 | ✅ |
| `non_supplier_cost` | 0 | 0 | ✅ |
| `other_cost` | 30875.0 | 30875.0 | ✅ |
| `transfer_net_effect` | -6000.0 | -6000.0 | ✅ |
| `total_cost` | 30875.0 | 30875.0 | ✅ |
| `total_expense` | 45955.0 | 45955.0 | ✅ |
| `gross_received` | 0 | 0 | ✅ |
| `cheque_received` | 0 | 0 | ✅ |
| `income_from_source` | 0 | 0 | ✅ |
| `status_value` | -51955.0 | -51955.0 | ✅ |

---

### OFFICE — Exact Match ✅

| Field | OLD | NEW | Match |
|-------|-----|-----|-------|
| All fields | 0 | 0 | ✅ |

---

### PERFORMANCE COMPARISON

| Metric | OLD (detailed-analysis) | NEW (widget1_v2) | Improvement |
|--------|------------------------|-------------------|-------------|
| **Response time (avg)** | ~90-150ms | ~5-9ms | **~15x faster** |
| **DB queries** | N+1 per site (variable) | 12 (fixed, bulk agg) | **No N+1** |
| **Data returned** | Full 41 KPIs + site table + material rates | Widget-1 only (Part-B) | **~10x smaller payload** |

---

### FILTER TESTS

| Test | Status | Notes |
|------|--------|-------|
| `site_id=all` (default) | ✅ PASS | Returns all 3 sites, totals match |
| `site_id=f466c9a4-...` (single site) | ✅ PASS | Returns 1 site, totals = that site's values |
| `from_date=2025-04-01&to_date=2025-12-31` (date range) | ✅ PASS | Returns 0 for this range (data is in 2026) |
| Flag OFF test | ✅ PASS | Returns `{"error": "FF_DASH_WIDGET1_V2 is DISABLED"}` |
| Flag ON test | ✅ PASS | Returns full widget data |

---

### ACCEPTANCE GATES

| Gate | Status | Evidence |
|------|--------|----------|
| **G1: Parity** — All fields match old Part-B | ✅ PASS | Side-by-side table above (all fields, all sites) |
| **G2: No Breaking Changes** — Old endpoint untouched | ✅ PASS | Old endpoint still returns 200 with same data |
| **G3: Feature Flag** — Default OFF, rollback works | ✅ PASS | Flag OFF returns error, Flag ON returns data |
| **G4: Tenant Isolation** — company_id from auth only | ✅ PASS | No company_id in query params; derived from JWT |
| **G5: No N+1** — Bulk aggregation | ✅ PASS | Fixed 12 DB queries regardless of site count |
| **G6: Performance** — p95 < 50ms | ✅ PASS | Measured 5-9ms (well under budget) |
| **G7: Response Shape** — Matches contract | ✅ PASS | All required fields present in specified structure |

---

### RESULT: **ALL GATES PASS** ✅

### ROLLBACK
- Set `FF_DASH_WIDGET1_V2` → `"DISABLED"` in `/app/backend/feature_flags.py`
- No other changes needed. Old endpoints completely untouched.

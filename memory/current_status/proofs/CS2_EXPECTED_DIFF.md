# CS2 — Expected Minimal Diff: summary_v1 vs current_status_v1

## Allowed Raw Differences

These fields are EXPECTED to differ between `summary_v1` and `current_status_v1`
raw (un-normalized) responses:

### 1. `version` (MUST differ)
```
summary_v1:         "version": "summary_v1"
current_status_v1:  "version": "current_status_v1"
```
This is the entire purpose of the alias — a renamed identity.

### 2. `meta.alias_of` (additive in current_status_v1 only)
```
summary_v1:         (key absent)
current_status_v1:  "meta": { "alias_of": "summary_v1", ... }
```
Additive field. Does not exist in summary_v1. Provides traceability.

### 3. `meta.computed_at` (MAY differ)
```
summary_v1:         "meta": { "computed_at": "2026-02-27T17:12:14.049966+00:00" }
current_status_v1:  "meta": { "computed_at": "2026-02-27T17:12:14.215023+00:00" }
```
Different timestamps because they are sequential HTTP requests.
Not a data difference — it's wall-clock timing.

### 4. `meta.perf.time_ms` (MAY differ)
```
summary_v1:         "meta": { "perf": { "time_ms": 6.9 } }
current_status_v1:  "meta": { "perf": { "time_ms": 6.2 } }
```
Execution time varies between requests. Not a data difference.

### 5. `meta.perf.db_queries` (SHOULD match)
```
summary_v1:         "meta": { "perf": { "db_queries": 12 } }
current_status_v1:  "meta": { "perf": { "db_queries": 12 } }
```
Same code path → same query count. Observed: always 12.

## NOT Allowed to Differ

Any difference in the following fields = **FAIL**:

| Field | Type | Description |
|-------|------|-------------|
| `filters` | object | Query params echoed back |
| `company_totals` | object | 11 numeric fields (10 monetary + active_sites) |
| `site_table` | array | Per-site rows (16 fields each + counts sub-object) |
| `drilldown_fields` | array | 13 sorted enum strings |
| `drilldown_base` | string | Drilldown API path |

If ANY of these fields differ between the two endpoints for the same
auth + same query params, this is a **data parity failure** and must
be investigated immediately.

**ENFORCEMENT RULE: If any non-meta field diverges → immediate FAIL + rollback (set FF_DASH_CURRENT_STATUS_V1=DISABLED).**

## Verification Method
1. Fetch both endpoints with same token + same params
2. Deep copy both responses
3. Delete `version` and `meta` from both
4. Sort `site_table` by `site_id`
5. Normalize int→float for monetary fields
6. `json.dumps(norm, sort_keys=True, indent=2)`
7. String comparison → must be identical (empty diff)

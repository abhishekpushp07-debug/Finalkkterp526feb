# S10A — Error Contract + Safety

---

## Standard Error JSON

```json
{
  "error_code": "INVALID_FILTER",
  "message": "Invalid date format. Expected YYYY-MM-DD.",
  "request_id": "a1b2c3d4e5f6",
  "retryable": false,
  "hint": "Check the 'from' parameter format."
}
```

## Error Scenarios

### 1. Invalid Filters
| Condition | HTTP | error_code | retryable | Behavior |
|-----------|------|------------|-----------|----------|
| Invalid date format | 422 | INVALID_FILTER | false | FastAPI validation error (automatic) |
| from > to date | 200 | — | — | Returns empty totals (0s), no error |
| Unknown section_id | 404 | SECTION_NOT_FOUND | false | `{"detail": "Unknown section: xyz"}` |

### 2. Missing site_id
| Condition | Behavior |
|-----------|----------|
| site_id not provided | Aggregates across ALL sites (default behavior) |
| site_id = invalid UUID | Returns empty totals (no matching data) |
| site_id = valid but no data | Returns zero totals (correct) |

### 3. Snapshot Unavailable
| Condition | Behavior |
|-----------|----------|
| snapshot_v1 = DISABLED | Live queries used, `snapshot_used: false` |
| snapshot_v1 = ENABLED but no snapshots | Live query fallback, `snapshot_used: false` |
| Snapshot collection missing | Caught by try/except, falls back to live |
| Snapshot data corrupt | Caught by try/except, falls back to live |

### 4. Job Queue Busy
| Condition | HTTP | Behavior |
|-----------|------|----------|
| report_job_v1 = DISABLED | 200 | Returns `{"skipped": true, "reason": "report_job_v1 flag is DISABLED"}` |
| Dedup match (same params) | 200 | Returns existing job `{"dedup": true, "job": {...}}` |
| Job creation fails | 500 | Standard error with request_id + traceback in logs |
| Job execution timeout | — | Job status → "failed", error field set |

### 5. Auth Failures
| Condition | HTTP | Behavior |
|-----------|------|----------|
| No token | 401 | `{"detail": "Not authenticated"}` |
| Invalid token | 401 | `{"detail": "Invalid token"}` |
| User not approved | 401 | `{"detail": "User not found or not approved"}` |

## ERP Stability Guarantee

### No Crash Policy
- All section builders wrapped in try/except with fallback empty data
- Snapshot queries wrapped in try/except with live fallback
- Job operations wrapped in try/except with error captured in job doc
- No unhandled exceptions propagate to crash the process

### Graceful Degradation Chain
```
1. Snapshot available? → Use snapshot (fastest)
2. Snapshot unavailable? → Live query (still fast)
3. Live query slow? → Return data + budget_exceeded in meta (no blocking)
4. Live query fails? → Return partial data + error in meta
5. Auth fails? → Clean 401 with detail
```

### Request Observability
Every response includes `meta.request_id`:
```json
"meta": {
  "request_id": "ee64499720fc",
  "server_time_ms": 3.5,
  "db_time_ms": 3.4,
  "query_count": 4,
  "resp_bytes": 1227
}
```
- request_id logged in PERF middleware → traceable in backend logs
- server_time_ms → total response time
- db_time_ms → database-only time
- query_count → DB round-trips

### ERP Priority
- app-api and erp-api use separate DB connection pools (isolation from STEP 7A)
- Budget warnings logged more aggressively for app-api traffic
- No cross-service impact: app-api cannot exhaust erp-api pool

# S-KPI3 Contract — Backfill Existing Docs for New KPI Schema Fields

## Scope
Admin endpoint to backfill missing `due_date`, `retention_amount` on bills and `security_deposit_amount` on parties. Flag-gated, idempotent, tenant-scoped.

## Changes
| File | Change |
|------|--------|
| `backend/feature_flags.py` | Flag: `FF_KPI_SCHEMA_BACKFILL_V1` (default OFF) |
| `backend/routers/kpi_schema_backfill.py` | Admin endpoint `POST /api/admin/kpi-schema-backfill/run` with dry_run/apply modes |
| `backend/server.py` | Registered `kpi_schema_backfill_router` |

## Endpoint: `POST /api/admin/kpi-schema-backfill/run`
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| mode | str | Y | `dry_run` or `apply` |
| company_id | str | Y | Tenant scope (required for safety) |

## Backfill Rules
| Field | Collection | Rule | Default |
|-------|-----------|------|---------|
| due_date | bills | If null/absent -> set to bill_date | bill_date |
| retention_amount | bills | If absent -> set to 0.0 | 0.0 |
| security_deposit_amount | parties | If absent -> set to 0.0 | 0.0 |

## Safety Features
- Flag-gated (FF_KPI_SCHEMA_BACKFILL_V1)
- Tenant-scoped (company_id required)
- Batched (200 per batch)
- Hard cap (2000 per run)
- Does NOT overwrite existing values
- Logs db_queries + elapsed_ms
- Error handling: stops on error, reports in response

## Results

### Company GOLDEN_A/0001 (d584ffa5...)
| Field | Missing Before | Updated | After |
|-------|---------------|---------|-------|
| bills.due_date | 0 | 0 | 0 missing (seed pre-populated) |
| bills.retention_amount | 0 | 0 | 0 missing (seed pre-populated) |
| parties.security_deposit_amount | 0 | 0 | 0 missing (seed pre-populated) |
| **Total** | **0** | **0** | **0 missing** |

### Company Mkt/5524 (a1a09abb...)
| Field | Missing Before | Updated | After |
|-------|---------------|---------|-------|
| bills.due_date | 1 | 1 | 0 missing |
| bills.retention_amount | 2 | 2 | 0 missing |
| parties.security_deposit_amount | 1 | 1 | 0 missing |
| **Total** | **4** | **4** | **0 missing** |

## Acceptance Gates
| Gate | Result |
|------|--------|
| G1 | PASS -- Flag exists, default OFF |
| G2 | PASS -- Dry-run: correct counts, ZERO writes |
| G3 | PASS -- Apply: only missing fields filled, existing values untouched |
| G4 | PASS -- Idempotent: second run = 0 updates on both companies |
| G5 | PASS -- Tenant-safe: Company 0002 untouched |
| G6 | PASS -- Flag governance: reset to DISABLED after testing |
| G7 | PASS -- Blocked when flag DISABLED |

## Proof Artifacts
All proofs stored in `/app/memory/kpi_schema/proofs/`:
- `S_KPI3_DRY_RUN_0001.json`
- `S_KPI3_DRY_RUN_5524.json`
- `S_KPI3_APPLY_5524.json`
- `S_KPI3_IDEMPOTENCY.json`
- `S_KPI3_TENANT_ISOLATION.json`
- `S_KPI3_FLAG_GOVERNANCE.json`

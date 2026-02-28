# S-KPI2 Contract — Write-Path Support for Pending KPI Schema Fields

## Scope
Add flag-gated write-path support for 3 schema fields on bill and party documents.

## Changes
| File | Change |
|------|--------|
| `backend/feature_flags.py` | 3 new flags: `FF_BILL_DUE_DATE_V1`, `FF_BILL_RETENTION_AMOUNT_V1`, `FF_PARTY_SECURITY_DEPOSIT_V1` (all default OFF) |
| `backend/routers/transactions.py` | Added `retention_amount: float = 0.0` to BillRequest model. Bill create/update: auto-fill due_date when flag ON + persist retention_amount when flag ON |
| `backend/server.py` | Added `security_deposit_amount: float = 0.0` to PartyRequest model. Party create/update: persist security_deposit_amount when flag ON |

## Design Decisions
| Field | Rule | Chosen Option |
|-------|------|---------------|
| due_date | Option 1: if missing + flag ON → set to bill_date (payment_terms=0) | Auto-fill from bill_date |
| retention_amount | Option A: user inputs directly | Direct input, default 0, `>= 0` enforced |
| security_deposit_amount | Manual field on party profile | Direct input, default 0, `>= 0` enforced |

## Flag Behavior Matrix
| Flag | OFF (default) | ON |
|------|---------------|-----|
| FF_BILL_DUE_DATE_V1 | due_date stored as-is from request (may be null) | due_date auto-filled to bill_date if missing |
| FF_BILL_RETENTION_AMOUNT_V1 | retention_amount NOT stored on doc | retention_amount persisted (default 0) |
| FF_PARTY_SECURITY_DEPOSIT_V1 | security_deposit_amount NOT stored on doc | security_deposit_amount persisted (default 0) |

## Backward Compatibility
- Flags OFF = zero behavior change (old payloads work identically)
- New fields in Pydantic models have defaults (0.0) — old clients don't need to send them
- No existing field or formula touched
- grand_total formula unchanged

## Acceptance Gates
| Gate | Result |
|------|--------|
| G1 | PASS — 3 flags exist, all default OFF |
| G2 | PASS — Flags OFF: old payloads work, no new fields in doc |
| G3 | PASS — Flags ON: retention_amount=250 + due_date auto-filled + security_deposit=15000 |
| G4 | PASS — due_date rule: explicit date preserved; missing auto-fills to bill_date |
| G5 | PASS — Smoke: bills list, parties list, KPI pack all work |
| G6 | PASS — Rollback: flip flags OFF |

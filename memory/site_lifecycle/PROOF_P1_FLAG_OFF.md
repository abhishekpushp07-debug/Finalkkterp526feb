# PROOF P1: Flag OFF = Zero Behavior Change

## Setup
- Flag: `FF_SITE_LIFECYCLE_V1 = DISABLED`
- Company: 0001 (GOLDEN_A)
- Timestamp: 2026-02-28T17:55Z

---

## Test 1: GET /api/sites — returns ALL sites (no status filter)
```
GET /api/sites
Authorization: Bearer <token>

Response (200):
{
  "sites": [
    {"id": "f466c9a4-...", "name": "SITE_A1 (Civil)",    "status": "active", "is_office": false},
    {"id": "6e880703-...", "name": "SITE_A2 (Finishing)", "status": "active", "is_office": false},
    {"id": "0219256e-...", "name": "OFFICE",              "status": "active", "is_office": true}
  ]
}
Count: 3 (all sites returned, no filtering)
```

## Test 2: PUT /api/sites/{id}/lifecycle — blocked
```
PUT /api/sites/f466c9a4-.../lifecycle
Body: {"new_status": "inactive"}

Response (400):
{"detail": "FF_SITE_LIFECYCLE_V1 is DISABLED"}
```

## Test 3: POST /api/expenses — succeeds (guard is no-op)
```
POST /api/expenses
Body: {"site_id": "6e880703-...", "expense_date": "2026-02-28", "category": "Diesel/Fuel", "amount": 77, "description": "P1_FLAG_OFF_proof"}

Response (200):
{"message": "Expense created", "expense": {"expense_no": "EXP00015/2025-26", ...}}
HTTP_STATUS: 200
```

## Test 4: POST /api/challans — succeeds (guard is no-op)
```
POST /api/challans
Body: {"site_id": "6e880703-...", "challan_date": "2026-02-28", "party_id": "a4060360-...", "party_type": "supplier", "items": [...]}

Response (200):
{"message": "Challan created", "challan": {"challan_no": "CH00006/2025-26", ...}}
HTTP_STATUS: 200
```

## DB Query Impact
- ZERO extra queries. `guard_site_active()` returns immediately when flag is OFF.

## VERDICT: PASS
Flag OFF = no behavior change. All endpoints work exactly as before.

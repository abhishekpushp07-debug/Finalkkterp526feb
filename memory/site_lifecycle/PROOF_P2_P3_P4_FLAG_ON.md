# PROOF P2, P3, P4: Flag ON

## Setup
- Flag: `FF_SITE_LIFECYCLE_V1 = ENABLED`
- Company: 0001 (GOLDEN_A)
- Test site: SITE_A1 (Civil) — `f466c9a4-36bd-5f50-b8a5-2d52f20cab57`

---

## P2: Inactive Site Write Blocks

### Step: Deactivate SITE_A1
```
PUT /api/sites/f466c9a4-.../lifecycle
Body: {"new_status": "inactive", "reason": "P2 proof test"}
Timestamp: 2026-02-28T17:56:24Z

Response (200):
{"message": "Site status changed to 'inactive'", "site_id": "f466c9a4-...", "previous_status": "active", "new_status": "inactive"}
```

### Endpoint 1: POST /api/bills → 409
```
POST /api/bills
Body: {"site_id": "f466c9a4-...", "bill_date": "2026-02-28", "bill_type": "purchase", ...}
Timestamp: 2026-02-28T17:56:24Z

Response (409):
{
  "detail": {
    "code": "SITE_INACTIVE",
    "message": "Site 'SITE_A1 (Civil)' is inactive. New transactions are blocked.",
    "site_id": "f466c9a4-36bd-5f50-b8a5-2d52f20cab57",
    "site_status": "inactive"
  }
}
HTTP_STATUS: 409
```

### Endpoint 2: POST /api/payments → 409
```
POST /api/payments
Body: {"site_id": "f466c9a4-...", "payment_date": "2026-02-28", "party_id": "a4060360-...", "amount": 50, "mode": "cash", "payment_type": "debit"}
Timestamp: 2026-02-28T17:56:24Z

Response (409):
{
  "detail": {
    "code": "SITE_INACTIVE",
    "message": "Site 'SITE_A1 (Civil)' is inactive. New transactions are blocked.",
    "site_id": "f466c9a4-36bd-5f50-b8a5-2d52f20cab57",
    "site_status": "inactive"
  }
}
HTTP_STATUS: 409
```

### Endpoint 3: POST /api/expenses → 409
```
POST /api/expenses
Body: {"site_id": "f466c9a4-...", "expense_date": "2026-02-28", "category": "Diesel/Fuel", "amount": 100}
Timestamp: 2026-02-28T17:56:24Z

Response (409):
{
  "detail": {
    "code": "SITE_INACTIVE",
    "message": "Site 'SITE_A1 (Civil)' is inactive. New transactions are blocked.",
    "site_id": "f466c9a4-36bd-5f50-b8a5-2d52f20cab57",
    "site_status": "inactive"
  }
}
HTTP_STATUS: 409
```

### Error Schema Stability
All 3 responses have identical structure:
- `detail.code`: "SITE_INACTIVE" (stable enum)
- `detail.message`: includes site name (stable format)
- `detail.site_id`: UUID (stable)
- `detail.site_status`: "inactive" (stable)

### P2 VERDICT: PASS

---

## P3: Historical Access Still Works

### Bills for inactive SITE_A1
```
GET /api/bills?site_id=f466c9a4-...
Timestamp: 2026-02-28T17:56:45Z

Response (200):
Bills: 10 | total=10
  BILL00005/2025-26  2026-02-28   50.0 INR
  BILL00004/2025-26  2026-02-28  100.0 INR
  BILL00003/2025-26  2026-02-28 2000.0 INR
  ... (7 more)
```

### Expenses for inactive SITE_A1
```
GET /api/expenses?site_id=f466c9a4-...
Response (200): Expenses: 0 (none seeded for this site)
```

### Payments for inactive SITE_A1
```
GET /api/payments?site_id=f466c9a4-...
Response (200): Payments: 0 (none seeded for this site)
```

All read endpoints return HTTP 200 with expected data. No filtering by site status on read paths.

### P3 VERDICT: PASS

---

## P4: include_inactive / include_archived

### 4a. Default (active only)
```
GET /api/sites
Count: 2
  6e880703-...  SITE_A2 (Finishing)  status=active
  0219256e-...  OFFICE               status=active
```
(SITE_A1 filtered out — correct, it's inactive)

### 4b. include_inactive=true
```
GET /api/sites?include_inactive=true
Count: 3
  f466c9a4-...  SITE_A1 (Civil)      status=inactive   ← returned
  6e880703-...  SITE_A2 (Finishing)  status=active
  0219256e-...  OFFICE               status=active
```

### 4c. include_archived=true (no archived sites exist)
```
GET /api/sites?include_archived=true
Count: 2
  6e880703-...  SITE_A2 (Finishing)  status=active
  0219256e-...  OFFICE               status=active
(archived filter accepted; no archived sites in DB currently)
```

### 4d. Tenant Isolation (Company 0002)
```
GET /api/sites?include_inactive=true&include_archived=true
Authorization: Bearer <company_0002_token>

Company 0002: 1 site(s)
  OFFICE  status=active
ZERO leakage from Company 0001
```

### P4 VERDICT: PASS

---

## Cleanup
- SITE_A1 reactivated: `PUT /api/sites/.../lifecycle {"new_status": "active"}`
- Flag reset: `FF_SITE_LIFECYCLE_V1 = DISABLED`

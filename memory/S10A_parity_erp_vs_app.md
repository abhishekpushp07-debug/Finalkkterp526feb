# S10A — Cross-Service Parity: erp-api vs app-api

## Test
Same request sent to both services:
```
GET /api/report/company/v1/summary?from=2026-01-01&to=2026-03-01
Auth: Bearer token for admin@GOLDEN_A (company_code=0001)
```

## Results

### erp-api (port 8001)
```
filters_hash: e20b779c9f259400
totals: {
  "bills_total": 106884,
  "bills_count": 9,
  "payments_total": 113656,
  "payments_count": 4,
  "expenses_total": 45350.0,
  "expenses_count": 14,
  "challans_total": 58500,
  "challans_count": 5,
  "net_outstanding": -6772
}
sections: 7
```

### app-api (port 8002)
```
filters_hash: e20b779c9f259400
totals: {
  "bills_total": 106884,
  "bills_count": 9,
  "payments_total": 113656,
  "payments_count": 4,
  "expenses_total": 45350.0,
  "expenses_count": 14,
  "challans_total": 58500,
  "challans_count": 5,
  "net_outstanding": -6772
}
sections: 7
```

## Parity Verification
| Field | erp-api | app-api | Match |
|-------|---------|---------|-------|
| filters_hash | e20b779c9f259400 | e20b779c9f259400 | ✅ |
| bills_total | 106884 | 106884 | ✅ |
| bills_count | 9 | 9 | ✅ |
| payments_total | 113656 | 113656 | ✅ |
| payments_count | 4 | 4 | ✅ |
| expenses_total | 45350.0 | 45350.0 | ✅ |
| expenses_count | 14 | 14 | ✅ |
| challans_total | 58500 | 58500 | ✅ |
| challans_count | 5 | 5 | ✅ |
| net_outstanding | -6772 | -6772 | ✅ |
| sections | 7 | 7 | ✅ |

**Result: PERFECT PARITY** — Same inputs → same outputs across both services.

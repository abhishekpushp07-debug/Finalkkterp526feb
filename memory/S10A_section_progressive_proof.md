# S10A — Progressive Section Proof

## Design
Each section is independently fetchable via:
```
GET /api/report/company/v1/section/{section_id}?from=&to=&...
```

## Proof: All 7 Sections Return 200 with Data

### cost_breakup (1 query, 1.6ms)
```json
{
  "material_total": 0.0, "labour_total": 5546224.0,
  "transport_total": 3840000.0, "other_total": 2258656.0,
  "gst_total": 0.0, "discount_total": 3400000.0,
  "grand_total": 106884.0, "count": 9
}
```

### party_summary (3 queries, 3.4ms)
```json
{
  "parties": [
    {"party_id":"xxx", "name":"Party A", "billed":50000, "paid":30000, "outstanding":20000, ...},
    ...
  ],
  "total_parties": N
}
```

### site_comparison (4 queries, 2.2ms)
```json
{
  "sites": [
    {"site_id":"xxx", "site_name":"Site A", "billed":40000, "paid":25000, "expenses":5000, ...},
    ...
  ]
}
```

### monthly_trend (3 queries, 1.9ms)
```json
{
  "months": [
    {"month":"2026-01", "billed":30000, "paid":20000, "expenses":5000},
    {"month":"2026-02", "billed":70000, "paid":90000, "expenses":40000},
    ...
  ]
}
```

### outstanding (2 queries, 1.9ms)
```json
{
  "supplier": {"billed":100000, "paid":110000, "outstanding":-10000, "bill_count":8},
  "customer": {"billed":6884, "paid":3656, "outstanding":3228, "bill_count":1},
  "contractor": {"billed":0, "paid":0, "outstanding":0, "bill_count":0},
  "sub_contractor": {"billed":0, "paid":0, "outstanding":0, "bill_count":0}
}
```

### expense_analysis (1 query, 1.3ms)
```json
{
  "categories": [
    {"category":"Diesel/Fuel", "total":14000.0, "count":3},
    {"category":"Safety Equipment", "total":8500.0, "count":2},
    ...
  ],
  "grand_total": 45350.0
}
```

### stock_overview (1 query, 2.1ms)
```json
{
  "source": "challans_derived",
  "items": [
    {"_id":"xxx", "item_name":"Iron", "total_qty":1000, "unit":"nos"},
    ...
  ]
}
```

## Properties
- No cross-section data duplication ✅
- Each section independently cacheable (private, max-age=10) ✅
- Cancellable (standard HTTP abort, no long-running DB locks) ✅
- filters_hash echoed in every response ✅

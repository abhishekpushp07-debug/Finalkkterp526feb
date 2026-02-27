# S10A — Company Report v1: Contract Specification

## Base URL: /api/report/company/v1

---

## A) SUMMARY (FAST)
```
GET /api/report/company/v1/summary?from=&to=&site_id=&party_type=&q=
```

### Response
```json
{
  "filters": {
    "company_id": "d584ffa5-3c0f-5558-9f95-eda8944789ae",
    "site_id": null,
    "from": "2026-01-01",
    "to": "2026-03-01",
    "party_type": null,
    "q": null
  },
  "filters_hash": "e20b779c9f259400",
  "range": {"from": "2026-01-01", "to": "2026-03-01"},
  "snapshot_used": false,
  "totals": {
    "bills_total": 106884,
    "bills_count": 9,
    "payments_total": 113656,
    "payments_count": 4,
    "expenses_total": 45350.0,
    "expenses_count": 14,
    "challans_total": 58500,
    "challans_count": 5,
    "net_outstanding": -6772
  },
  "sections": [
    {"id": "cost_breakup", "title": "Cost Breakup", "budget_class": "HEAVY", "status": "ready"},
    {"id": "party_summary", "title": "Party Summary", "budget_class": "HEAVY", "status": "ready"},
    {"id": "site_comparison", "title": "Site Comparison", "budget_class": "HEAVY", "status": "ready"},
    {"id": "monthly_trend", "title": "Monthly Trend", "budget_class": "MED", "status": "ready"},
    {"id": "outstanding", "title": "Outstanding", "budget_class": "HEAVY", "status": "ready"},
    {"id": "expense_analysis", "title": "Expense Analysis", "budget_class": "MED", "status": "ready"},
    {"id": "stock_overview", "title": "Stock Overview", "budget_class": "HEAVY", "status": "ready"}
  ],
  "export": {"supported": true, "recommended": "async"},
  "meta": {
    "request_id": "ee64499720fc",
    "server_time_ms": 3.5,
    "db_time_ms": 3.4,
    "query_count": 4,
    "resp_bytes": 1227
  }
}
```

## B) SECTION (PROGRESSIVE)
```
GET /api/report/company/v1/section/{section_id}?from=&to=&site_id=&party_type=&q=
```

### Section IDs
- `cost_breakup`: Bills breakdown (material, labour, transport, other, GST, discount)
- `party_summary`: Top 50 parties by billed amount + payments + outstanding
- `site_comparison`: Site-wise bill/payment/expense breakdown
- `monthly_trend`: Monthly billing/payment/expense trends
- `outstanding`: Receivables/payables by party type (supplier, customer, contractor)
- `expense_analysis`: Expenses by category
- `stock_overview`: Stock from stock_status or challan-derived

### Response
```json
{
  "filters_hash": "e20b779c9f259400",
  "section_id": "cost_breakup",
  "snapshot_used": false,
  "data": {
    "material_total": 0.0,
    "labour_total": 5546224.0,
    "transport_total": 3840000.0,
    "other_total": 2258656.0,
    "gst_total": 0.0,
    "discount_total": 3400000.0,
    "grand_total": 106884.0,
    "count": 9
  },
  "meta": {"request_id": "...", "server_time_ms": 1.6, "db_time_ms": 1.5, "query_count": 1, "resp_bytes": 293}
}
```

## C) EXPORT (ASYNC JOB)
```
POST /api/report/company/v1/export
Body: {"from_date": "2026-01-01", "to_date": "2026-03-01", "site_id": null, "party_type": null}
```

### Response
```json
{
  "filters_hash": "e20b779c9f259400",
  "dedup": false,
  "job": {
    "job_id": "8fe2f3f0-91c",
    "type": "company_report_export",
    "params_hash": "2fd742621ea16530",
    "status": "pending",
    "progress": 0
  },
  "meta": {"request_id": "...", "server_time_ms": 4.8, "query_count": 1}
}
```

### Job Status
```
GET /api/report/company/v1/export/{job_id}
```
```json
{
  "job_id": "8fe2f3f0-91c",
  "status": "done|pending|running|failed",
  "progress": 100,
  "result_path": "/app/backend/exports/job_xxx.json",
  "error": null,
  "meta": {...}
}
```

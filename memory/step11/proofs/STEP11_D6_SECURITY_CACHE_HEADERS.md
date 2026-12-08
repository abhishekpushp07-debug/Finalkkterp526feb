# STEP11 — D6: Security & Cache Headers — Raw Proof
# PATH: /app/memory/step11/proofs/STEP11_D6_SECURITY_CACHE_HEADERS.md
# DATE: 2026-02-27

---

## D6-TEST-1: 401 WITHOUT TOKEN

### Request
```
curl -s -D - "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/dashboard/company-report/summary_v1?from_date=2025-04-01&to_date=2026-02-28"
```

### Response
```
HTTP/2 401 
date: Fri, 27 Feb 2026 14:17:47 GMT
content-type: application/json
content-length: 30
server: cloudflare
cf-ray: 9d484ec7cac7e815-ORD
cf-cache-status: DYNAMIC
access-control-allow-origin: *
cache-control: no-store, no-cache, must-revalidate
vary: Authorization, Cookie, X-Client
via: 1.1 google
access-control-allow-headers: *
access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS, HEAD, PATCH
access-control-max-age: 300
server-timing: total;dur=2
x-request-id: 8546b8ab
x-service: erp-api

{"detail":"Not authenticated"}
```

---

## D6-TEST-2: CACHE HEADERS (summary_v1, with valid Company A token)

### Request
```
curl -s -D - -H "Authorization: Bearer ${TOKEN_A}" "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/dashboard/company-report/summary_v1?from_date=2025-04-01&to_date=2026-02-28"
```

### Response
```
HTTP/2 200 
date: Fri, 27 Feb 2026 14:17:47 GMT
content-type: application/json
content-length: 2150
server: cloudflare
cf-ray: 9d484ec94962f83d-ORD
cf-cache-status: DYNAMIC
access-control-allow-origin: *
cache-control: no-store, no-cache, must-revalidate
vary: Authorization, Cookie, X-Client
via: 1.1 google
access-control-allow-headers: *
access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS, HEAD, PATCH
access-control-max-age: 300
server-timing: total;dur=9
x-request-id: 711dd783
x-service: erp-api

{"version":"summary_v1","filters":{"site_id":"all","from_date":"2025-04-01","to_date":"2026-02-28","party_type":null},"company_totals":{"total_bill_value":88484.0,"non_supplier_cost":0.0,"other_cost":77162.5,"transfer_net_effect":0.0,"total_cost":77162.5,"total_expense":165646.5,"gross_received":0.0,"cheque_received":0.0,"income_from_source":0.0,"status_value":-165646.5,"active_sites":3},"site_table":[{"site_id":"f466c9a4-36bd-5f50-b8a5-2d52f20cab57","site_name":"SITE_A1 (Civil)","is_office":false,"total_bill_value":73404,"non_supplier_cost":0,"other_cost":46287.5,"transfer_sent":7600.0,"transfer_received":1600.0,"transfer_net_effect":6000.0,"total_cost":46287.5,"total_expense":119691.5,"gross_received":0,"cheque_received":0,"income_from_source":0,"status_value":-113691.5,"counts":{"bills":3,"payments":0,"other_cost_entries":8,"govt_receipts":0,"transfers":2}},{"site_id":"6e880703-5d87-5e57-9076-2ff0b7a6d15b","site_name":"SITE_A2 (Finishing)","is_office":false,"total_bill_value":15080,"non_supplier_cost":0,"other_cost":30875.0,"transfer_sent":1600.0,"transfer_received":7600.0,"transfer_net_effect":-6000.0,"total_cost":30875.0,"total_expense":45955.0,"gross_received":0,"cheque_received":0,"income_from_source":0,"status_value":-51955.0,"counts":{"bills":2,"payments":0,"other_cost_entries":9,"govt_receipts":0,"transfers":2}},{"site_id":"0219256e-66f9-50a5-b11d-21d0a4c1cb1c","site_name":"OFFICE","is_office":true,"total_bill_value":0,"non_supplier_cost":0,"other_cost":0,"transfer_sent":0,"transfer_received":0,"transfer_net_effect":0,"total_cost":0,"total_expense":0,"gross_received":0,"cheque_received":0,"income_from_source":0,"status_value":0,"counts":{"bills":0,"payments":0,"other_cost_entries":0,"govt_receipts":0,"transfers":0}}],"drilldown_fields":["bg_amount","bill_value","cheque_received","gross_received","income_from_source","interest_accrued","non_supplier_cost","other_cost","p2_receivables","retention_money","total_cost","total_expense","transfer_net"],"drilldown_base":"/api/simple-reports/company/partb-drilldown","meta":{"computed_at":"2026-02-27T14:17:47.782783+00:00","perf":{"time_ms":7.1,"db_queries":12}}}
```

---

## D6-TEST-2b: CACHE HEADERS (widget1_site_summary_v2)

### Request
```
curl -s -D - -o /dev/null -H "Authorization: Bearer ${TOKEN_A}" "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/dashboard/company-report/widget1_site_summary_v2?from_date=2025-04-01&to_date=2026-02-28"
```

### Response (headers only)
```
HTTP/2 200 
date: Fri, 27 Feb 2026 14:17:47 GMT
content-type: application/json
content-length: 78
server: cloudflare
cf-ray: 9d484eca1a44549d-ORD
cf-cache-status: DYNAMIC
access-control-allow-origin: *
cache-control: no-store, no-cache, must-revalidate
vary: Authorization, Cookie, X-Client
via: 1.1 google
access-control-allow-headers: *
access-control-allow-methods: GET, POST, PUT, DELETE, OPTIONS, HEAD, PATCH
access-control-max-age: 300
server-timing: total;dur=2
x-request-id: 588506de
x-service: erp-api
```

---

## D6-TEST-3: CROSS-TENANT ISOLATION

### Setup
- Company A = 0001 (3 sites, has data)
- Company B = 0002 (new company, no data)
- Company A known site_id: `f466c9a4-36bd-5f50-b8a5-2d52f20cab57` (SITE_A1 Civil, bills=73404)

### Test 3a: Company B token + Company A site_id

#### Request
```
curl -s -H "Authorization: Bearer ${TOKEN_B}" "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/dashboard/company-report/summary_v1?site_id=erp-kpi-insights&from_date=2025-04-01&to_date=2026-02-28"
```

#### Response
```json
{"version":"summary_v1","filters":{"site_id":"f466c9a4-36bd-5f50-b8a5-2d52f20cab57","from_date":"2025-04-01","to_date":"2026-02-28","party_type":null},"company_totals":{"total_bill_value":0.0,"non_supplier_cost":0.0,"other_cost":0.0,"transfer_net_effect":0.0,"total_cost":0.0,"total_expense":0.0,"gross_received":0.0,"cheque_received":0.0,"income_from_source":0.0,"status_value":0.0,"active_sites":0},"site_table":[],"drilldown_fields":["bg_amount","bill_value","cheque_received","gross_received","income_from_source","interest_accrued","non_supplier_cost","other_cost","p2_receivables","retention_money","total_cost","total_expense","transfer_net"],"drilldown_base":"/api/simple-reports/company/partb-drilldown","meta":{"computed_at":"2026-02-27T14:17:48.176790+00:00","perf":{"time_ms":7.0,"db_queries":11}}}
```

**Result: `active_sites=0`, `site_table=[]`, all totals `0.0`.**
Company B token could NOT access Company A site `f466c9a4-36bd-5f50-b8a5-2d52f20cab57`. Zero leakage.

### Test 3b: Company B token + site_id=all

#### Request
```
curl -s -H "Authorization: Bearer ${TOKEN_B}" "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/dashboard/company-report/summary_v1?site_id=all&from_date=2025-04-01&to_date=2026-02-28"
```

#### Response
```json
{"version":"summary_v1","filters":{"site_id":"all","from_date":"2025-04-01","to_date":"2026-02-28","party_type":null},"company_totals":{"total_bill_value":0.0,"non_supplier_cost":0.0,"other_cost":0.0,"transfer_net_effect":0.0,"total_cost":0.0,"total_expense":0.0,"gross_received":0.0,"cheque_received":0.0,"income_from_source":0.0,"status_value":0.0,"active_sites":1},"site_table":[{"site_id":"fd0d8f80-8a88-4fa0-b2de-3d412d8972bb","site_name":"OFFICE","is_office":true,"total_bill_value":0,"non_supplier_cost":0,"other_cost":0,"transfer_sent":0,"transfer_received":0,"transfer_net_effect":0,"total_cost":0,"total_expense":0,"gross_received":0,"cheque_received":0,"income_from_source":0,"status_value":0,"counts":{"bills":0,"payments":0,"other_cost_entries":0,"govt_receipts":0,"transfers":0}}],"drilldown_fields":["bg_amount","bill_value","cheque_received","gross_received","income_from_source","interest_accrued","non_supplier_cost","other_cost","p2_receivables","retention_money","total_cost","total_expense","transfer_net"],"drilldown_base":"/api/simple-reports/company/partb-drilldown","meta":{"computed_at":"2026-02-27T14:17:48.285686+00:00","perf":{"time_ms":7.0,"db_queries":11}}}
```

**Result: `active_sites=1` (Company B's own OFFICE only), `site_id=fd0d8f80-...` (Company B's UUID, NOT Company A).**
Company A's 3 sites and data are invisible to Company B.

---

## Patch Applied

**File: `backend/server.py`, ServiceIsolationMiddleware, GET cache header block:**
```python
# Dashboard widgets (summary_v1, widget1_site_summary_v2): private, no-store
elif path.startswith("/api/dashboard/company-report/"):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Authorization, Cookie, X-Client"
```

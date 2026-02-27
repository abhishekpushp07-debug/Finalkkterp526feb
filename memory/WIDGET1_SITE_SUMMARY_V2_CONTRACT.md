# WIDGET1_SITE_SUMMARY_V2_CONTRACT.md
## Dashboard Widget-1: Site Summary / Part-B — API Contract

### Endpoint
```
GET /api/dashboard/company-report/widget1_site_summary_v2
```

### Auth
- Bearer token required (tenant isolation via `company_id` from auth context)

### Feature Flag
- `FF_DASH_WIDGET1_V2` (default: **DISABLED**)
- Rollback: Set flag to DISABLED → endpoint returns `{"error": "FF_DASH_WIDGET1_V2 is DISABLED"}`

### Input Filters
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `site_id` | string | `"all"` | `"all"` or specific site ID |
| `from_date` | string (YYYY-MM-DD) | Current FY start (Apr 1) | Period start |
| `to_date` | string (YYYY-MM-DD) | Today | Period end |
| `party_type` | string | null | Optional filter (passthrough, same semantics as company report) |

### Response Shape (Stable Contract)
```json
{
  "version": "widget1_site_summary_v2",
  "filters": { "site_id": "...", "from_date": "...", "to_date": "...", "party_type": "..." },
  "company_totals": {
    "total_bill_value": 0,
    "non_supplier_cost": 0,
    "other_cost": 0,
    "transfer_net_effect": 0,
    "total_cost": 0,
    "total_expense": 0,
    "gross_received": 0,
    "cheque_received": 0,
    "income_from_source": 0,
    "status_value": 0,
    "active_sites": 0
  },
  "sites": [
    {
      "site_id": "...",
      "site_name": "...",
      "total_bill_value": 0,
      "non_supplier_cost": 0,
      "other_cost": 0,
      "transfer_net_effect": 0,
      "total_cost": 0,
      "total_expense": 0,
      "gross_received": 0,
      "cheque_received": 0,
      "income_from_source": 0,
      "status_value": 0,
      "counts": {
        "bills": 0,
        "payments": 0,
        "other_cost_entries": 0,
        "govt_receipts": 0,
        "transfers": 0
      }
    }
  ],
  "meta": { "computed_at": "ISO8601", "perf": { "time_ms": 0, "db_queries": 0 } }
}
```

### Canonical Formulas (Data #1 — #10)

| # | Field | Formula | DB Collection |
|---|-------|---------|---------------|
| **#1** | `total_bill_value` | `SUM(bills.grand_total) WHERE bill_type != "site_transfer_bill" AND site=X AND bill_date IN [from,to]` | `bills` |
| **#2** | `non_supplier_cost` | `SUM(payments.amount) WHERE party_type != "supplier" AND site=X AND payment_date IN [from,to]` | `payments` |
| **#3** | `other_cost` | `DK + Salary(allocated) + Wallet + P2 + BG` (all site-tagged) | `expenses + salary_payments + salary_staff + roznamcha_expenses + p2_deals + bg_expenses` |
| **#4** | `transfer_net_effect` | `SUM(sent) - SUM(received) FROM site_transfers_v2 WHERE (from=X OR to=X) AND date IN [from,to] AND status = "completed"` | `site_transfers_v2` |

> **Canonical Spec — #4 transfer_net_effect:** Counts only completed/effective transfers. Draft/cancelled transfers are NEVER counted. Query filter: `"status": "completed"`.
| **#5** | `total_cost` | `non_supplier_cost + other_cost` | Derived |
| **#6** | `gross_received` | `SUM(govt_receipts.gross_amount) WHERE site=X AND date IN [from,to]` | `govt_receipts` |
| **#7** | `cheque_received` | `SUM(govt_receipts.net_amount) WHERE site=X AND date IN [from,to]` | `govt_receipts` |
| **#8** | `income_from_source` | `SUM(other_income.total_amount) WHERE site=X AND date IN [from,to]` | `other_income` |
| **#9** | `status_value` | If transfer>=0: `(cheque + income + transfer) - total_expense`. If transfer<0: `(cheque + income) - (total_expense + |transfer|)` | Derived |
| **#10** | `total_expense` | `total_bill_value + total_cost` | Derived |

### Other Cost (#3) — Sub-components (all site-tagged)
| Component | Source | Filter |
|-----------|--------|--------|
| Daily Kharch | `expenses` | `expense_type != "salary"`, date-filtered |
| Salary (allocated) | `salary_payments → salary_staff.site_allocations` | Distributed by `allocation_pct` |
| Wallet/Roznamcha | `roznamcha_expenses` | `entry_date OR expense_date` in range |
| P2 Commission | `p2_deals.commission_amount` | site-tagged |
| BG Charges | `bg_expenses` | `expense_date` in range, site-tagged |

### Company Totals
- Sum across all included sites for each field

### Performance
- **No N+1**: All queries use `$group` aggregation by `site_id` (bulk)
- **DB Queries**: ~12 (fixed, not proportional to site count)
- **Target**: < 50ms for typical company

### Rollback
- Set `FF_DASH_WIDGET1_V2` to `"DISABLED"` in `feature_flags.py`
- Endpoint immediately returns error response, no data served

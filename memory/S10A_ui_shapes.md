# S10A — UI Card Data Shapes

---

## 1) COMPANY CARD (Top-Level Summary)

Displayed when no site_id filter is applied. Shows company-wide totals.

```json
{
  "bills_total": 106884,        // ₹, round(2)
  "bills_count": 9,             // int
  "payments_total": 113656,     // ₹, round(2)
  "payments_count": 4,          // int
  "expenses_total": 45350.0,    // ₹, round(2)
  "expenses_count": 14,         // int
  "challans_total": 58500,      // ₹, round(2)
  "challans_count": 5,          // int
  "net_outstanding": -6772      // ₹, round(2) = bills_total - payments_total
}
```

### Click Actions (Company Card)
| Field | Click Action | Target |
|-------|-------------|--------|
| bills_total | Open Cost Breakup | `section/cost_breakup?same_filters` |
| bills_count | Open Cost Breakup | `section/cost_breakup?same_filters` |
| payments_total | Open Party Summary | `section/party_summary?same_filters` |
| payments_count | Open Party Summary | `section/party_summary?same_filters` |
| expenses_total | Open Expense Analysis | `section/expense_analysis?same_filters` |
| expenses_count | Open Expense Analysis | `section/expense_analysis?same_filters` |
| challans_total | Open Stock Overview | `section/stock_overview?same_filters` |
| challans_count | Open Stock Overview | `section/stock_overview?same_filters` |
| net_outstanding | Open Outstanding | `section/outstanding?same_filters` |

---

## 2) SITE CARD (Per-Site, from site_comparison section)

Each site row in site_comparison provides data for a site card.

```json
{
  "site_id": "uuid",
  "site_name": "Site Alpha",
  "billed": 50000.0,          // ₹
  "paid": 30000.0,            // ₹
  "expenses": 8000.0,         // ₹
  "bill_count": 4,            // int
  "outstanding": 20000.0,     // ₹ (derived: billed - paid)
  "challans_total": 25000.0,  // ₹ (from separate query if needed)
  "challans_count": 3,        // int
  "expense_categories": 5,    // int (count distinct categories)
  "top_party": "Sunny",       // text (highest biller)
  "top_party_billed": 30000,  // ₹
  "monthly_trend_up": true,   // bool (this month > last month)
  "stock_items": 12           // int (distinct items in stock)
}
```

### Click Actions (Site Card — 13 metrics)
| # | Field | Click Action | Target |
|---|-------|-------------|--------|
| 1 | billed | Drill to bills | `summary?site_id=X` then `section/cost_breakup?site_id=X` |
| 2 | paid | Drill to payments | `section/party_summary?site_id=X` |
| 3 | expenses | Drill to expenses | `section/expense_analysis?site_id=X` |
| 4 | bill_count | Drill to bills list | `/api/bills?site_id=X&from=&to=` |
| 5 | outstanding | Drill to outstanding | `section/outstanding?site_id=X` |
| 6 | challans_total | Drill to stock | `section/stock_overview?site_id=X` |
| 7 | challans_count | Drill to challans | `/api/challans?site_id=X&from=&to=` |
| 8 | expense_categories | Drill to expense analysis | `section/expense_analysis?site_id=X` |
| 9 | top_party | Drill to party ledger | `section/party_summary?site_id=X` |
| 10 | top_party_billed | Drill to party bills | `section/party_summary?site_id=X` |
| 11 | monthly_trend_up | Drill to monthly trend | `section/monthly_trend?site_id=X` |
| 12 | stock_items | Drill to stock overview | `section/stock_overview?site_id=X` |
| 13 | site_name | Open full site report | `summary?site_id=X` |

---

## 3) MULTI-SITE BEHAVIOR

| Scenario | Behavior |
|----------|----------|
| No site_id filter | Company card shows aggregated totals; site_comparison section shows per-site rows |
| Single site_id | Company card shows site-specific totals; site_comparison section shows 1 row |
| Future: multi site_ids | Company card shows sum of selected sites; site_comparison shows selected rows |

### Aggregation Rules
- All monetary totals: SUM across sites
- All counts: SUM across sites
- net_outstanding: SUM(bills_total) − SUM(payments_total) across sites
- monthly_trend: Merged by month key, totals summed
- outstanding: Merged by party_type, totals summed
- stock_overview: Union of items across sites

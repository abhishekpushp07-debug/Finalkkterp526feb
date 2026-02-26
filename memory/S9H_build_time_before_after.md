# S9H — Build Time Before/After
Date: 2026-02-26T22:04:08.994368+00:00

| # | Pipeline | Build Time (ms) | Index Used |
|---|----------|-----------------|------------|
| 1 | daily_financials: bills sum | 1.1 | company_id+date (STEP 8) |
| 2 | daily_financials: payments sum | 0.7 | company_id+date (STEP 8) |
| 3 | monthly_summary: bills range | 0.7 | company_id+date (STEP 8) |
| 4 | monthly_party_dues: top billers | 1.0 | company_id+date (STEP 8) |
| 5 | daily_outstanding: cumulative bills | 0.6 | company_id+date (STEP 8) |

**Note:** All snapshot pipelines use STEP 8 compound indexes (company_id + date field).
No additional indexes needed — existing index coverage is sufficient.
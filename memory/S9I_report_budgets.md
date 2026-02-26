# S9I — Report Query Budgets

## Budget Classes
| Class | Max Queries | Max DB Time (ms) |
|---|---|---|
| LIGHT | 5 | 50 |
| MED | 15 | 200 |
| HEAVY | 40 | 500 |
| ULTRA | 80 | 2000 |

## Endpoint → Budget Class
| Endpoint | Class |
|---|---|
| `/api/ceo/overview` | ULTRA |
| `/api/checking/pending` | MED |
| `/api/dashboard/analytics` | HEAVY |
| `/api/dashboard/stats` | MED |
| `/api/kpi/pack` | MED |
| `/api/outstanding/payables` | HEAVY |
| `/api/outstanding/receivables` | HEAVY |
| `/api/reports/dues-summary` | HEAVY |
| `/api/reports/financial/summary` | ULTRA |
| `/api/reports/monthly-review` | HEAVY |
| `/api/reports/profitability` | ULTRA |
| `/api/reports/project/cost` | ULTRA |
| `/api/reports/project/overview` | HEAVY |
| `/api/reports/weekly-summary` | HEAVY |

## Implementation
- File: `backend/report_budgets.py`
- BudgetTracker: per-request, tracks query_count + db_ms
- Logs `BUDGET_WARN|request_id|service|endpoint|...` when over budget
- No blocking by default; optional blocking on app-api behind flag
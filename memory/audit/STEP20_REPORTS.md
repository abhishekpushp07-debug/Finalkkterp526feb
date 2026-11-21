# Step 20 — Har report (2026-11-21)

Script: `tests/phase2/report_sweep.py` · result `test_reports/phase2/step20_reports.json`

| | Ginti |
|---|---|
| Reports (sab families: /api/reports, simple, expense, inventory, wp, salary, p2, fd-bg, roznamcha…) | **181** |
| Default (bina filter) 200 | 181 / 181 |
| Date-window ke saath 200 | 181 / 181 |
| Excel bani (asli file, >1 KB) | 176 |
| PDF bani (asli file, >1 KB) | 176 |
| Sirf filter ke saath chalne wali (design se) | 4 — `parties/transaction-summary` (party chahiye), WP R1/R2/R3 (stage chahiye) |
| 5xx / galat | **0** |

Sabse dheemi: `/api/expense-reports/daily` 332 ms, `inventory-reports/transfers` 177 ms, `reports/financial/summary` 140 ms — baaki sab 135 ms se kam.

## Is fork mein
- `GET /api/reports/site-profit` ab **single-flight** cache (`ReportCacheProxy.get_or_compute`): 500 log ek saath kholein to bhi hisaab ek hi baar banta hai. Pehle cache khatam hone par sab ek saath dobara hisaab lagate the → 750 users par 166 timeouts. Cache key site-scope ke saath hi hai (site user ko dusri site ka data nahi).
- JSON jawab ab orjson (C) se — same output (82 collections ke asli data par purane encoder se byte-by-byte match, 0 farak).

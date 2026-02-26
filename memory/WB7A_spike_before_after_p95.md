# WB7A Spike Isolation Test — ERP p95 Before vs During App Flood

| Metric | Value |
|--------|-------|
| ERP baseline p95 | 0.031s |
| ERP baseline avg | 0.009s |
| ERP during flood p95 | 0.004s |
| ERP during flood avg | 0.004s |
| App flood avg (10 req) | 0.006s |
| Regression | -87.0% |
| **Verdict** | **FAIL** |

**Methodology:** 5 sequential ERP calls at rest → 10 concurrent app-api flood + 5 simultaneous ERP calls → compare p95.
**Material regression threshold:** 50% (conservative).

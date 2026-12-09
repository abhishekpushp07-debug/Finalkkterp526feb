# Speed baseline (k9, Preview, server time per call)

Lakshya: 95% calls < 150 ms. Sirf padha gaya, kuch nahi badla.

## ST7301: 1413 calls · p50 7.0 ms · p95 63.0 ms · p99 201.5 ms · 24 calls > 150 ms

| Group | Calls | p95 ms | Max ms | > limit |
|---|---|---|---|---|
| CA / Tally | 8 | 120.5 | 120.5 | 0 |
| Checking / lists | 22 | 7.0 | 164.5 | 1 |
| Dashboard / Analysis | 35 | 310.5 | 3221.0 | 7 |
| Ledgers / Dues Book | 790 | 9.0 | 282.5 | 1 |
| Other | 442 | 58.0 | 350.0 | 3 |
| Reports | 116 | 182.5 | 512.0 | 12 |

Slowest:

- 3221.0 ms · /api/owner-app/v1/check?
- 512.0 ms · /api/reports/operations/audit-trail?from_date=2026-04-01&to_date=2026-12-31
- 497.0 ms · /api/reports/operations/user-activity?from_date=2026-04-01&to_date=2026-12-31
- 401.5 ms · /api/reports/financial/summary?from_date=2026-04-01&to_date=2026-12-31
- 357.0 ms · /api/reports/operations/summary-dashboard?from_date=2026-04-01&to_date=2026-12-31
- 350.0 ms · /api/employee-tracking/summary?date_from=2026-04-01&date_to=2026-12-31
- 324.0 ms · /api/home/showcase?
- 310.5 ms · /api/simple-reports/company/site-trace?date_from=2026-04-01&date_to=2026-12-31
- 282.5 ms · /api/dues-advance-book?
- 276.5 ms · /api/simple-reports/company/total-party-dues?date_from=2026-04-01&date_to=2026-12-31
- 272.0 ms · /api/simple-reports/company/baaki-lines?as_of=2026-12-31
- 262.5 ms · /api/simple-reports/company/money-summary?date_from=2026-04-01&date_to=2026-12-31
- 238.5 ms · /api/simple-reports/company/concurrent-parties?date_from=2026-04-01&date_to=2026-12-31
- 215.0 ms · /api/simple-reports/company/party-individual-aggregate?date_from=2026-04-01&date_to=2026-12-31
- 201.5 ms · /api/reports/projects/overview?

## WA2606: 583 calls · p50 4.5 ms · p95 40.0 ms · p99 171.0 ms · 8 calls > 150 ms

| Group | Calls | p95 ms | Max ms | > limit |
|---|---|---|---|---|
| CA / Tally | 8 | 28.0 | 28.0 | 0 |
| Checking / lists | 21 | 7.0 | 35.0 | 0 |
| Dashboard / Analysis | 35 | 184.5 | 938.0 | 6 |
| Ledgers / Dues Book | 57 | 15.0 | 188.5 | 1 |
| Other | 345 | 23.0 | 187.0 | 1 |
| Reports | 117 | 64.0 | 147.5 | 0 |

Slowest:

- 938.0 ms · /api/owner-app/v1/check?
- 188.5 ms · /api/dues-advance-book?
- 187.0 ms · /api/home/showcase?
- 184.5 ms · /api/simple-reports/company/total-party-dues?date_from=2026-04-01&date_to=2026-12-31
- 176.5 ms · /api/simple-reports/company/baaki-lines?as_of=2026-12-31
- 171.0 ms · /api/simple-reports/company/site-trace?date_from=2026-04-01&date_to=2026-12-31
- 161.5 ms · /api/simple-reports/company/concurrent-parties?date_from=2026-04-01&date_to=2026-12-31
- 159.0 ms · /api/simple-reports/company/party-individual-aggregate?date_from=2026-04-01&date_to=2026-12-31
- 147.5 ms · /api/simple-reports/people/transactions?date_from=2026-04-01&date_to=2026-12-31
- 122.5 ms · /api/reports/financial/summary?from_date=2026-04-01&to_date=2026-12-31
- 107.5 ms · /api/reports/operations/audit-trail?from_date=2026-04-01&to_date=2026-12-31
- 84.0 ms · /api/reports/operations/user-activity?from_date=2026-04-01&to_date=2026-12-31
- 80.5 ms · /api/employee-tracking/summary?date_from=2026-04-01&date_to=2026-12-31
- 70.5 ms · /api/simple-reports/company/money-summary?date_from=2026-04-01&date_to=2026-12-31
- 64.5 ms · /api/simple-reports/sites/money-snapshot?date_from=2026-04-01&date_to=2026-12-31

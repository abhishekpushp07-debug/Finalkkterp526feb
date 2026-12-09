# 1 January ki taiyaari report (READ ONLY)

Bana: 2026-12-09T13:37:28 · Preview database · kuch bhi badla / hataya nahi gaya.

## Test data ki list (owner ke 'haan' ke bina kuch nahi hatega, koi collection drop nahi hoga)

| Code | Naam | Bana | Users | Rows | Sabse zyada |
|---|---|---|---|---|---|
| JO2026 | Journey Construction | 2026-10-24 | 9 | 2590 | audit_logs 1946, business_commands 280, permissions 54, universal_book_parts 54 |
| FU1750 | Full175 Fictional Company | 2026-10-28 | 4 | 10265 | audit_logs 7085, client_portal_log 1109, business_commands 826, client_portal_sessions 386 |
| ST7301 | Step One Test Co | 2026-11-20 | 4 | 81005 | audit_logs 44686, business_commands 22636, verification_audit 1905, payments 1232 |
| NI0901 | Nine Final Co | 2026-11-21 | 29 | 4644 | audit_logs 2526, business_commands 1222, universal_book_parts 69, stock_transactions 66 |
| WA2606 | Wallet Kharch Test Co | 2026-11-21 | 6 | 12340 | audit_logs 7132, business_commands 2581, loan_schedule_v2 510, roznamcha_entries 396 |
| TE2520 | TEST IT252 Co | 2026-11-23 | 1 | 200 | audit_logs 110, permissions 54, backup_records 10, party_types 7 |
| TE2571 | TEST PIN Co | 2026-11-23 | 1 | 334 | audit_logs 146, universal_book_parts 59, permissions 54, backup_records 28 |
| DA2698 | Day One Rehearsal | 2026-12-05 | 1 | 1029 | audit_logs 553, business_commands 154, permissions 54, bank_accounts 21 |
| PR1212 | Probe Audit Co | 2026-12-05 | 2 | 922 | business_commands 378, audit_logs 360, permissions 54, sites 8 |

Bina company ki rows: 2092 (59 purani / hatayi gayi company ids) — {'party_types': 182, 'audit_logs': 185, 'sites': 29, 'govt_receipts': 260, 'fd_income': 160, 'payments': 24, 'other_income': 160, 'bills': 700, 'it113_bc_counter': 6, 'it113_bc_docs': 11, 'permissions': 375}

## Company ka data doosri company mein (galat jod)

- payments.party_id: doosri company 0, nahi mila 24
- payments.site_id: doosri company 0, nahi mila 0
- payments.bank_account_id: doosri company 0, nahi mila 0
- bills.party_id: doosri company 0, nahi mila 700
- bills.site_id: doosri company 0, nahi mila 30
- challans.party_id: doosri company 0, nahi mila 0
- challans.site_id: doosri company 0, nahi mila 0
- govt_receipts.site_id: doosri company 0, nahi mila 13
- govt_receipts.bank_account_id: doosri company 0, nahi mila 0
- salary_slips.staff_id: doosri company 0, nahi mila 0
- salary_slips.site_id: doosri company 0, nahi mila 0
- salary_payments.staff_id: doosri company 0, nahi mila 0
- other_income.site_id: doosri company 0, nahi mila 6

## Paisa-paisa (2 decimal se zyada ya gross − katauti ≠ net)

- payments: {'amount': 0}
- bills: {'grand_total': 0, 'subtotal': 0, 'gst_amount': 0}
- govt_receipts: {'gross_amount': 0, 'net_amount': 0, 'tds_deduction': 0, 'gst_deduction': 0, 'retention_deduction': 0, 'other_deduction': 0}
- salary_payments: {'amount': 0}
- other_income: {'amount': 0}
- govt_receipts gross − katauti ≠ net: {'bina company (purani hatayi company)': 34}

## Adhoori / atki entries

- Command states: {'rolled_back': 8352, 'succeeded': 19734, 'running': 11}
- 10 minute se purane khule commands: 11
  - FU1750 · /api/admin/backups/4adf591b-03c4-4fa9-b70f-9f648772da1b/restore · running · 2026-11-18T18:47:13
  - FU1750 · /api/admin/backups/run · running · 2026-11-18T18:42:48
  - TE2571 · /api/admin/backups/run · running · 2026-12-05T16:37:32
  - TE2571 · /api/admin/backups/run · running · 2026-12-05T15:50:43
  - TE2571 · /api/admin/backups/run · running · 2026-12-05T15:21:43
  - TE2571 · /api/admin/backups/run · running · 2026-11-28T05:38:10
  - TE2571 · /api/admin/backups/run · running · 2026-11-27T14:04:12
  - TE2571 · /api/admin/backups/run · running · 2026-11-27T13:40:10
  - TE2571 · /api/admin/backups/run · running · 2026-11-27T12:59:09
  - TE2571 · /api/admin/backups/run · running · 2026-11-27T12:52:47
  - TE2571 · /api/admin/backups/run · running · 2026-11-27T12:46:58
- Locks: 0 · Tally batch 'preparing': 0

## Tally register / batch (asli start par khaali hona chahiye)

- ST7301: register 51, batches {'cancelled': 5, 'imported': 4, 'failed': 3}, Tally start 2026-11-01

## Purane test ke nishaan

- fixture_run_id rows: koi nahi
- LOADTEST naam wali rows: koi nahi

## Golden figures (FY 2026-04-01 – 2026-12-31, Dashboard rule)

- JO2026: {'revenue_gross': 0, 'cost_total_expense': 0.0, 'profit_net': 0.0, 'total_party_dues': 240142.46, 'ms': 254}
- FU1750: {'revenue_gross': 1000.0, 'cost_total_expense': 170818.72, 'profit_net': -169668.72, 'total_party_dues': 227914.57, 'ms': 167}
- ST7301: {'revenue_gross': 83200.0, 'cost_total_expense': 9514257.12, 'profit_net': -9401009.12, 'total_party_dues': 11402947.42, 'ms': 160}
- NI0901: {'revenue_gross': 0, 'cost_total_expense': 42515.0, 'profit_net': -42515.0, 'total_party_dues': 33000.0, 'ms': 148}
- WA2606: {'revenue_gross': 1000.0, 'cost_total_expense': 49997.75, 'profit_net': -48997.75, 'total_party_dues': 75775.86, 'ms': 152}
- TE2520: {'revenue_gross': 0, 'cost_total_expense': 0.0, 'profit_net': 0.0, 'total_party_dues': 0.0, 'ms': 140}
- TE2571: {'revenue_gross': 0, 'cost_total_expense': 0.0, 'profit_net': 0.0, 'total_party_dues': 0.0, 'ms': 147}
- DA2698: {'revenue_gross': 0, 'cost_total_expense': 52000.0, 'profit_net': -52000.0, 'total_party_dues': 32500.0, 'ms': 161}
- PR1212: {'revenue_gross': 0, 'cost_total_expense': 60.0, 'profit_net': -60.0, 'total_party_dues': 1045.0, 'ms': 157}

## Baaki

- 2 January: scheduled kaam (night jobs) ki jaanch — tab tak cron ko nahi chhuna.
- Owner ka faisla chahiye: kaunsi test companies / rows hatani hain (soft ya narrow delete, sirf owner ke button se).

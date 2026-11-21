# Step 11 — Database (2026-11-21)

Tool: `backend/tools/audit_database.py` (read-only). Output: `test_reports/step11_db_audit.json`.

## Jaanch
| Jaanch | Nateeja |
|---|---|
| company_id gayab | sirf platform rows (companies, ceo_broadcasts, report_versions, statement_runs, backup_logs) — sahi |
| anjaan company ki rows | 0 |
| doosri company ki party/site/item/bank ki taraf ishara | 0 |
| duplicate `id` | 0 |
| duplicate number (challan/bill/payment/…, cancelled chhod kar) | 0 |
| lawaris ishara | 12 Work Programme rows (FU1750, 6 plan + 6 exec) ek purane item "Full175 Cement" ki taraf jo cleanup mein hata tha. Rows apna `item_name` saath rakhti hain, isliye report naam dikhati hai. App ka koi code item hard-delete nahi karta. Data nahi chhua (owner rule: FU1750 sirf normal API se). |

## Indexes — joda gaya (startup par, idempotent, wajah ke saath)
| Index | Wajah |
|---|---|
| `number_series (company_id, series_type, financial_year)` UNIQUE | do ek saath pehli entry do series row bana sakti thi → number dohraav |
| `companies.code` UNIQUE | do signup ek hi code le sakte the → login uljhan |
| `users (company_id, phone)` UNIQUE | ek company mein ek phone ke do user ban sakte the; login query ab index se |
| `id` index 47 collections par (loans_v2, units, bank_accounts, fd_master, …) | har record `id` se khulta hai; bina index har khulna poori collection padhta |

Signup ab duplicate par saaf 400 deta hai (500 nahi).

## Badhne ki raftaar
Preview mein bada data (2M docs) 2026-11-14 ko hata diya gaya tha; ab sirf FU1750/JO2026/ST7301/NI0901. Sabse badi collection `audit_logs` (6.6k). Pehle ki 200k/600k test-load par list/report index-cover tha (PRD capacity notes).

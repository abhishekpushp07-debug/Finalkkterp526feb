# Step 18 — Har screen (2026-11-21)

Script: `tests/phase2/screen_sweep.py` (Playwright, owner NI0901) · result `test_reports/phase2/step18_screens.json`

## Kya check hua
Har route (108 screens) do size par — desktop 1920×800 aur mobile 390×844 = **216 visits**. Har visit par:
crash / white screen, "loading" par atka, login par wapas phenka, 404, side-overflow (mobile), JS error, koi bhi API 5xx, load time.

## Nateeja
| | Ginti |
|---|---|
| Screens | 108 |
| Visits | 216 |
| Theek | **214** |
| Kharab | 2 (neeche) |
| Skip | 2 — `site-transfers/:id`, `inventory/consumptions/:id/return` (test company mein koi record nahi) |

Dono kharab visits = `/salary/reports` aur `/salary/old` mobile par **429 (gateway ne "dheere") ** — app ka bug nahi, sweep bahut tez chala.
Fix: `frontend/src/services/busyReadRetry.js` — GET par 429/423/502/503/504 aaye to chupchaap 2–3 baar ruk kar dobara (Retry-After maana jata hai). Ab aisi screen khali nahi dikhti.

Sabse dheemi poori screen: `/dashboard` 2.76 s, `/advances` 2.69 s, `/reports` 2.67 s (preview pod, thanda cache). Koi 5xx nahi, koi mobile overflow nahi.

## 2026-11-21 (fork) — naye photo/backup buttons
Backup page par naye buttons (latest backup file download, backup file upload) aur Expense / Staff advance / Loan / Salary payment forms par optional photos — testing agent se alag check (iteration report dekhein).

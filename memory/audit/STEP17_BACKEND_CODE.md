# Step 17 — Backend code (2026-11-21)

## Mara hua code — hataya
| File | Wajah |
|---|---|
| `backend/deposit_ledger.py` (45 lines) | kahin import nahi |
| `backend/seed_masters.py` (402 lines) | kahin import nahi |
| `frontend/src/components/AttachmentManager.js`, `PrivateAttachmentTile.js` | purani photo peedhi; kahin import nahi (manifest se bhi hataye) |
| `frontend/src/pages/CompanyReportPage.js.bak` | backup file |

Rakhe (sirf test/tool use karte): `seed_data.py`, `report_budgets.py`, `wp_report_movements.py`, `ci_frozen_guard.py`.

## Background kaam — maalik, samay, fail par alert
| Kaam | Samay (IST) | Maalik | Fail/miss par |
|---|---|---|---|
| nightly-backup | 02:00 | CEO panel | `cron_runs` failed → CEO Alerts "critical"; 1 din success nahi → "high" |
| lender-statements | 02:30 | CEO panel | same |
| employee-daily-report | 00:20 | CEO panel | same |
Har run ek claim row se (do copies par bhi ek baar). CEO alerts ka company naam bug bhi theek (`company_name` ki jagah `name` field; pehle sab "Unnamed").

## Libraries
FastAPI 0.110 → **0.121.3**, Starlette 0.37 → **0.49.3** (CVE-2024-47874 multipart DoS, CVE-2025-54121, CVE-2025-62727 band). Access guard ab FastAPI ka `request_response` use karta hai (naye version ki zaroorat). Redis client `redis==8.1.0` joda.

## Error sambhalna / logs
- 56 `except Exception:` jagah; 9 chupchaap `pass` — sab optional cheezein (audit enrich, scheduler shutdown, log). Paise wale raaste journal ke andar hain jo error par rollback karta hai.
- Logs mein token/secret nahi likha jata (grep). Login probe log jo audit ke liye joda tha, hata diya.

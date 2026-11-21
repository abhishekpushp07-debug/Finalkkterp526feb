# Step 10 — Architecture aur poori ginti (2026-11-21)

Tool: `backend/tools/audit_inventory.py` (read-only). Raw output kept in `test_reports/phase2/`.

## Naksha (map)
| Hissa | Ginti | Note |
|---|---|---|
| Server requests (method+path) | 718 | 665 business (permission), 13 self, 31 platform (CEO only), 9 public |
| Route policies | 718 / 718 | deny-default catalogue (`access_control/route_policies.json`); 0 unreviewed, 0 stale |
| Routers | 76 files | FastAPI, sab `/api` ke neeche |
| Screens (React routes) | ~140 | `frontend/src/App.js`; page gates `services/pagePolicies.js` |
| Data collections | 130 | 40 khaali (purane test ke naam: `it113_*`, `it135_*`, `perf_guard_docs`, …) |
| Background kaam | 3 platform crons | backup 02:00 IST, lender statements 02:30, employee daily 00:20 (`.emergent/crons.yml`, secret-checked) |
| In-process scheduler | 1 (band) | nightly CI scheduler sirf `NIGHTLY_CI_SCHEDULER=enabled` par |
| Save safety | business_commands + company lock + journal | Mongo par, isliye har server copy ke liye ek hi taala |

Public requests (bina login): login, 2 signup, health/livez/readyz, 3 cron (Bearer secret zaroori).

## Dohraav / bachi-khuchi cheezein — faisla
| Cheez | Faisla | Wajah |
|---|---|---|
| Seed Center (`/api/seed/golden-v1/run`, rollback) — live par koi bhi owner fake data daal sakta tha | **Hatao (band kiya)** | `ENABLE_TEST_TOOLS=1` ke bina 403; menu se link hataya |
| CI trigger (`/api/ci/trigger`) — live web process ke andar pytest (mutation suites) chalata | **Hatao (band kiya)** | same switch; status/history sirf padhne ke liye |
| `/settings/seed-center`, `/settings/ci-pipeline` menu | Hataya | page URL se khulta hai par server mana karta hai |
| Purana `PATCH /api/sites/{id}/status` | Rakho (410) | ek hi darwaza: Inactive Sites screen |
| `/api/admin/factory-reset` | Rakho (409, CEO only) | purane clients ko saaf mana |
| `/reports/old` | Rakho | L05/L07/L08 reports isi se khulte hain |
| `/salary/old` | Rakho | kahin link nahi; purana data padhne ke liye |
| Aliases `/api/dashboard`, `/api/salary`, `/api/fd`, `/api/bg` | Rakho | 307 redirect, login zaroori |
| 40 khaali test collections | Rakho (list mein) | owner rule: collection drop nahi; khaali hain, koi asar nahi |

## Production ki asli shakl (support se pucha)
Elite tier: har copy 2 vCPU / 8 GB (burst 4 vCPU / 16 GB), **default 2 copies + auto-scale**. Isliye har in-process cheez (cache, rate limit) do copies mein alag hoti — Step 15/16/19 mein theek kiya.

# Step 13 — APIs (2026-11-21)

Tools (sab `tests/phase2/`): `api_sweep.py` (har GET, apni company + doosri company), `site_boundary.py` (Site-A user → Site-B), `write_validation.py` (har write route khaali/galat body ke saath).

## Nateeja
| Jaanch | Ginti | Nateeja |
|---|---|---|
| GET routes, owner NI0901 | 451 | **0 server error (5xx)** |
| Doosri company ke ids se GET (JO2026 owner → FU1750 ids) | ~150 | 0 data leak (2 routes sirf maanga hua id wapas likhte hain, data khaali) |
| Site boundary (FU1750 site-A viewer → site B) | 377 | pehle **7 leak**, ab **0** |
| Write routes (POST/PUT/PATCH/DELETE) galat body | 188 | **0 server error**; galat input = 422/400/404 |
| Page limit | 49 list routes bina upper limit | ab har `limit/page_size/per_page` server par 1000 tak (middleware `request_limits.py`) |

## Theek kiye leak / kamiyan
| Kya tha | Theek |
|---|---|
| Work Programme (45 routes) mein site ki had hi nahi thi: site-A user site B ke stages, timeline, materials padh/badal sakta | router-level guard `_wp_site_guard`: path/query ka site ya stage → us site ki permission zaroori; approvals list sirf apni sites |
| `/api/work-programme/site-stages-dropdown/{site}` doosri company ki site id par bhi "Unstaged" stage bana deta (GET se likhai) | site apni company ki na ho to 404; sweep ne jo ek junk row banayi thi woh hata di |
| `/api/market/item-rates` sab sites ke bill rates | site scope lagaya |
| `/api/simple-reports/company/total-party-dues` sab sites ke dues | site scope lagaya |
| `/api/site-transfer-kpi/filter-options` sab sites ke naam | sirf apni sites |

Note: `site_scope` ka purana niyam: jis user ko koi site assign nahi, woh poori company dekhta hai (owner/admin jaisa). Badla nahi; Step 19 mein likha.

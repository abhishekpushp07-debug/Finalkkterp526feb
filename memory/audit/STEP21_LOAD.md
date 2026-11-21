# Step 21 — 500+ log ek saath (2026-11-21)

Script: `tests/phase2/load_test.py` · results `test_reports/phase2/step21_load.json` (after) · `step21_load_before.json` (before)

## Test kaisa hai
- Har "user" alag asli login (NI0901 mein temporary load users, baad mein `cleanup`), asli app routes ka mix:
  auth/me, dashboard KPI, bills/challans/payments/expenses list, checking, parties, items, sites, low-stock, site-profit report, bill detail, photo status, widget settings + har minute ek employee-tracking heartbeat (write).
- Har user 1–3 sec ruk kar agla click — asli insaan (10–30 sec) se **5–10 guna tez**. Yani 500 VU ≈ kai hazaar normal users ka bojh.
- Preview pod: **kul 2 CPU** — isi mein server + MongoDB + load generator teeno. Production mein Mongo alag machine par hota hai.

## Pehle kya galat tha
1. Purana test **galat server** par tha — `app-api` (port 8002, preview helper): Mongo pool sirf 8, aur checking jaise routes us par band (403). Asli app ka backend `ERP_API` hai (pool 20).
2. CPU ka ~30% FastAPI ka pure-Python `jsonable_encoder` kha raha tha (cProfile: 4.85 lakh calls / 4294 jawab).
3. Teen `BaseHTTPMiddleware` parat (har request par extra task + response wrap), h11 (pure Python HTTP), plain asyncio loop.
4. Site-profit report: cache khatam hote hi saikdon log ek saath hisaab lagate the (thundering herd) → timeouts.
5. Mongo ek pal ruke to 500 error ("connection pool paused").

## Kya badla
| Fix | File |
|---|---|
| JSON jawab orjson (C) se; anjaan type purane encoder ko — output byte-by-byte same (82 collections ke asli data par 0 farak) | `backend/fast_json.py`, `server.py` |
| Teeno middleware pure ASGI (same headers, 423 consistency check, logs) | `backend/asgi_middlewares.py`, `server.py` |
| `uvloop` + `httptools` (uvicorn khud use karta hai) | `requirements.txt` |
| Site-profit single-flight cache | `access_control/report_reader.py`, `routers/reports_legacy.py` |
| Mongo pal bhar busy → 503 + Retry-After 2 (app GET chupchaap dobara karta hai) | `server.py` |

## Nateeja (asli backend config `ERP_API`, 60 s hold)
| VUs | Pehle (purana test) | Ab |
|---|---|---|
| 250 | 126 req/s · p50 16 ms · p95 210 ms · CPU 72% | 128 req/s · **100% ok** · p50 **6.8 ms** · p95 **25 ms** · p99 43 ms · CPU 52% |
| 500 | 123 req/s · p50 **2,228 ms** · p95 3,592 ms | **247 req/s** · **100% ok** · p50 **63 ms** · p95 **266 ms** · p99 488 ms |
| 750 | 118 req/s · p50 4,613 ms · p99 35 s | 176 req/s · **100% ok (0 error)** · p50 1.7 s · p95 6 s |

**500 users: pass** — har jawab theek, aadha 63 ms mein, 95% 0.27 sec mein.
750 par bhi koi error nahi, sirf dheema — yeh 2-CPU preview pod ki seema hai (server ~1.1 CPU + Mongo + generator). Ek server process ≈ 250 req/s.

## Aage (zarurat ho to)
- 750+ asli ek-saath heavy users ke liye: production mein ek se zyada server copy (Step 16 ki Redis cache/lock taiyaar hai) — Emergent deploy resources par.
- `app-api` (8002) preview helper ka pool 8 hai; agar kabhi mobile app use kare to pool badhana.

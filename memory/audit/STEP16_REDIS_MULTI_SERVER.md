# Step 16 — Redis aur ek se zyada server (2026-11-21)

Production = **2 copies + auto-scale** (support se pakka). Har cheez jo ek copy ki memory mein rehti thi, jaanchi:

| Cheez | Pehle | Do copies par khatra | Ab |
|---|---|---|---|
| Save taala, revision, idempotency | MongoDB | koi nahi | ✔ |
| Login/signup rate limit | copy ki memory | had dugni, restart par reset | `shared_state.py`: MongoDB (TTL index) / Redis |
| Report cache | copy ki memory, revision-bound | galat data nahi, sirf har copy alag ginti karti | Redis L2 taiyaar (REDIS_URL lagte hi) |
| Night jobs (backup, statements, employee report) | `_running` set memory mein | ek hi firing do copies par do baar | `cron_runs` mein claim row: ek firing = ek run, kisi bhi copy par |
| Purani disk wali photos (`backend/uploads`) | pod ki disk | doosri copy par file nahi | sirf purana padhna; nayi photos object storage mein. Phase 3 (Step 23) mein sab shift |

## Faisla: Redis abhi zaroori nahi
Saboot: galat/purana data, khoye taale aur dohre kaam — teeno MongoDB se band ho gaye. Redis sirf raftaar badhayega (report cache dono copies mein share).

## Redis pipeline taiyaar (owner kharide to sirf ek key)
1. Koi bhi Redis 7+ (Upstash / Redis Cloud / AWS ElastiCache). Mumbai region chunein.
2. Secret `REDIS_URL` (`rediss://default:<password>@<host>:<port>`) app ke secrets mein daalein, phir redeploy.
3. Bas. `shared_state.backend_name()` = "redis" (`/api/metrics` par dikhta). Redis band ho jaye to har call apne aap MongoDB par.
Andaza kharch: chhota plan (250 MB–1 GB) ≈ $0–10/mahina; 2,000 users ke liye 1 GB kaafi.

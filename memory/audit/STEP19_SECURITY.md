# Step 19 — Suraksha (2026-11-21)

Script: `tests/phase2/security_probe.py` · result `test_reports/phase2/step19_security.json` · **57 / 59 pass**

| Area | Probes | Kya dekha |
|---|---|---|
| session | 11 | bina token, tampered signature, `alg=none`, nakli company claim, nakli CEO claim, company token se CEO route — sab 401/403 |
| isolation | 17 | JO2026 maalik FU1750 ke bills/payments/challans/photos/backups — sab 404 (data ka pata bhi nahi) |
| roles | 18 | bina-permission employee, site-A user site-B par, read-only user likhne ki koshish — sab 403 |
| secrets | 7 | API jawab / logs / frontend bundle mein koi key, password hash, token nahi |
| input | 3 | NoSQL operator (`$gt`) injection, bahut bada page `limit`, kharab JSON — sab rok diye (limit 1000 par clamp) |
| headers | 2 | nosniff / no-referrer / DENY frame / HSTS har API jawab par |
| login | 1 | baar-baar galat login par rok |

## 2 jo "fail" dikhe — samjhaya
1. **JO owner → FU sites = 405**: `GET /api/sites/{id}` route hi nahi hai (method not allowed). Koi data nahi gaya — probe ki galti.
2. **CORS random origin ko "*" deta hai**: `CORS_ORIGINS=*` aur `allow_credentials=False`. Login token browser ke localStorage mein app ke apne domain par rehta hai aur har request header mein bheja jata hai (cookie nahi), isliye koi dusri website user ka token use nahi kar sakti. Kam khatra; custom domain final hone par `CORS_ORIGINS` ko us domain tak band karna (deploy setting).

## Backup suraksha (is fork mein joda)
- Backup download / upload / restore sirf company **owner** (baaki admin sirf status dekhte).
- Backup upload: file ka SHA-256 isi company ke kisi asli backup se match hona chahiye — badli hui / dusri company ki / bahar bani file `409` se wapas (kholi bhi nahi jati, gzip-bomb ka khatra nahi). 200 MB upar `413`.
- Har download/upload audit log mein (`company_backup_file_downloaded` / `_uploaded`).

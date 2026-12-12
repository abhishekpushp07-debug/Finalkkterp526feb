# Audit Trail

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Audit Trail · `/audit-trail`

## 2. Mission
Har badlav ki line: kisne, kab, kya, kis module me; phone se hua to 'App se'.

## 3. Intention
Har badlav ki line: kisne, kab, kya, kis module me; phone se hua to 'App se'.

## 4. Screenshots
![website laptop](../shots/audit-trail-laptop.jpg)
![website phone](../shots/audit-trail-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/audit-trail.jpg)

## 5. Definitions
- **Kaise padhein** — Website ke panne (sabse nayi upar). 'Kahan se' = App se / Website.
- **Lines** — Screen ka figure · ST7301: 49,326
- **Table: Audit Trail (49326)** — Columns: Kab, Kisne, Kya, Module, Record, Kahan se
- **Filter: Module** — Module ka key; app ko list report ke jawab se milti hai (entity_types).
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period report ka apna period
> Owner Home → 'Audit Trail' kholta hai (pipeline `GET /api/owner-app/v1/reports/audit-trail`).
> Screen par: Lines = 49,326
> Table 'Audit Trail (49326)' ki pehli line: Kab 2026-12-12T17:26:51.977618+00:00, Kisne Step1 Owner, Kya deleted, Module units, Record 5d383620
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Audit Trail (49326)** (ST7301, pehli 5 of 100 rows)

| Kab | Kisne | Kya | Module | Record | Kahan se |
|---|---|---|---|---|---|
| 2026-12-12T17:26:51.977618+00:00 | Step1 Owner | deleted | units | 5d383620 | App se |
| 2026-12-12T17:26:51.971924+00:00 | Step1 Owner | delete | — | — | Website |
| 2026-12-12T17:26:51.500388+00:00 | Step1 Owner | updated | units | 5d383620 | App se |
| 2026-12-12T17:26:51.493863+00:00 | Step1 Owner | update | — | — | Website |
| 2026-12-12T17:26:51.367291+00:00 | Step1 Owner | created | units | 5d383620 | App se |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Module | `entity_type` | text | — | — | — | — | Module ka key; app ko list report ke jawab se milti hai (entity_types). |
| User | `user` | one | users | — | — | — |  |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Purani pehle | `oldest` | choice | — | Haan | — | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Line

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.audit_logs.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/audit-trail`
- `GET /api/owner-app/v1/check/audit-trail`

## 8. Checklist
- [ ] Home / Aur reports par 'Audit Trail' sahi jagah (#60) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Module' (`entity_type`) website jaisa: same choices, same default, same result.
- [ ] Filter 'User' (`user`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Purani pehle' (`oldest`) website jaisa: same choices, same default, same result.
- [ ] Level 'Line' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

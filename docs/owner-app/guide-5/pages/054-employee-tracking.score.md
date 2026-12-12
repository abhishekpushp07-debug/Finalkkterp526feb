# Employee Tracking · Mahine ka score

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/employee-tracking`

## 2. Mission
Har employee ka ek number, 100 me se: Samay 40 + Haziri 20 + Sahi kaam 30 + Galti sudhaar 10 − checked entry badalne ki katauti.

## 3. Intention
Mahine bhar ka kaam ek number me.

## 4. Screenshots
![website laptop](../shots/employee-tracking.score-laptop.jpg)
![website phone](../shots/employee-tracking.score-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/employee-tracking.score.jpg)

## 5. Definitions
- **Kaise padhein** — Sabko sabka score dikhta hai (owner ka niyam). Har employee ke hisse us ke panne (`entities`) me hain; table ki line ka `entity` us panne ki key hai.
- **Team ka average** — 100 me se · ST7301: 27
- **Employees** — Screen ka figure · ST7301: 5
- **Kamzor (50 se kam)** — Screen ka figure · ST7301: 5
- **Table: Score kaise banta hai (100 number)** — Columns: Hissa, Number, Kaise
- **Table: 5 employees** — Columns: #, Employee, Designation, Haziri, Avg, Grade, Score / 100
- **Filter: Mahina** — YYYY-MM. Khaali = chalta mahina.

## 6. Example
> Test company ST7301 · period 01 Dec 2026 to 13 Dec 2026 · Mahina: December 2026
> Owner Home → 'Employee Tracking · Mahine ka score' kholta hai (pipeline `GET /api/owner-app/v1/reports/employee-tracking.score`).
> Screen par: Team ka average = 27 · Employees = 5 · Kamzor (50 se kam) = 5
> Table 'Score kaise banta hai (100 number)' ki pehli line: Hissa Samay, Number 40, Kaise Kaam ke din ka average samay ÷ 7 ghante (7 ghante ya zyada = poore 40)
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Score kaise banta hai (100 number)** (ST7301, pehli 5 of 5 rows)

| Hissa | Number | Kaise |
|---|---|---|
| Samay | 40 | Kaam ke din ka average samay ÷ 7 ghante (7 ghante ya zyada = poore 40) |
| Haziri | 20 | Jitne kaam ke din app par kaam kiya ÷ kul kaam ke din (Sunday chhutti) |
| Sahi kaam | 30 | Checking me jitni entries reject / flag hui, utne number kate (galti ÷ kul entries aur checks) |
| Galti sudhaar | 10 | Pakdi gayi galtiyon me se kitni sudhaari (koi galti nahi = poore 10) |
| Checked entry badli | -10 | Check ho chuki entry badalne par har baar -2 (zyada se zyada -10) |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Mahina | `month` | text | — | — | — | — | YYYY-MM. Khaali = chalta mahina. |

### Levels
Team → Employee (score ke hisse)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right website ka apna niyam. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Aane wale mahine par 'Aane wale mahine ka score nahi hota'.

### Pipeline
- `GET /api/owner-app/v1/reports/employee-tracking.score`
- `GET /api/owner-app/v1/check/employee-tracking.score`

## 8. Checklist
- [ ] Home / Aur reports par 'Employee Tracking · Mahine ka score' sahi jagah (#54) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Mahina' (`month`) website jaisa: same choices, same default, same result.
- [ ] Level 'Team' tap se khulta hai.
- [ ] Level 'Employee (score ke hisse)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

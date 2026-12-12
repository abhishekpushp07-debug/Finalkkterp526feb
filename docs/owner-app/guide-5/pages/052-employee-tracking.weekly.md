# Employee Tracking · Monday report

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/employee-tracking`

## 2. Mission
Wahi report jo har Monday mail me jaati hai: har employee ki haziri, kul samay, average, laal din, entries, galti (mili / sudhari), checked entry badli, score.

## 3. Intention
Hafte bhar ka team ka kaam ek table me.

## 4. Screenshots
![website laptop](../shots/employee-tracking.weekly-laptop.jpg)
![website phone](../shots/employee-tracking.weekly-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/employee-tracking.weekly.jpg)

## 5. Definitions
- **Kaise padhein** — Jinhe dhyan chahiye (kam score) woh sabse upar. Upar ki line batati hai ki us hafte ki mail gayi ya nahi.
- **Employees** — Screen ka figure · ST7301: 5
- **Laal din** — 7 ghante se kam ya absent · ST7301: 14
- **Checking me pakdi galtiyan** — 10 sudhari gayi · ST7301: 29
- **Checked entry badli** — Screen ka figure · ST7301: 0
- **Table: Team** — Columns: Employee, Designation, Haziri, Kul samay, Avg / din, Laal din, Entries, Galti (mili / sudhari), Checked badli, Score
- **Filter: Hafta (Monday se Sunday)** — Us hafte ka Monday (YYYY-MM-DD). Khaali = pichhla poora hafta. Chunne ke liye `applied.choices.week` (pichhle 12 hafte).

## 6. Example
> Test company ST7301 · period 30 Nov 2026 to 06 Dec 2026 · Hafta (Monday se Sunday): 30 Nov 2026 – 06 Dec 2026
> Owner Home → 'Employee Tracking · Monday report' kholta hai (pipeline `GET /api/owner-app/v1/reports/employee-tracking.weekly`).
> Screen par: Employees = 5 · Laal din = 14 · Checking me pakdi galtiyan = 29 · Checked entry badli = 0
> Table 'Team' ki pehli line: Employee S1 Site Supervisor, Designation Site Supervisor, Haziri 2 / 6, Kul samay 1m, Avg / din 0m
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Team** (ST7301, pehli 5 of 5 rows)

| Employee | Designation | Haziri | Kul samay | Avg / din | Laal din |
|---|---|---|---|---|---|
| S1 Site Supervisor | Site Supervisor | 2 / 6 | 1m | 0m | 6 |
| Step Checker Two | Employee | 1 / 2 | 0m | 0m | 2 |
| Step Checker | Employee | 4 / 6 | 1m | 0m | 6 |
| TEST v41 Create Only | Employee | 0 / 0 | 0m | 0m | 0 |
| TEST v42 Create Only Six | Employee | 0 / 0 | 0m | 0m | 0 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Hafta (Monday se Sunday) | `week` | one | — | — | — | — | Us hafte ka Monday (YYYY-MM-DD). Khaali = pichhla poora hafta. Chunne ke liye `applied.choices.week` (pichhle 12 hafte). |

### Levels
Team

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `admin.employee_tracking.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Galat hafta: 'Hafta Monday se shuru hota hai aur aane wala nahi ho sakta'.

### Pipeline
- `GET /api/owner-app/v1/reports/employee-tracking.weekly`
- `GET /api/owner-app/v1/check/employee-tracking.weekly`

## 8. Checklist
- [ ] Home / Aur reports par 'Employee Tracking · Monday report' sahi jagah (#52) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '30 Nov 2026 to 06 Dec 2026' dikhti hai.
- [ ] Filter 'Hafta (Monday se Sunday)' (`week`) website jaisa: same choices, same default, same result.
- [ ] Level 'Team' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

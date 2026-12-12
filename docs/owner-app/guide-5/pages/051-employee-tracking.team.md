# Employee Tracking · Sab employees

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/employee-tracking`

## 2. Mission
Chune hue period me har employee: kul samay, average / din, aaj, laal din (kam + absent), checks, edits, photos.

## 3. Intention
Poore hafte / mahine me team ka haal; kaun baar-baar kam raha.

## 4. Screenshots
![website laptop](../shots/employee-tracking.team-laptop.jpg)
![website phone](../shots/employee-tracking.team-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/employee-tracking.team.jpg)

## 5. Definitions
- **Kaise padhein** — Laal din = 7 ghante se kam din + absent din (Sunday aur chalta hua din nahi ginte). Tiles server ka jod hain (search se nahi badalte).
- **Employees** — Screen ka figure · ST7301: 5
- **Laal din** — 3 din 7 ghante se kam · 18 din absent · ST7301: 21
- **Alert wale employees** — Screen ka figure · ST7301: 5
- **Checking decisions** — Screen ka figure · ST7301: 564
- **Edits · Photos** — Kitni entries banayi/badli · kitni photo lagayi/hatayi · ST7301: 104 · 40
- **Table: 5 employees** — Columns: Employee, Designation · phone, Kul samay, Avg / din, Aaj, Laal din, Kam · absent, Checks, Edits, Photos
- **Filter: Period** — Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din.
- **Filter: Din-wise / Hafta-wise / Mahina-wise** — Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise).
- **Filter: Employee dhoondhiye** — Naam, designation ya phone se.

## 6. Example
> Test company ST7301 · period 07 Dec 2026 to 13 Dec 2026
> Owner Home → 'Employee Tracking · Sab employees' kholta hai (pipeline `GET /api/owner-app/v1/reports/employee-tracking.team`).
> Screen par: Employees = 5 · Laal din = 21 · Alert wale employees = 5 · Checking decisions = 564 · Edits · Photos = 104 · 40
> Table '5 employees' ki pehli line: Employee S1 Site Supervisor, Designation · phone Site Supervisor · ••••7302, Kul samay 1m, Avg / din 0m, Aaj 0m
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**5 employees** (ST7301, pehli 5 of 5 rows)

| Employee | Designation · phone | Kul samay | Avg / din | Aaj | Laal din |
|---|---|---|---|---|---|
| S1 Site Supervisor | Site Supervisor · ••••7302 | 1m | 0m | 0m | 6 |
| Step Checker | Employee · ••••7303 | 0m | 0m | 0m | 6 |
| Step Checker Two | Employee · ••••7304 | 0m | 0m | 0m | 6 |
| TEST v41 Create Only | Employee · ••••7341 | 0m | 0m | 0m | 2 |
| TEST v42 Create Only Six | Employee · ••••7342 | 0m | 0m | 0m | 1 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Period | `preset` | choice | — | Aaj, Kal, Is hafte, Pichhle 7 din, Is mahine, Pichhla mahina, Is quarter (3 mahine), Is chhamahi (6 mahine) (+1) | — | — | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
| From | `date_from` | date | — | — | — | — |  |
| To | `date_to` | date | — | — | — | — |  |
| Din-wise / Hafta-wise / Mahina-wise | `group` | choice | — | Din-wise, Hafta-wise, Mahina-wise | — | — | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |
| Employee dhoondhiye | `q` | text | — | — | — | — | Naam, designation ya phone se. |
| Sirf laal wale | `only_alerts` | flag | — | — | — | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Team → Employee → Day
- Employee Tracking · one employee's days — Ek employee ke din (ya hafte / mahine): haal, samay, pehli–aakhri baar, checks, edits, photos, break.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `admin.employee_tracking.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- From > To par saaf error. Tracking shuru na hui ho to uski line.

### Pipeline
- `GET /api/owner-app/v1/reports/employee-tracking.team`
- `GET /api/owner-app/v1/check/employee-tracking.team`

## 8. Checklist
- [ ] Home / Aur reports par 'Employee Tracking · Sab employees' sahi jagah (#51) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '07 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Period' (`preset`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Din-wise / Hafta-wise / Mahina-wise' (`group`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Employee dhoondhiye' (`q`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sirf laal wale' (`only_alerts`) website jaisa: same choices, same default, same result.
- [ ] Level 'Team' tap se khulta hai.
- [ ] Level 'Employee' tap se khulta hai.
- [ ] Level 'Day' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

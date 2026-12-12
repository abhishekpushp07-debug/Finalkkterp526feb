# Employee Tracking · Roz ki report

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/employee-tracking`

## 2. Mission
Har employee ka din: kitna samay kaam kiya, kitni entries banayi, checking me kitni galtiyan pakdi gayi, kitni baar inactive raha aur kitne break liye. Sirf kaam ka samay ginta hai: 3 minute tak koi click, typing ya scroll nahi to ghadi ruk jaati hai aur woh gap 'inactive' me darj hota hai; 5 minute se zyada inactive = break. Din mein 7 ghante se kam = laal alert (Sunday chhutti).

## 3. Intention
Roz subah dekhna ki kal team ne kitna aur kaisa kaam kiya; kaun 7 ghante se kam raha.

## 4. Screenshots
![website laptop](../shots/employee-tracking-laptop.jpg)
![website phone](../shots/employee-tracking-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/employee-tracking.jpg)

## 5. Definitions
- **Kaise padhein** — Upar ke tiles sab employees ka jod hain (search se nahi badalte). Laal = 7 ghante se kam. Beete din ki report raat ko ban kar rakhi jaati hai; aaj ka din live hai. Sirf ginti dikhti hai, entry ki detail nahi.
- **Employees** — 5 laal (7 ghante se kam) · ST7301: 5
- **Kul kaam ka samay** — Sab employees ka jod · ST7301: 0m
- **Entries banayi** — 0 entries badli · ST7301: 9
- **Galtiyan pakdi** — 0 theek ki · ST7301: 0
- **Inactive (3 min+)** — Kul 0m · ST7301: 0 baar
- **Break (5 min+)** — Kul 0m · ST7301: 0 baar
- **Table: 5 employees** — Columns: Employee, Designation / phone, Laal, Kul samay, Entries banayi, Galtiyan pakdi, Inactive (3 min+), Break (5 min+)
- **Filter: Din / Hafta / Mahina** — Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa).
- **Filter: Din** — Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai.
- **Filter: Employee dhoondhiye** — Naam, designation ya phone se.

## 6. Example
> Test company ST7301 · period 12 Dec 2026 to 12 Dec 2026 · Din / Hafta / Mahina: Din; Kram: Laal pehle
> Owner Home → 'Employee Tracking · Roz ki report' kholta hai (pipeline `GET /api/owner-app/v1/reports/employee-tracking`).
> Screen par: Employees = 5 · Kul kaam ka samay = 0m · Entries banayi = 9 · Galtiyan pakdi = 0 · Inactive (3 min+) = 0 baar · Break (5 min+) = 0 baar
> Table '5 employees' ki pehli line: Employee S1 Site Supervisor, Designation / phone Site Supervisor, Laal 7 ghante se kam, Kul samay 0m, Entries banayi 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**5 employees** (ST7301, pehli 5 of 5 rows)

| Employee | Designation / phone | Laal | Kul samay | Entries banayi | Galtiyan pakdi |
|---|---|---|---|---|---|
| S1 Site Supervisor | Site Supervisor | 7 ghante se kam | 0m | 0 | 0 |
| Step Checker | ••••7303 | 7 ghante se kam | 0m | 0 | 0 |
| Step Checker Two | ••••7304 | 7 ghante se kam | 0m | 0 | 0 |
| TEST v41 Create Only | ••••7341 | 7 ghante se kam | 0m | 0 | 0 |
| TEST v42 Create Only Six | ••••7342 | 7 ghante se kam | 0m | 9 | 0 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Din / Hafta / Mahina | `mode` | choice | — | Din, Hafta, Mahina | day | — | Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa). |
| Din | `day` | date | — | — | — | — | Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai. |
| Employee dhoondhiye | `q` | text | — | — | — | — | Naam, designation ya phone se. |
| Kram | `sort` | choice | — | Laal pehle, Kam samay pehle, Zyada break pehle, Zyada inactive pehle, Zyada galtiyan pehle, Kam entries pehle, Naam se | default | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Team → Employee
- Employee Tracking · one employee (Roz ki report) — Ek employee ka card: Samay (pehli / aakhri baar, kul kaam, pehli / aakhri entry), kis section aur screen par kitna samay, entries ki ginti (type-wise, site-wise), checking me galtiyan, aur har inactive gap / break ka samay.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `admin.employee_tracking.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Us din koi report na ho to 'Is din ke liye koi employee report nahi'. Aane wale din par 'Aane wale din ki report nahi hoti'. Report check: tiles = website ke rows ka jod; employees ki ginti = website.

### Pipeline
- `GET /api/owner-app/v1/reports/employee-tracking`
- `GET /api/owner-app/v1/check/employee-tracking`

## 8. Checklist
- [ ] Home / Aur reports par 'Employee Tracking · Roz ki report' sahi jagah (#50) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '12 Dec 2026 to 12 Dec 2026' dikhti hai.
- [ ] Filter 'Din / Hafta / Mahina' (`mode`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Din' (`day`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Employee dhoondhiye' (`q`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Kram' (`sort`) website jaisa: same choices, same default, same result.
- [ ] Level 'Team' tap se khulta hai.
- [ ] Level 'Employee' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

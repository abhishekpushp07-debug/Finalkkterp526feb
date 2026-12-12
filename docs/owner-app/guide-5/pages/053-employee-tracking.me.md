# Employee Tracking · Mera samay

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/employee-tracking`

## 2. Mission
Sign-in kiye hue vyakti ka apna samay, din-wise. Kisi aur ka nahi.

## 3. Intention
Employee khud dekhe ki usne kitna kaam kiya.

## 4. Screenshots
![website laptop](../shots/employee-tracking.me-laptop.jpg)
![website phone](../shots/employee-tracking.me-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/employee-tracking.me.jpg)

## 5. Definitions
- **Kaise padhein** — Owner ka samay track nahi hota; owner ko yahan wahi line dikhti hai.
- **Filter: Period** — Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din.
- **Filter: Din-wise / Hafta-wise / Mahina-wise** — Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise).

## 6. Example
> Test company ST7301 · period 07 Dec 2026 to 13 Dec 2026
> Owner Home → 'Employee Tracking · Mera samay' kholta hai (pipeline `GET /api/owner-app/v1/reports/employee-tracking.me`).
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Period | `preset` | choice | — | Aaj, Kal, Is hafte, Pichhle 7 din, Is mahine, Pichhla mahina, Is quarter (3 mahine), Is chhamahi (6 mahine) (+1) | — | — | Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din. |
| From | `date_from` | date | — | — | — | — |  |
| To | `date_to` | date | — | — | — | — |  |
| Din-wise / Hafta-wise / Mahina-wise | `group` | choice | — | Din-wise, Hafta-wise, Mahina-wise | — | — | Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise). |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Me → Week / Month → Day

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right website ka apna niyam. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Owner ke liye: 'Owner ka samay track nahi hota.'

### Pipeline
- `GET /api/owner-app/v1/reports/employee-tracking.me`
- `GET /api/owner-app/v1/check/employee-tracking.me`

## 8. Checklist
- [ ] Home / Aur reports par 'Employee Tracking · Mera samay' sahi jagah (#53) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '07 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Period' (`preset`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Din-wise / Hafta-wise / Mahina-wise' (`group`) website jaisa: same choices, same default, same result.
- [ ] Level 'Me' tap se khulta hai.
- [ ] Level 'Week / Month' tap se khulta hai.
- [ ] Level 'Day' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

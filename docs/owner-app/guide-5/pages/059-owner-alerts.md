# Owner Alerts

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Owner Alerts · `/owner-alerts`

## 2. Mission
Check ho chuki entry badli ya hati to red alert: kisne, kab, pehle aur ab ki rakam.

## 3. Intention
Check ho chuki entry badli ya hati to red alert: kisne, kab, pehle aur ab ki rakam.

## 4. Screenshots
![website laptop](../shots/owner-alerts-laptop.jpg)
![website phone](../shots/owner-alerts-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/owner-alerts.jpg)

## 5. Definitions
- **Kaise padhein** — Sirf padhna. 'Dekh liya' website par (App Phase 0 me badlav nahi).
- **Naye red alert** — Dekhne baaki hain · ST7301: 10
- **Ab tak kul** — Screen ka figure · ST7301: 10
- **Table: Alerts (10)** — Columns: Kab, Entry, Number, Kya hua, Pehle, Ab, Site, Kisne badla, Check kiya tha, Dekha
- **Filter: Dikhao** — Khaali = Naye.

## 6. Example
> Test company ST7301 · period report ka apna period · Dikhao: All
> Owner Home → 'Owner Alerts' kholta hai (pipeline `GET /api/owner-app/v1/reports/owner-alerts`).
> Screen par: Naye red alert = 10 · Ab tak kul = 10
> Table 'Alerts (10)' ki pehli line: Kab 2026-12-04T23:51:53.421426+00:00, Entry P2 collection, Number P2R00095/2026-27, Kya hua Edited, Pehle −₹100.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Alerts (10)** (ST7301, pehli 5 of 10 rows)

| Kab | Entry | Number | Kya hua | Pehle | Ab |
|---|---|---|---|---|---|
| 2026-12-04T23:51:53.421426+00:00 | P2 collection | P2R00095/2026-27 | Edited | −₹100.00 | −₹100.00 |
| 2026-12-04T23:51:53.413528+00:00 | P2 collection | P2R00087/2026-27 | Edited | −₹100.00 | −₹100.00 |
| 2026-12-04T23:51:53.405580+00:00 | P2 collection | P2R00079/2026-27 | Edited | −₹100.00 | −₹100.00 |
| 2026-12-04T23:51:53.397377+00:00 | P2 collection | P2R00071/2026-27 | Edited | −₹100.00 | −₹100.00 |
| 2026-12-04T23:51:53.389365+00:00 | P2 collection | P2R00063/2026-27 | Edited | −₹100.00 | −₹100.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Dikhao | `status` | choice | — | Naye (dekhne baaki), Sab | — | — | Khaali = Naye. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Alerts → Alert

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `admin.owner_alerts.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/owner-alerts`
- `GET /api/owner-app/v1/check/owner-alerts`

## 8. Checklist
- [ ] Home / Aur reports par 'Owner Alerts' sahi jagah (#59) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Dikhao' (`status`) website jaisa: same choices, same default, same result.
- [ ] Level 'Alerts' tap se khulta hai.
- [ ] Level 'Alert' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

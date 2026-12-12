# Reports Hub

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Reports Hub · `/reports/hub`

## 2. Mission
Website ki saari report families; line dabao = wahi report.

## 3. Intention
Website ki saari report families; line dabao = wahi report.

## 4. Screenshots
![website laptop](../shots/reports-hub-laptop.jpg)
![website phone](../shots/reports-hub-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/reports-hub.jpg)

## 5. Definitions
- **Kaise padhein** — Ginti pipeline ki apni list se (website catalogs ka snapshot).
- **Families** — Screen ka figure · ST7301: 9
- **Reports** — Screen ka figure · ST7301: 148
- **Table: Families (9)** — Columns: Family, Reports
- **Table: Reports (148)** — Columns: Family, Section, Report

## 6. Example
> Test company ST7301 · period report ka apna period
> Owner Home → 'Reports Hub' kholta hai (pipeline `GET /api/owner-app/v1/reports/reports-hub`).
> Screen par: Families = 9 · Reports = 148
> Table 'Families (9)' ki pehli line: Family Expense Reports, Reports 9
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Families (9)** (ST7301, pehli 5 of 9 rows)

| Family | Reports |
|---|---|
| Expense Reports | 9 |
| Inventory Reports | 10 |
| Site to Site Reports | 10 |
| FD & BG Reports | 6 |
| Roznamcha Reports | 5 |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Family → Report

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.catalog.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/reports-hub`
- `GET /api/owner-app/v1/check/reports-hub`

## 8. Checklist
- [ ] Home / Aur reports par 'Reports Hub' sahi jagah (#67) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Level 'Family' tap se khulta hai.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

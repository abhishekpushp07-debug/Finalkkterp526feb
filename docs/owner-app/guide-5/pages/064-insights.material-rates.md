# Material Rates

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Insight → Material Rates · `/insights/material-rates`

## 2. Mission
Material Rates: Website ka Insight page isi report ka jawab dikhata hai; supplier ke hisaab se rate ki tulna.

## 3. Intention
Website ki Rate Comparison phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/insights.material-rates-laptop.jpg)
![website phone](../shots/insights.material-rates-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/insights.material-rates.jpg)

## 5. Definitions
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **items compared** — Screen ka figure · ST7301: 104
- **items with multiple suppliers** — Screen ka figure · ST7301: 23
- **supplier item pairs** — Screen ka figure · ST7301: 153
- **paid above best rate** — Screen ka figure · ST7301: ₹74,25,117.47
- **fee and charge lines** — Screen ka figure · ST7301: 113
- **invoice count** — Screen ka figure · ST7301: 563
- **Table: Comparisons (104)** — Columns: item, unit, rate basis, group, suppliers compared, best supplier, best rate, highest rate, spread pct
- **Table: Supplier Rates (153)** — Columns: item, supplier, unit, rate basis, quantity, verified line value, weighted rate, min rate, max rate, latest rate, latest date, source count, group, rank, above best pct, paid above best
- **Table: Fees And Charges (113)** — Columns: item, supplier, unit, rate basis, quantity, verified line value, weighted rate, min rate, max rate, latest rate, latest date, source count, group, rank, above best pct, paid above best
- **Filter: Period** — From / To bharne par Period nahi bheja jata (website jaisa).
- **Filter: Site** — Khaali = All sites.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period 2026-04-01 → 2026-12-13 · Period: Financial Year
> Owner Home → 'Material Rates' kholta hai (pipeline `GET /api/owner-app/v1/reports/insights.material-rates`).
> Screen par: items compared = 104 · items with multiple suppliers = 23 · supplier item pairs = 153 · paid above best rate = ₹74,25,117.47 · fee and charge lines = 113 · invoice count = 563
> Table 'Comparisons (104)' ki pehli line: item Beldar T4030A387 · Poora din, unit din, rate basis recorded invoice line value / quantity, group Material, suppliers compared 1
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Comparisons (104)** (ST7301, pehli 5 of 100 rows)

| item | unit | rate basis | group | suppliers compared | best supplier |
|---|---|---|---|---|---|
| Beldar T4030A387 · Poora din | din | recorded invoice line value / quantity | Material | 1 | TEST Thekedar T4030A387 |
| Beldar T40338EAD · Poora din | din | recorded invoice line value / quantity | Material | 1 | TEST Thekedar T40338EAD |
| Beldar T40351377 · Poora din | din | recorded invoice line value / quantity | Material | 1 | TEST Thekedar T40351377 |
| Beldar T40355B96 · Poora din | din | recorded invoice line value / quantity | Material | 1 | TEST Thekedar T40355B96 |
| Beldar T4036B07C · Poora din | din | recorded invoice line value / quantity | Material | 1 | TEST Thekedar T4036B07C |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Period | `period` | choice | — | Financial Year, Calendar Year, Quarter, This Month, Last 7 Days, Today | fy | — | From / To bharne par Period nahi bheja jata (website jaisa). |
| Site | `site` | one | sites | — | — | — | Khaali = All sites. |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.parties.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/insights.material-rates`
- `GET /api/owner-app/v1/check/insights.material-rates`

## 8. Checklist
- [ ] Home / Aur reports par 'Material Rates' sahi jagah (#64) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '2026-04-01 → 2026-12-13' dikhti hai.
- [ ] Filter 'Period' (`period`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

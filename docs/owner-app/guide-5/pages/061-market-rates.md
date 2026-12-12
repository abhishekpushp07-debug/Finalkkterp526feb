# Rate Intelligence

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
P2 → Rate Intelligence · `/market-rates`

## 2. Mission
Har item ka aakhri rate, pichhla rate aur trend.

## 3. Intention
Har item ka aakhri rate, pichhla rate aur trend.

## 4. Screenshots
![website laptop](../shots/market-rates-laptop.jpg)
![website phone](../shots/market-rates-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/market-rates.jpg)

## 5. Definitions
- **Kaise padhein** — Rate bill line ka hi; trend website ka (UP / DOWN / SAME / NEW).
- **Table: Items (272)** — Columns: Item, Unit, Latest rate, Date, Supplier, Site, Previous rate, Trend, Entries
- **Filter: Site** — Khaali = sab.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Sort** — Khaali = naam se.

## 6. Example
> Test company ST7301 · period report ka apna period
> Owner Home → 'Rate Intelligence' kholta hai (pipeline `GET /api/owner-app/v1/reports/market-rates`).
> Table 'Items (272)' ki pehli line: Item Beldar T4030A387 · Poora din, Unit din, Latest rate ₹600.00, Date 2026-12-06, Supplier TEST Thekedar T4030A387
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Items (272)** (ST7301, pehli 5 of 24 rows)

| Item | Unit | Latest rate | Date | Supplier | Site |
|---|---|---|---|---|---|
| Beldar T4030A387 · Poora din | din | ₹600.00 | 2026-12-06 | TEST Thekedar T4030A387 | S1 Site |
| Beldar T40338EAD · Poora din | din | ₹600.00 | 2026-12-03 | TEST Thekedar T40338EAD | S1 Site |
| Beldar T40351377 · Poora din | din | ₹600.00 | 2026-12-03 | TEST Thekedar T40351377 | S1 Site |
| Beldar T40355B96 · Poora din | din | ₹600.00 | 2026-12-03 | TEST Thekedar T40355B96 | S1 Site |
| Beldar T4036B07C · Poora din | din | ₹600.00 | 2026-12-06 | TEST Thekedar T4036B07C | S1 Site |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Item search | `search` | text | — | — | — | — |  |
| Site | `site` | one | sites | — | — | — | Khaali = sab. |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sort | `sort` | choice | — | Item Name (A–Z), Rate: High → Low, Rate: Low → High | — | — | Khaali = naam se. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Item

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.market.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/market-rates`
- `GET /api/owner-app/v1/check/market-rates`

## 8. Checklist
- [ ] Home / Aur reports par 'Rate Intelligence' sahi jagah (#61) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Item search' (`search`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sort' (`sort`) website jaisa: same choices, same default, same result.
- [ ] Level 'Item' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.

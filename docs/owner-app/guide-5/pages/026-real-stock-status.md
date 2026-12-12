# Real Stock Status

_App Phase 0 · Gold (reports & books) · Stock aur kaam_

## 1. Kahan hai
Menu → Real Stock Status · `/work-programme/reports/real-stock-status`

## 2. Mission
Site par abhi kitna maal hai (quantity aur keemat), kitna kharida, kitna aaya-gaya, aur ek site chunne par site transfer.

## 3. Intention
Site ke stock par nazar.

## 4. Screenshots
![website laptop](../shots/real-stock-status-laptop.jpg)
![website phone](../shots/real-stock-status-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/real-stock-status.jpg)

## 5. Definitions
- **Kaise padhein** — Stock value = abhi pada maal × uska rate. Aaya / Gaya = chune samay ki movement. Site transfer sirf ek site chunne par.
- **Stock value** — Screen ka figure · ST7301: ₹78,19,965.03
- **Items in stock** — Screen ka figure · ST7301: 101
- **Aaya maal (value)** — is samay me · ST7301: ₹78,45,587.46
- **Gaya maal (value)** — is samay me · ST7301: ₹25,622.43
- **Table: Stock (101)** — Columns: Item, Unit, Quantity, Value, Avg rate, Bought qty, Bought value
- **Table: Site-wise stock (123)** — Columns: Site, Item, Unit, Quantity, Value
- **Table: Stock movement (101)** — Columns: Item, Unit, Aaya qty, Aaya value, Gaya qty, Gaya value, Net qty
- **Filter: Sites** — Khaali = aapki saari sites.
- **Filter: Movement from** — Aaya-gaya maal is din se (stock aaj tak ka).
- **Filter: Items** — Guide 5.0 parity: website ki Items chhanni (khaali = saare items).

## 6. Example
> Test company ST7301 · period report ka apna period · Sites: All Sites
> Owner Home → 'Real Stock Status' kholta hai (pipeline `GET /api/owner-app/v1/reports/real-stock-status`).
> Screen par: Stock value = ₹78,19,965.03 · Items in stock = 101 · Aaya maal (value) = ₹78,45,587.46 · Gaya maal (value) = ₹25,622.43
> Table 'Stock (101)' ki pehli line: Item TEST P10 Cement, Unit bag, Quantity 26834.0, Value ₹76,82,942.47, Avg rate ₹286.31
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Stock (101)** (ST7301, pehli 5 of 100 rows)

| Item | Unit | Quantity | Value | Avg rate | Bought qty |
|---|---|---|---|---|---|
| TEST P10 Cement | bag | 26834.0 | ₹76,82,942.47 | ₹286.31 | 26850.0 |
| S1 Cement 53 | bag | 243.0 | ₹26,281.65 | ₹108.15 | 243.0 |
| TEST P14 Cement | bag | 239.0 | ₹5,900.00 | ₹24.69 | 223.0 |
| OPC si52632 | bag | 20.0 | ₹5,870.00 | ₹293.50 | 20.0 |
| OPC si53301 | bag | 20.0 | ₹5,870.00 | ₹293.50 | 20.0 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Khaali = aapki saari sites. |
| Movement from | `date_from` | date | — | — | — | — | Aaya-gaya maal is din se (stock aaj tak ka). |
| Movement to | `date_to` | date | — | — | — | — |  |
| Items | `items` | multi | items | — | — | — | Guide 5.0 parity: website ki Items chhanni (khaali = saare items). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Sites

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.wp_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Report check: Stock value aur Items in stock = website.

### Pipeline
- `GET /api/owner-app/v1/reports/real-stock-status`
- `GET /api/owner-app/v1/check/real-stock-status`

## 8. Checklist
- [ ] Home / Aur reports par 'Real Stock Status' sahi jagah (#26) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Movement from' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Movement to' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Items' (`items`) website jaisa: same choices, same default, same result.
- [ ] Level 'Sites' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
